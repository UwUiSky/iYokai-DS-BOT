"""
desktop/iyokai_desktop/clip_editor.py
=====================================
La logica pura dell'editor dei momenti salienti (nessun disco, nessun processo, nessun Qt): selezioni sulla linea del
tempo, quali segmenti da 2 secondi servono a una selezione (taglio senza ricodifica al segmento più vicino, oppure
preciso con ricodifica), passo delle miniature e comandi ffmpeg a liste.
Funzioni coperte: SPEC D.14
Dipende da: clip.py, nativo.py
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import nativo
from .clip import AUDIO_KBPS, SEGMENTO, ErroreClip, argomenti_video, taglio_valido

MAX_SELEZIONI = 20
SECONDI_PRIMA = 30  # la selezione di partenza intorno a un segnalibro: 30 secondi prima…
SECONDI_DOPO = 5  # …e 5 dopo
MAX_MINIATURE = 40
PASSO_MINIMO = 10


@dataclass(frozen=True)
class Selezione:
    inizio: float
    fine: float


@dataclass(frozen=True)
class Intervallo:
    """`primo`..`ultimo` (escluso): indici dei segmenti da prendere; `scarto`: secondi da saltare dall'inizio del primo (solo preciso)."""

    primo: int
    ultimo: int
    scarto: float
    durata: float


def selezione_predefinita(segnalibro: float, durata: float) -> Selezione:
    """La selezione che si propone per un segnalibro: dentro il buffer, lunga almeno 1 secondo."""
    inizio = max(0.0, min(segnalibro - SECONDI_PRIMA, durata - 1))
    fine = min(float(durata), max(segnalibro + SECONDI_DOPO, inizio + 1))
    return Selezione(round(inizio, 1), round(fine, 1))


def selezione_valida(inizio: float, fine: float, durata: float) -> Selezione:
    """Errore: `taglio_non_valido` (fuori dal buffer, o meno di 1 secondo)."""
    i, f = taglio_valido(inizio, fine, durata)
    return Selezione(i, f)


def selezioni_valide(selezioni: list[Selezione], durata: float) -> list[Selezione]:
    """Le selezioni in ordine di inizio, ognuna controllata. Errori: `nessuna_selezione`, `troppe_selezioni`, `taglio_non_valido`."""
    if not selezioni:
        raise ErroreClip("nessuna_selezione")
    if len(selezioni) > MAX_SELEZIONI:
        raise ErroreClip("troppe_selezioni")
    return sorted((selezione_valida(s.inizio, s.fine, durata) for s in selezioni), key=lambda s: (s.inizio, s.fine))


def unisci_sovrapposte(selezioni: list[Selezione]) -> list[Selezione]:
    """Selezioni che si toccano o si sovrappongono diventano una: unirle non ripete mai lo stesso momento."""
    risultato: list[Selezione] = []
    for s in sorted(selezioni, key=lambda s: (s.inizio, s.fine)):
        if risultato and s.inizio <= risultato[-1].fine:
            risultato[-1] = Selezione(risultato[-1].inizio, max(risultato[-1].fine, s.fine))
        else:
            risultato.append(s)
    return risultato


def intervallo_segmenti(totale: int, selezione: Selezione, preciso: bool) -> Intervallo:
    """
    Quali segmenti (da `SEGMENTO` secondi) servono. Senza ricodifica: gli estremi si arrotondano al segmento più vicino
    (almeno uno). Preciso: tutti i segmenti che toccano la selezione, e `scarto` dice dove cominciare dentro il primo.
    """
    assert totale > 0, totale
    if preciso:
        primo = min(totale - 1, int(selezione.inizio // SEGMENTO))
        ultimo = min(totale, max(primo + 1, math.ceil(selezione.fine / SEGMENTO)))
        scarto = max(0.0, selezione.inizio - primo * SEGMENTO)
        return Intervallo(primo, ultimo, round(scarto, 3), round(selezione.fine - selezione.inizio, 3))
    primo = min(totale - 1, round(selezione.inizio / SEGMENTO))
    ultimo = min(totale, max(primo + 1, round(selezione.fine / SEGMENTO)))
    return Intervallo(primo, ultimo, 0.0, float((ultimo - primo) * SEGMENTO))


def indici_per_unione(totale: int, selezioni: list[Selezione]) -> list[int]:
    """Senza ricodifica, più selezioni in una clip: gli indici dei segmenti in ordine, senza ripetere quelli in comune."""
    visti: list[int] = []
    for s in unisci_sovrapposte(selezioni):
        i = intervallo_segmenti(totale, s, False)
        visti += [n for n in range(i.primo, i.ultimo) if n not in visti]
    return sorted(visti)


def segmento_del_secondo(totale: int, secondo: float) -> tuple[int, float]:
    """Il segmento che contiene `secondo` e il punto dentro di esso (per la miniatura)."""
    indice = min(max(0, int(secondo // SEGMENTO)), totale - 1)
    return indice, round(min(max(0.0, secondo - indice * SEGMENTO), SEGMENTO - 0.1), 3)


def passo_miniature(durata: float) -> int:
    """Ogni quanti secondi una miniatura: 10 secondi come minimo, e al massimo 40 miniature in tutto (un buffer di 15 minuti: 25 secondi)."""
    return max(PASSO_MINIMO, math.ceil(durata / MAX_MINIATURE))


def secondi_delle_miniature(durata: float) -> list[int]:
    passo = passo_miniature(durata)
    return list(range(0, max(1, int(durata)), passo))


def comando_taglio_preciso(
    ffmpeg: str, lista: str, uscita: str, intervallo: Intervallo, codificatore: str, kbps: int, fps: int, con_audio: bool,
) -> list[str]:
    """Taglio con ricodifica del video (l'audio in AAC, ogni traccia resta): parte esattamente dove si è scelto."""
    comando = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-ss", f"{intervallo.scarto:.3f}",
               "-t", f"{intervallo.durata:.3f}", "-map", "0:v"]
    if con_audio:
        comando += ["-map", "0:a?", "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k"]
    return [*comando, *argomenti_video(codificatore, kbps, fps), "-movflags", "+faststart", uscita]


nativo.usa(
    globals(), "Selezione", "Intervallo", "selezione_predefinita", "selezione_valida", "selezioni_valide", "unisci_sovrapposte", "intervallo_segmenti",
    "indici_per_unione", "segmento_del_secondo", "passo_miniature", "secondi_delle_miniature", "comando_taglio_preciso", errore=ErroreClip,
)
