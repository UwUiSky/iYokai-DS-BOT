"""
ac_driver/tests/test_ac_servizio_rust.py
========================================
Il servizio in Rust si comporta come quello in C: la stessa partita intera, in due Windows finti (Wine) col driver finto, dà le stesse
risposte, le stesse domande a Windows e lascia gli stessi file. Il server accetta i rapporti del Rust. Senza Wine, mingw o cargo la
prova si salta sul PC, non nella CI.
Funzioni coperte: #188, D197, D210, D237
"""

from __future__ import annotations

import json
import struct
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import pytest

from ac_driver.tests import compilatori as cc
from ac_driver.tests import servizi_finti as sf
from ac_driver.tests.test_ac_rust import RUST, SOLO_LINUX, _serve, semi
from core.anticheat import ac_firma_logic, ac_rapporto_logic, ac_tpm_logic

pytestmark = SOLO_LINUX
NONCE = "ab" * 32
SEMI = (1, 2)   # due PC diversi: schede, eventi, driver e registro d'avvio cambiano col seme


@dataclass
class Esito:
    risposte: list[tuple[str, bytes]]
    traccia: list[str]
    rimasti: set[str]
    servizi: list[str]

    def di(self, nome: str) -> bytes:
        return dict(self.risposte)[nome]


def _seme(numero: int) -> bytes:
    return next(v[1:] for v in semi().values() if v[0] == numero)


def _partita(pc: sf.Pc) -> list[tuple[str, bytes]]:
    """Dalla prima domanda del Desktop alla pulizia, con le richieste sbagliate in mezzo."""
    esiti: list[tuple[str, bytes]] = []

    def fai(nome: str, richiesta: str | bytes, corpo: bytes = b"", firma: str = "", durata: int = 300) -> None:
        dati = richiesta.encode() if isinstance(richiesta, str) else richiesta
        dati += corpo + (b"\n" + pc.firmato(firma, durata) if firma else b"")
        risposta = pc.chiedi_una(dati)
        assert risposta not in (b"", b"(nessuna risposta)"), f"{pc.quale} non risponde più a «{nome}»"
        esiti.append((nome, risposta))

    overlay, movimento, schermi = _seme(15), _seme(18), _seme(4)
    fai("stato", "STATO")
    fai("comando inventato", "BOH")
    fai("rapporto senza sessione", f"RAPPORTO {NONCE}")
    fai("sessione", f"SESSIONE {sf.TORNEO} {NONCE}")
    fai("sessione di un altro torneo", f"SESSIONE {sf.TORNEO + 1} {NONCE}")
    fai("sessione di nuovo", f"SESSIONE {sf.TORNEO} {NONCE}")
    fai("attiva", "ATTIVA " + "0a" * 40)
    fai("domanda", f"DOMANDA {sf.TORNEO} {NONCE}")
    fai("elenco rotto", "ELENCO\nciao")
    fai("elenco", b"ELENCO\n", pc.build.elenco_firmato)
    fai("gioco", "GIOCO 1234")
    fai("sonde a torneo chiuso", "SONDE accendi")
    fai("apri senza firma", "AVVIO apri")
    fai("apri con la firma di un'altra azione", "AVVIO apri", firma="chiudi")
    fai("overlay a torneo chiuso", b"OVERLAY ", overlay)
    fai("rapporto a torneo chiuso", f"RAPPORTO {NONCE}")

    lette = pc.disco / "lette.txt"
    lette.unlink(missing_ok=True)
    fai("apri", "AVVIO apri", firma="apri", durata=3600)
    fai("gioco del torneo", "GIOCO 5")
    fai("sonde", "SONDE accendi")
    fai("overlay", b"OVERLAY ", overlay)
    fai("overlay tutto a zero", b"OVERLAY ", bytes(len(overlay)))
    fai("input", b"INPUT ", movimento)
    fai("schermi", b"SCHERMI ", schermi)
    fai("schermi troppo lunghi", b"SCHERMI ", schermi + bytes(3000))
    for nome, senza in (("gioco 0", "GIOCO 0"), ("spegni", "SONDE spegni"), ("riavvio", "RIAVVIO ora"), ("pulizia", f"PULIZIA {NONCE}")):
        fai(f"{nome} senza firma", senza)
    fai("riavvio tra 5 secondi", "RIAVVIO rimanda 5", firma="riavvio")
    sf.aspetta(lette.exists, f"{pc.quale} non ha letto le variabili UEFI")   # senza la prima lettura nessuna è «nuova»
    (pc.disco / "nata.txt").touch()   # una variabile UEFI nasce in sessione
    time.sleep(8)   # il tempo di un giro delle letture
    fai("rapporto", f"RAPPORTO {NONCE}")
    fai("stato a torneo aperto", "STATO")
    fai("spegni", "SONDE spegni", firma="sonde_spegni")
    fai("gioco 0 con la firma di un'altra azione", "GIOCO 0", firma="fine")
    fai("gioco 0", "GIOCO 0", firma="gioco_0")
    fai("chiudi", "AVVIO chiudi", firma="chiudi")
    esiti.append(("pulizia", pc.pulizia(NONCE)))
    return esiti


def _gioca(posto: tuple) -> Esito:
    base, cartella, costruzione, quale, seme = posto
    pc = sf.Pc(base, cartella / str(seme), costruzione, quale, seme)
    try:
        risposte = _partita(pc)
        return Esito(risposte, pc.traccia(), pc.rimasti(), pc.servizi_rimasti())
    finally:
        pc.chiudi()


