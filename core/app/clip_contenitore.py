"""
core/app/clip_contenitore.py
============================
Pulizia sul posto del contenitore di una clip (MP4 o WebM) prima che esca dal bot. Si leggono solo le intestazioni: il
video non si decodifica mai e in memoria passano pochi byte. Il file si accetta solo se comincia davvero col suo formato,
se ogni blocco è conosciuto e se l'ultimo finisce dove finisce il file (niente in testa, niente in coda). Metadati,
allegati e spazi vuoti si riempiono di zeri: le posizioni non cambiano, quindi il video resta valido.
Restano dentro solo i dati di immagini e suoni: un contenuto nascosto lì è fuori dalla portata di questo controllo.
Funzioni coperte: SPEC D.14 (D159), sicurezza B8 (D225)
"""

from __future__ import annotations

import os
from typing import BinaryIO

MAX_BLOCCHI = 200_000  # un'ora di clip a frammenti ne ha molti meno
_PEZZO = 1024 * 1024
# Dentro l'indice si tiene solo ciò che serve a riprodurre; il resto diventa spazio vuoto.
_INDICE_MP4 = {
    b"moov": frozenset({b"mvhd", b"trak", b"mvex", b"iods"}),
    b"trak": frozenset({b"tkhd", b"mdia", b"edts", b"tref"}),
}
_MP4_TENUTI = frozenset({b"ftyp", b"styp", b"moov", b"mdat", b"moof", b"mfra", b"sidx", b"ssix", b"prft"})
_MP4_AZZERATI = frozenset({b"free", b"skip", b"wide", b"uuid", b"udta", b"meta", b"pdin", b"emsg"})

EBML, SEGMENTO, CLUSTER, VUOTO = 0x1A45DFA3, 0x18538067, 0x1F43B675, 0xEC
_TRACCE = 0x1654AE6B
_WEBM_TENUTI = frozenset({
    0x114D9B74, 0x1549A966, _TRACCE, CLUSTER, 0x1C53BB6B,  # indice, durata, tracce, blocchi, posizioni
    0xE7, 0xA3, 0xA0, 0xA7, 0xAB,  # dentro un cluster senza misura: tempo, blocchi, posizione, misura precedente
})
_WEBM_AZZERATI = frozenset({VUOTO, 0xBF, 0x1254C367, 0x1941A469, 0x1043A770})  # vuoti, somme, etichette, allegati, capitoli


class ContenitoreNonValido(ValueError):
    """Il file non è il contenitore che dice di essere."""


def _azzera(fp: BinaryIO, inizio: int, quanti: int) -> None:
    fp.seek(inizio)
    zeri = b"\x00" * min(quanti, _PEZZO)
    while quanti > 0:
        fp.write(zeri[:quanti])
        quanti -= len(zeri)


class _Contatore:
    def __init__(self) -> None:
        self.blocchi = 0

    def uno(self) -> None:
        self.blocchi += 1
        if self.blocchi > MAX_BLOCCHI:
            raise ContenitoreNonValido("troppi_blocchi")


# ------------------------------------------------------------------ MP4
def _box(fp: BinaryIO, posizione: int, fine: int) -> tuple[bytes, int, int]:
    """(tipo, inizio del contenuto, fine) del box che comincia a `posizione`."""
    fp.seek(posizione)
    testa = fp.read(16)
    if len(testa) < 8:
        raise ContenitoreNonValido("box_tronco")
    misura, tipo, dentro = int.from_bytes(testa[:4], "big"), testa[4:8], posizione + 8
    if misura == 1:
        misura, dentro = int.from_bytes(testa[8:16], "big"), posizione + 16
    elif misura == 0:  # «fino alla fine»: solo i dati in fondo al file
        if tipo != b"mdat":
            raise ContenitoreNonValido("box_senza_misura")
        misura = fine - posizione
    if misura < dentro - posizione or posizione + misura > fine:
        raise ContenitoreNonValido("misura_del_box")
    return tipo, dentro, posizione + misura


