"""
tests/test_dati_ostili.py
=========================
Dati a caso e file trappola a tutto ciò che legge roba scritta da altri (#150): file importati, feed, pacchetti, risposte dei
servizi, uscita della sandbox, rapporti di iYokai AC. La regola è una: o il dato si legge, o si solleva l'errore dichiarato
dalla funzione (così l'utente vede un messaggio e non «errore interno»), e sempre in poco tempo.
Per aggiungere un lettore basta una riga in `LETTORI_BYTE`, `LETTORI_TESTO` o `LETTORI_OGGETTI`.
"""

import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest
import re2
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from core import codifiche
from core.ac_build_logic import manifesto_valido as manifesto_ac
from core.ac_firma_logic import ErroreFirma, leggi_risposta
from core.ac_rapporto_logic import leggi_rapporto
from core.ac_tpm_certificati import ErroreCertificato, leggi_certificato
from core.ac_tpm_logic import ErroreTpm, leggi_certify, leggi_dichiarazione, leggi_ek, leggi_firma, leggi_pubblica
from core.allegati_tipo_logic import riconosci
from core.backup_struttura_logic import conta_passi, in_json, leggi_json, parti_presenti, riassunto, senza_dati_personali, valida_struttura
from core.citazioni_logic import ImportCitazioniErrato, leggi_importazione as leggi_citazioni
from core.conteggio_logic import ImportErrato, leggi_importazione as leggi_conteggio
from core.controllo_link import link_nel_testo, normalizza as normalizza_link
from core.duration_logic import ErroreDurata, parse_duration
from core.embed_builder_logic import da_testo_json
from core.feed_parsing_logic import parse_feed
from core.immagini_sandbox import leggi_uscita
from core.iyokai_ac_logic import ErroreAC, leggi_verdetto
from core.json_sicuro import carica_json
from core.livelli_import_logic import ImportNonValido, leggi_file as leggi_livelli
from core.music_lyrics_logic import leggi_lrc
from core.music_playlist_logic import leggi_file_importazione
from core.patreon_logic import leggi_evento
from core.quiz_logic import FileErrato, leggi_file as leggi_quiz
from core.regex_utente import compila
from core.rilasci import manifesto_valido as manifesto_rilascio
from core.safe_http import _analizza, _decodifica
from core.tag_pacchetti_logic import PacchettoErrato, leggi_pacchetto
from core.tornei_piattaforme_logic import normalizza_elenco
from core.voto_logic import leggi_voto

RADICE = Path(__file__).resolve().parent.parent
SECONDI = 2.0  # largo: la macchina dei test è condivisa, e un difetto vero costa minuti

LETTORI_BYTE = {
    "allegato": (riconosci, ()),
    "backup": (leggi_json, ()),
    "citazioni": (lambda d: leggi_citazioni(d, 100), ImportCitazioniErrato),
    "conteggio json": (lambda d: leggi_conteggio(d, "a.json"), ImportErrato),
    "conteggio csv": (lambda d: leggi_conteggio(d, "a.csv"), ImportErrato),
    "tag": (leggi_pacchetto, PacchettoErrato),
    "playlist": (leggi_file_importazione, ()),
    "quiz json": (lambda d: leggi_quiz(d, "a.json"), FileErrato),
    "quiz csv": (lambda d: leggi_quiz(d, "a.csv"), FileErrato),
    "livelli json": (lambda d: leggi_livelli(d, "a.json"), ImportNonValido),
    "livelli csv": (lambda d: leggi_livelli(d, "a.csv"), ImportNonValido),
    "voto": (leggi_voto, ()),
    "patreon": (lambda d: leggi_evento("members:pledge:create", d), ()),
    "sandbox": (leggi_uscita, ValueError),
    "tpm firma": (leggi_firma, ErroreTpm),
    "tpm chiave": (leggi_pubblica, ErroreTpm),
    "tpm dichiarazione": (leggi_dichiarazione, ErroreTpm),
    "tpm certify": (leggi_certify, ErroreTpm),
    "tpm ek": (leggi_ek, ErroreTpm),
    "certificato": (leggi_certificato, ErroreCertificato),
}
LETTORI_TESTO = {
    "feed": (parse_feed, ()),
    "durata": (parse_duration, ErroreDurata),
    "embed": (da_testo_json, ()),
    "testo canzone": (leggi_lrc, ()),
    "indirizzo": (_analizza, ()),
    "link": (normalizza_link, ()),
    "link nel testo": (link_nel_testo, ()),
}
LETTORI_OGGETTI = {
    "rapporto AC": (leggi_rapporto, ErroreAC),
    "verdetto AC": (leggi_verdetto, ErroreAC),
    "firma AC": (leggi_risposta, ErroreFirma),
    "build AC": (manifesto_ac, ()),
    "rilascio": (manifesto_rilascio, ()),
    "piattaforme": (normalizza_elenco, ErroreAC),
}