@pytest.fixture(scope="module")
def esiti(tmp_path_factory) -> dict[tuple[str, int], Esito]:
    for programma in ("cargo", "wine", cc.MINGW):
        _serve(programma)
    cartella = tmp_path_factory.mktemp("servizi")
    with ThreadPoolExecutor(2) as insieme:
        costruzione = insieme.submit(sf.Costruzione, cartella / "build", RUST / "target" / "finto")
        insieme.submit(sf.prepara_wine, cartella / "wine").result()
        costruzione = costruzione.result()
    posti = [(cartella / "wine", cartella, costruzione, quale, seme) for seme in SEMI for quale in ("c", "rust")]
    with ThreadPoolExecutor(len(posti)) as insieme:
        return dict(zip([p[3:] for p in posti], insieme.map(_gioca, posti), strict=True))


@pytest.mark.parametrize("seme", SEMI)
def test_la_stessa_partita_da_le_stesse_risposte(esiti, seme):
    c, rust = esiti["c", seme], esiti["rust", seme]
    diversi = []
    for (nome, a), (_, b) in zip(c.risposte, rust.risposte, strict=True):
        a, b = sf.normale(a), sf.normale(b)
        if a != b:
            da = next((i for i, (x, y) in enumerate(zip(a, b, strict=False)) if x != y), min(len(a), len(b)))
            diversi.append(f"{nome}\n  C    …{a[max(0, da - 60):da + 120]!r}\n  Rust …{b[max(0, da - 60):da + 120]!r}")
    assert not diversi, "\n".join(diversi)


@pytest.mark.parametrize("seme", SEMI)
def test_chiedono_le_stesse_cose_a_windows(esiti, seme):
    assert esiti["c", seme].traccia == esiti["rust", seme].traccia
    assert any(r.startswith("tpm ") for r in esiti["rust", seme].traccia)


@pytest.mark.parametrize("seme", SEMI)
def test_la_pulizia_toglie_le_stesse_cose(esiti, seme):
    c, rust = esiti["c", seme], esiti["rust", seme]
    assert c.rimasti == rust.rimasti and c.servizi == rust.servizi == []
    giochi = {r.rsplit("/", 1)[1] for r in rust.rimasti if r.startswith("giochi/")}
    assert giochi == {"in_uso.exe", "iyac_altro.exe", "gioco.exe", "iyac_testo.exe"}
    sezione = json.loads(rust.di("pulizia").split(b"\n")[0])["pulizia"]
    assert [v["percorso"].rsplit("\\", 1)[1] for v in sezione["copie_trovate"]] == ["copia.exe", "iyac_vecchio.exe"]
    assert [v["percorso"].rsplit("\\", 1)[1] for v in sezione["copie_non_tolte"]] == ["in_uso.exe"]


@pytest.mark.parametrize("nome", ["rapporto a torneo chiuso", "rapporto", "pulizia"])
def test_il_server_accetta_i_rapporti_del_rust(esiti, nome):
    """Firma giusta, nessun campo sconosciuto, e la quote del TPM fatta su questo corpo e su questo nonce (W1)."""
    letto = ac_firma_logic.leggi_risposta(esiti["rust", SEMI[0]].di(nome).decode("ascii"))
    if nome == "pulizia":
        letto.rapporto.pop("pulizia")   # la legge un'altra strada: ac_build_logic
    assert ac_rapporto_logic.leggi_rapporto(letto.rapporto).scartati == 0
    dichiarazione = bytes.fromhex(letto.rapporto["tpm"]["dichiarazione"])
    assert dichiarazione[24:56].hex() == ac_tpm_logic.qualifica(NONCE, letto.corpo_sha256)


def test_la_prova_non_si_accontenta_di_letture_vuote(esiti):
    """Due servizi muti sarebbero uguali: qui dentro ci devono essere le cose messe nel PC finto."""
    r = json.loads(esiti["rust", SEMI[0]].di("rapporto").split(b"\n")[0])
    assert r["uefi"]["nuove_dopo_l_avvio"] == 1 and r["smm"]["letto"] and r["wsmt"]["presente"]
    assert r["pcie"] and r["hwid"]["pezzi"]["ram"] and r["input"]["attivi"] and r["overlay"]["finestre"]
    assert {o["overlay"] for o in r["overlay"]["oggetti"]} == {"discord", "steam"}
    assert "DiscordOverlay è 妖" in {o["oggetto"] for o in r["overlay"]["oggetti"]}
    assert all([p["exe"] for p in o["proprietari"]] == ["cliente.exe"] for o in r["overlay"]["oggetti"])


@pytest.mark.parametrize("quale", ["c", "rust"])
def test_se_windows_nasconde_gli_indirizzi_nessuno_e_accusato(esiti, quale):
    """Windows 11 24H2 può dare a zero gli indirizzi degli oggetti: tutti i processi sembrerebbero tenere lo stesso."""
    r = json.loads(esiti[quale, SEMI[1]].di("rapporto").split(b"\n")[0])
    assert r["overlay"]["oggetti"] and not any(o["apribile"] or o["proprietari"] for o in r["overlay"]["oggetti"])


def test_la_build_vera_non_sa_niente_del_driver_finto():
    """L'eseguibile da consegnare non legge le risposte da un file e tiene l'avviso nella sua sezione."""
    _serve(cc.MINGW)
    sf._fai([_serve("cargo"), "build", "-p", "iyac-servizio", "--release", "--locked", "--target", sf.BERSAGLIO], cwd=RUST)
    exe = (RUST / "target" / sf.BERSAGLIO / "release" / "iyac_servizio.exe").read_bytes()
    assert b"IYAC_FINTO" not in exe and "IYAC_FINTO".encode("utf-16-le") not in exe
    pe = struct.unpack_from("<I", exe, 0x3C)[0]
    assert b".iyavv\0\0" in exe[pe:pe + 0x400]
