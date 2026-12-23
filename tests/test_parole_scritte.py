"""
tests/test_parole_scritte.py
============================
#186: ogni parola che una descrizione promette («mon-fri», «hearts», «none»…) è capita dal bot in tutte le lingue, e le scelte e
le opzioni citate tra virgolette hanno il nome che Discord mostra in quella lingua.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import pytest_asyncio

from core.boss_logic import leggi_giorni
from core.database import db
from core.i18n import LINGUE, t
from core.parole_scritte import GRUPPI, e_parola, elenco, italiana, nella_lingua, pulisci, traduci_giorni
from core.percorsi_comandi import imposta_id_comandi, percorsi_dell_albero, percorso_italiano, percorso_localizzato
from core.tag_inneschi_logic import leggi_escludi, orario_guidato
from core.ticket_opzioni_logic import in_orario, leggi_orari, leggi_permessi_negati, orari_come_testo, orari_da_salvare
from cogs.leveling.contenuti import leggi_righe
from tests.support.full_tree import build_full_bot, close_full_bot, connect_db_if_needed

RADICE = Path(__file__).resolve().parents[1]
STRANIERE = [lingua for lingua in LINGUE if lingua != "it"]
CITATE = re.compile(r"[«\"“„「『]\s?([^»\"”“」』{}]{1,60}?)\s?[»\"”“」』]")
TUTTE = [(gruppo, parola) for gruppo, parole in GRUPPI.items() for parola in parole]


@pytest_asyncio.fixture
async def comandi_veri():
    """I comandi dell'albero principale, con i percorsi noti a `percorso_italiano`."""
    creato_qui = await connect_db_if_needed()
    bot, falliti = await build_full_bot()
    assert not falliti
    comandi = bot.tree.get_commands()
    imposta_id_comandi({}, foglie=percorsi_dell_albero(comandi))
    yield comandi
    imposta_id_comandi({})
    await close_full_bot(bot)
    if creato_qui:
        await db.close()


def _comandi(lingua: str) -> dict:
    return json.loads((RADICE / "locales" / lingua / "comandi.json").read_text("utf-8"))


@pytest.mark.parametrize("lingua", LINGUE)
def test_ogni_forma_torna_alla_sua_parola_italiana(lingua: str) -> None:
    """Nessuna parola di una lingua vuol dire un'altra cosa in un'altra lingua dello stesso gruppo."""
    for gruppo, parola in TUTTE:
        chiave = f"parola_{gruppo}_{parola}"
        assert t(chiave, lingua) != chiave
        for forma in t(chiave, lingua).split("|"):
            for scritta in (forma, f" {forma.upper()} "):
                capita = e_parola(scritta, parola) if gruppo == "togli" else italiana(gruppo, scritta) == parola
                assert capita, (lingua, gruppo, forma, italiana(gruppo, scritta))


@pytest.mark.parametrize("lingua", LINGUE)
def test_le_parole_stanno_nei_limiti_delle_opzioni(lingua: str) -> None:
    """I limiti dei testi (`Range[str, …]`) valgono anche per la parola tradotta."""
    for gruppo, parola, massimo in [("togli", "base", 7), ("togli", "nessuno", 7), ("togli", "predefinito", 11),
                                    *(("carta", p, 10) for p in GRUPPI["carta"])]:
        assert len(nella_lingua(gruppo, parola, lingua)) <= massimo, (lingua, parola)
    assert len(",".join(nella_lingua("riga", r, lingua) for r in GRUPPI["riga"])) <= 60


@pytest.mark.parametrize("lingua", LINGUE)
def test_le_carte_si_scrivono_come_il_bot_le_mostra(lingua: str) -> None:
    for parola in GRUPPI["carta"]:
        assert italiana("carta", t(f"eco_term_{parola}", lingua)) == parola


@pytest.mark.parametrize("lingua", STRANIERE)
def test_gli_esempi_delle_descrizioni_si_possono_scrivere(lingua: str) -> None:
    parametri = _comandi(lingua)["parametri"]
    orari = CITATE.search(parametri["admin-ticket-opzioni orari:orari"]).group(1)
    assert orari_da_salvare(orari) == "lun-ven 09:00-18:00; sab 10:00-12:00"
    giorni = re.split(r"[:：]", parametri["admin-ai boss imposta:giorni"], maxsplit=1)[1]
    esempi = [p.strip() for p in re.split(r", |、", giorni)]
    assert None not in [leggi_giorni(e) for e in esempi], esempi
    assert leggi_giorni(esempi[-1]) == list(range(7))
    escludi = re.search(r"23-7.*", parametri["admin-automazioni inneschi aggiungi:escludi"]).group()
    assert leggi_escludi(escludi.rstrip(" )）。.")) == "23-7 sab dom"
    valore = parametri["admin-automazioni inneschi aggiungi:valore"]
    guidati = re.findall(r"[^\d(（]+\d\d:\d\d", re.search(r"[(（](.*?)[)）]", valore).group(1))
    assert [orario_guidato(g.strip(" ,、，")) for g in guidati] == ["30 9 * * *", "0 18 * * 1,4"], valore
    righe = re.split(r"[:：]", parametri["level righe:scelta"], maxsplit=1)[1]
    assert leggi_righe(righe) == list(GRUPPI["riga"])
    tolti = re.sub(r"[(（].*", "", re.split(r"[:：]", parametri["admin-ticket-opzioni permessi:togli"], maxsplit=1)[1])
    assert leggi_permessi_negati(tolti) == GRUPPI["permesso"]