TRAPPOLE = [
    "[" * 100_000, '{"a":' * 50_000, "[" * 50_000 + "]" * 50_000, "9" * 5_000, '{"a": NaN}', '["\\ud800"]', "<a>" * 30_000,
    '<?xml version="1.0"?><!DOCTYPE l [<!ENTITY a "aa"><!ENTITY b "&a;&a;">]><rss><channel><item><title>&b;</title></item></channel></rss>',
    "a" * 20_000, "https://" * 3_000, "(" * 20_000, "0" * 20_000, "1h" * 10_000, " " * 20_000, "\u0301" * 20_000, "<@" * 10_000,
    "http://a." * 3_000, "/" * 20_000, "." * 20_000, "a@" * 8_000, "\n" * 20_000, "😀" * 8_000, "\x00" * 100, "\u202e" * 100, "²", "٣",
]


def _prova(lettore, dato) -> None:
    funzione, attesi = lettore
    inizio = time.process_time()
    try:
        funzione(dato)
    except attesi:
        pass
    assert time.process_time() - inizio < SECONDI, "troppo lento"


@pytest.mark.parametrize("nome", LETTORI_BYTE)
def test_un_file_trappola_non_rompe_il_lettore(nome):
    for trappola in TRAPPOLE:
        _prova(LETTORI_BYTE[nome], trappola.encode("utf-8"))


@pytest.mark.parametrize("nome", LETTORI_TESTO)
def test_un_testo_trappola_non_rompe_il_lettore(nome):
    for trappola in TRAPPOLE:
        _prova(LETTORI_TESTO[nome], trappola)


_CASI = settings(max_examples=60, deadline=None, derandomize=True, database=None, suppress_health_check=list(HealthCheck))
_FOGLIE = st.none() | st.booleans() | st.integers(-(2**70), 2**70) | st.floats() | st.text(max_size=20) | st.sampled_from(["\x00", "\ud800", 10**400])
_JSON = st.recursive(_FOGLIE, lambda f: st.lists(f, max_size=4) | st.dictionaries(
    st.sampled_from(["id", "nome", "tag", "data", "versione", "ruoli", "canali", "nonce", "driver", "file", "testo", "xp"]), f, max_size=5), max_leaves=15)


@pytest.mark.parametrize("nome", LETTORI_BYTE)
@_CASI
@given(dato=st.binary(max_size=400) | _JSON.map(lambda o: json.dumps(o).encode()))
def test_byte_a_caso(nome, dato):
    _prova(LETTORI_BYTE[nome], dato)


@pytest.mark.parametrize("nome", LETTORI_TESTO)
@_CASI
@given(dato=st.text(max_size=300) | _JSON.map(json.dumps))
def test_testo_a_caso(nome, dato):
    _prova(LETTORI_TESTO[nome], dato)


@pytest.mark.parametrize("nome", LETTORI_OGGETTI)
@_CASI
@given(dato=_JSON)
def test_oggetti_a_caso(nome, dato):
    _prova(LETTORI_OGGETTI[nome], dato)


_BACKUP = json.loads((RADICE / "tests" / "dati" / "backup_piccolo.json").read_text(encoding="utf-8"))


def _nodi(oggetto, percorso=()):
    yield percorso
    figli = oggetto.items() if isinstance(oggetto, dict) else enumerate(oggetto) if isinstance(oggetto, list) else ()
    for chiave, valore in figli:
        yield from _nodi(valore, (*percorso, chiave))


@_CASI
@given(percorso=st.sampled_from(sorted(_nodi(_BACKUP), key=str)[1:]), valore=_JSON)
def test_un_backup_storpiato_o_si_rifiuta_o_si_usa(percorso, valore):
    """Ciò che passa la convalida deve reggere anche i passi dopo: niente errori a metà ripristino."""
    dati = json.loads(json.dumps(_BACKUP))
    punto = dati
    for chiave in percorso[:-1]:
        punto = punto[chiave]
    punto[percorso[-1]] = valore
    if not valida_struttura(dati):
        conta_passi(dati, set(parti_presenti(dati)))
        riassunto(dati)
        in_json(senza_dati_personali(dati))


def test_il_backup_di_partenza_e_buono():
    assert valida_struttura(_BACKUP) == []  # altrimenti la prova sopra non dice niente


@given(modello=st.text(max_size=60), testo=st.text(max_size=200))
@_CASI
def test_una_regex_dell_utente_non_blocca_e_non_rompe(modello, testo):
    try:
        regola = compila(modello)
    except re2.error:
        return
    regola.search(testo)