def _pulisci_mp4(fp: BinaryIO, inizio: int, fine: int, conta: _Contatore, dentro_a: bytes | None = None) -> set[bytes]:
    visti: set[bytes] = set()
    while inizio < fine:
        conta.uno()
        tipo, contenuto, prossimo = _box(fp, inizio, fine)
        if dentro_a is None and not visti and tipo != b"ftyp":
            raise ContenitoreNonValido("non_comincia_da_ftyp")
        if tipo in _MP4_AZZERATI or (dentro_a is not None and tipo not in _INDICE_MP4[dentro_a]):
            fp.seek(inizio + 4)
            fp.write(b"free")
            _azzera(fp, contenuto, prossimo - contenuto)
        elif dentro_a is None and tipo not in _MP4_TENUTI:
            raise ContenitoreNonValido("box_sconosciuto")
        elif tipo in _INDICE_MP4:
            _pulisci_mp4(fp, contenuto, prossimo, conta, tipo)
        visti.add(tipo)
        inizio = prossimo
    return visti


# ------------------------------------------------------------------ WebM
def _numero(fp: BinaryIO, massimo: int, togli_marca: bool) -> tuple[int | None, int]:
    """Un numero EBML a lunghezza variabile: (valore, byte letti); None = misura sconosciuta."""
    primo = fp.read(1)
    if not primo or primo[0] == 0:
        raise ContenitoreNonValido("numero")
    quanti = 9 - primo[0].bit_length()
    resto = fp.read(quanti - 1)
    if quanti > massimo or len(resto) != quanti - 1:
        raise ContenitoreNonValido("numero")
    valore = int.from_bytes(primo + resto, "big")
    if togli_marca:
        valore &= (1 << (7 * quanti)) - 1
        if valore == (1 << (7 * quanti)) - 1:
            return None, quanti
    return valore, quanti


def _elemento(fp: BinaryIO, posizione: int, fine: int) -> tuple[int, int, int | None]:
    """(tipo, inizio del contenuto, fine o None se la misura è sconosciuta)."""
    fp.seek(posizione)
    tipo, a = _numero(fp, 4, False)
    misura, b = _numero(fp, 8, True)
    contenuto = posizione + a + b
    if misura is None:
        return tipo, contenuto, None
    if contenuto + misura > fine:
        raise ContenitoreNonValido("misura_dell_elemento")
    return tipo, contenuto, contenuto + misura


def _svuota_elemento(fp: BinaryIO, inizio: int, fine: int) -> None:
    """Al suo posto un elemento «vuoto» lungo uguale."""
    totale = fine - inizio
    fp.seek(inizio)
    if totale >= 9:
        fp.write(bytes([VUOTO, 0x01]) + (totale - 9).to_bytes(7, "big"))
        _azzera(fp, inizio + 9, totale - 9)
    else:
        fp.write(bytes([VUOTO, 0x80 | (totale - 2)]) + b"\x00" * (totale - 2))


def _pulisci_webm(fp: BinaryIO, dimensione: int, conta: _Contatore) -> None:
    tipo, _, posizione = _elemento(fp, 0, dimensione)
    if tipo != EBML or posizione is None:
        raise ContenitoreNonValido("intestazione")
    tipo, posizione, fine = _elemento(fp, posizione, dimensione)
    if tipo != SEGMENTO or fine not in (None, dimensione):
        raise ContenitoreNonValido("segmento")
    visti: set[int] = set()
    while posizione < dimensione:
        conta.uno()
        tipo, contenuto, prossimo = _elemento(fp, posizione, dimensione)
        if tipo in _WEBM_AZZERATI and prossimo is not None:
            _svuota_elemento(fp, posizione, prossimo)
        elif tipo not in _WEBM_TENUTI or (prossimo is None and tipo != CLUSTER):
            raise ContenitoreNonValido("elemento_sconosciuto")
        visti.add(tipo)
        posizione = contenuto if prossimo is None else prossimo
    if not {_TRACCE, CLUSTER} <= visti:
        raise ContenitoreNonValido("senza_video")


# ------------------------------------------------------------------ uso
def pulisci(fp: BinaryIO, dimensione: int, tipo: str) -> None:
    """Controlla e pulisce un file aperto in lettura e scrittura. Solleva `ContenitoreNonValido`."""
    conta = _Contatore()
    if tipo == "webm":
        _pulisci_webm(fp, dimensione, conta)
    elif tipo == "mp4":
        if not {b"ftyp", b"moov", b"mdat"} <= _pulisci_mp4(fp, 0, dimensione, conta):
            raise ContenitoreNonValido("senza_video")
    else:
        raise ContenitoreNonValido("tipo")


def pulisci_file(percorso: str, tipo: str) -> None:
    """Come `pulisci`, sul file temporaneo del bot. Va chiamata in un thread: legge e scrive su disco."""
    with open(percorso, "r+b") as fp:
        pulisci(fp, os.fstat(fp.fileno()).st_size, tipo)