@pytest.mark.parametrize("lingua", LINGUE)
def test_gli_esempi_degli_errori_si_possono_scrivere(lingua: str) -> None:
    orari = CITATE.findall(t("ticket_opz_orari_vuoti", lingua))[-1]
    assert leggi_orari(orari).keys() == {0, 1, 2, 3, 4}
    assert [leggi_giorni(g) for g in CITATE.findall(t("ai_boss_non_capisco_i_giorni_scrivi_per", lingua))] == [[4], [0, 3]]
    esempio = re.search(r"23-7[^.。]*", t("inn_escludi_non_valido", lingua)).group()
    assert leggi_escludi(esempio) == "23-7 sab dom"


@pytest.mark.asyncio
async def test_scelte_opzioni_e_parole_citate_hanno_il_nome_della_lingua(comandi_veri) -> None:
    """Una parola tra «» nella descrizione italiana che è una scelta, un'altra opzione o una parola fissa: nelle altre lingue c'è il suo nome vero."""
    from core.command_search_logic import raccogli_comandi
    from core.command_translator import nomi_opzioni_del_comando, parametro_tradotto, scelta_tradotta

    comandi = raccogli_comandi(comandi_veri)
    sbagliate = []
    for info in comandi:
        parametri = list(getattr(info.comando, "parameters", ()))
        scelte = {c.name.lower(): c.name for p in parametri for c in p.choices}
        for parametro in parametri:
            for parola in CITATE.findall(str(parametro.description)):
                for lingua in STRANIERE:
                    if parola.lower() in scelte:
                        atteso = scelta_tradotta(scelte[parola.lower()], lingua)
                    elif parola in {p.name for p in parametri}:
                        atteso = nomi_opzioni_del_comando(info.comando, lingua).get(parola)
                    elif parola in GRUPPI["togli"]:
                        atteso = nella_lingua("togli", parola, lingua)
                    else:
                        continue
                    testo = parametro_tradotto(info.percorso, parametro.name, lingua)
                    if atteso and atteso.lower() not in testo.lower():
                        sbagliate.append((lingua, info.percorso, parametro.name, atteso, testo))
    assert not sbagliate, sbagliate[:10]


def test_gli_orari_si_salvano_in_italiano_e_si_mostrano_nella_lingua() -> None:
    from datetime import datetime, timezone

    salvati = orari_da_salvare("Mon–Fri 09:00-18:00; SÁB 10:00-12:00")
    assert salvati == "lun-ven 09:00-18:00; sab 10:00-12:00"
    assert orari_come_testo(salvati, "UTC", "en-US") == "mon-fri 09:00-18:00; sat 10:00-12:00 (UTC)"
    assert in_orario(salvati, "UTC", datetime(2026, 12, 21, 10, tzinfo=timezone.utc))
    assert not in_orario(salvati, "UTC", datetime(2026, 12, 20, 10, tzinfo=timezone.utc))
    assert traduci_giorni("23-7 sab dom", "de") == "23-7 sa so"


def test_parole_sconosciute_e_vuote() -> None:
    assert e_parola(None, "nessuno") is False
    assert e_parola("", "nessuno") is False
    assert e_parola("tutti", "nessuno") is False
    assert italiana("giorno", "xyz") is None
    assert elenco("permesso", "links, boh") == (["link"], "boh")
    assert leggi_righe("cash,cash") is None and leggi_righe("cash,boh") is None
    assert orario_guidato("0 9 * * 1") is None and orario_guidato("boh 09:30") is None
    assert pulisci("  Mié、 Sáb ") == "mie, sab"


@pytest.mark.asyncio
async def test_un_comando_si_scrive_col_nome_della_propria_lingua(comandi_veri) -> None:
    from core.comandi_diretti import DIRETTI

    for lingua in LINGUE:
        assert percorso_italiano("/" + percorso_localizzato("immagini meme", lingua)) == "immagini meme"
        assert percorso_italiano(percorso_localizzato("giochi", lingua).upper()) == "giochi"
    assert percorso_italiano("non esiste") == "non esiste"
    for diretto in DIRETTI:
        assert percorso_italiano(diretto) == diretto, "un nome diretto non deve diventare un altro comando"


@pytest.mark.parametrize("lingua", LINGUE)
def test_ogni_scelta_dei_tornei_e_tradotta(lingua: str) -> None:
    if lingua == "it":
        return
    scelte = _comandi(lingua)["scelte"]
    for nome in ("eula", "contratti", "privacy", "regolamento", "richiesto", "vietato", "facoltativo", "girone", "eliminazione"):
        assert scelte.get(nome), (lingua, nome)