def test_punycode_non_blocca_il_bot():
    """Un feed che dichiara `punycode` costava un tempo quadratico: 2 MB = minuti di bot fermo in tutti i server."""
    inizio = time.process_time()
    assert _decodifica(b"a" * 2_000_000, "punycode").startswith("aaa")
    assert _decodifica(b"ciao", "idna") == "ciao" and _decodifica(b"ciao", "undefined") == "ciao"
    assert _decodifica("è".encode("cp1252"), "windows-1252") == "è"
    with pytest.raises(UnicodeError):
        (b"a" * 2_000_000).decode("punycode")
    assert time.process_time() - inizio < SECONDI
    assert "xn--caf-dma.example".encode().decode("idna") == "café.example"  # i nomi di dominio veri funzionano ancora


async def test_nemmeno_da_una_richiesta_in_arrivo():
    """aiohttp decodifica con la codifica scritta da chi manda, anche dentro ogni pezzo di un modulo a più parti."""

    async def entrata(richiesta: web.Request) -> web.Response:
        try:
            await richiesta.post()
        except UnicodeError:
            return web.Response(status=400)
        return web.Response()

    app = web.Application(client_max_size=4 * 1024**2)
    app.router.add_post("/", entrata)
    async with TestClient(TestServer(app)) as client:
        grosso = b"a" * 1_000_000
        inizio = time.process_time()
        r = await client.post("/", data=grosso, headers={"Content-Type": "application/x-www-form-urlencoded; charset=punycode"})
        assert r.status == 400
        corpo = b'--x\r\nContent-Disposition: form-data; name="a"\r\nContent-Type: text/plain; charset=punycode\r\n\r\n' + grosso + b"\r\n--x--\r\n"
        r = await client.post("/", data=corpo, headers={"Content-Type": "multipart/form-data; boundary=x"})
        assert r.status == 400
        assert time.process_time() - inizio < SECONDI


def test_il_lettore_json_sicuro():
    for trappola in ("[" * 100_000, "NaN", '{"a": -Infinity}', "9" * 5_000, str(2**64), "{", '["\\u0000"]', '{"\\ud800": 1}', b'"\xed\xa0\x80"'):
        with pytest.raises(ValueError):
            carica_json(trappola)
    assert carica_json(b'\xef\xbb\xbf{"a": 1.5}') == {"a": 1.5}
    assert carica_json(r'["\ud83d\ude00", "\\u0000"]') == ["😀", r"\u0000"]  # una faccina e un testo che parla di \u0000: buoni
    assert codifiche.codifica_da_web(None) == codifiche.codifica_da_web("rot13") == "utf-8"


# File che leggono solo dati scritti da noi (nel repository, nel database o cifrati con la nostra chiave).
_JSON_NOSTRI = {
    "core/log/log_testi_logic.py", "core/ai/mondo_logic.py", "core/ai/ai_override_logic.py", "core/comandi/command_translator.py",
    "core/comandi/gruppo_logic.py", "core/comandi/lingue_controllo.py", "core/app/clip_connettori.py", "core/immagini/conversioni_worker.py",
    "core/anticheat/iyokai_ac_servizio.py", "core/anticheat/ac_build_servizio.py", "core/giochi/gif_catalogo.py",
    "core/giochi/quiz_logic.py", "core/giochi/sala_logic.py", "core/giochi/carte_logic.py", "core/giochi/gif_preferenze_logic.py",
    "core/voce/voice_cache.py", "core/base/i18n.py", "core/base/json_sicuro.py", "core/base/database.py",
    "core/ticket/ticket_trascrizioni_logic.py", "core/backup/forget_user_service.py", "core/alert/lemmy_logic.py",
    "core/utilita/strumenti_rapidi_logic.py",
    "core/backup/copia_server_logic.py",  # solo file cifrati e autenticati con la nostra chiave: uno finto non si apre
}


def test_i_json_da_fuori_passano_dal_lettore_sicuro():
    """Un file nuovo con `json.loads` su un testo: usare `carica_json`, o aggiungerlo qui se legge solo dati nostri."""
    trovati = set()
    for file in sorted((RADICE / "core").rglob("*.py")):
        nome = file.relative_to(RADICE).as_posix()
        for riga in file.read_text(encoding="utf-8").splitlines():
            if re.search(r"json\.loads\(", riga) and not re.search(r"json\.loads\(\w+(\[|\.get\()", riga) and "/repositories/" not in nome:
                trovati.add(nome)
    assert sorted(trovati - _JSON_NOSTRI) == []


def test_immagini_rovinate_non_fanno_crollare_il_programma_che_le_apre():
    """Pochi secondi a ogni suite; a mano si lancia più a lungo (tests/fuzz_immagini.py)."""
    seme = str(int(time.time()))
    r = subprocess.run([sys.executable, "tests/fuzz_immagini.py", "4", seme], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "nessun problema" in r.stdout, (seme, r.returncode, r.stdout, r.stderr[-800:])
