"""
tests/test_ai_istruzioni_inglese.py
===================================
D178 (#180): le istruzioni date all'AI sono in inglese; la lingua della risposta la dice una sola riga
(`riga_lingua`, composta da `componi_messaggi`). I comandi solo per l'owner restano in italiano.
"""

import json
import re

import pytest

from core import (
    ai_bozza_logic, ai_privacy_logic, ai_ricerca_logic, ai_staff_logic, automod_assistente_logic, boss_logic, cerca_ai_logic,
    dungeon_logic, moderazione_traduci, odio_giudizio_logic, ricerca_web_logic, riepilogo_logic, segnalazioni_logic,
    spiriti_logic, ticket_ai_logic, ticket_ai_parole_logic, user_app_assistente_logic, user_app_messaggi,
)
from core import ai_guardrail_logic as guardia
from core.ai_testi_logic import chiave_libreria
from core import ai_testi_logic as testi

# Parole che in un testo inglese non compaiono: se ci sono, l'istruzione è rimasta in italiano.
_ITALIANO = re.compile(
    r"\b(rispondi|scrivi|sei|solo|testo|utente|messaggio|della|delle|nella|nel|che|non|una|uno|il|la|le|gli|di|dei|con|tra|ogni|"
    r"nella|come|dal|dai|alla|alle|quando|oppure|altrimenti|usa|scegli|traduci|classifica)\b",
    re.IGNORECASE,
)


def _tutte() -> dict[str, str]:
    voci = {f"testi.ISTRUZIONI[{k}]": v for k, v in testi.ISTRUZIONI.items() if v}
    voci.update({
        "ISTRUZIONI_FISSE": guardia.ISTRUZIONI_FISSE, "bozza": ai_bozza_logic.ISTRUZIONI, "spiriti": spiriti_logic.ISTRUZIONI_FINALE,
        "ticket_traduci": ticket_ai_logic.istruzioni_traduzione("en"), "ticket_scegli": ticket_ai_logic.ISTRUZIONI_SCEGLI,
        "ticket_ruolo": ticket_ai_logic.ISTRUZIONI_RUOLO, "traduci_moderazione": moderazione_traduci.ISTRUZIONI_AI,
        "ticket_parole": ticket_ai_parole_logic.ISTRUZIONI, "app": user_app_assistente_logic.ISTRUZIONI,
        "segnalazioni": segnalazioni_logic.ISTRUZIONI, "automod": automod_assistente_logic.ISTRUZIONI,
        "incidente": ai_staff_logic.ISTRUZIONI_INCIDENTE, "log": ai_staff_logic.ISTRUZIONI_LOG,
        "odio": odio_giudizio_logic.ISTRUZIONI, "boss": boss_logic.ISTRUZIONI_MOSTRO,
        "piano": ai_ricerca_logic.ISTRUZIONI_PIANO, "stato": ai_ricerca_logic.ISTRUZIONI_STATO,
        "ricerca_web": ricerca_web_logic.ISTRUZIONI, "privacy": ai_privacy_logic.ISTRUZIONI,
        "tono": riepilogo_logic.ISTRUZIONI_TONO, "discussioni": riepilogo_logic.ISTRUZIONI_DISCUSSIONI,
        "dungeon_storia": dungeon_logic.istruzioni_storia("pirates"), "dungeon_nodo": dungeon_logic.istruzioni_nodo("pirates", ["a", "b"]),
        "app_traduci": user_app_messaggi.istruzioni_ai("traduci", "ja"), "app_spiega": user_app_messaggi.istruzioni_ai("spiega", "ja"),
    })
    voci.update({f"cerca[{tipo}]": cerca_ai_logic.istruzioni(tipo) for tipo in cerca_ai_logic.TIPI_RICERCA})
    return voci


@pytest.mark.parametrize("nome", sorted(_tutte()))
def test_ogni_istruzione_e_in_inglese(nome):
    testo = _tutte()[nome]
    # i valori dei JSON che il codice legge (es. "moderatore") e gli esempi tra virgolette non contano
    senza_esempi = re.sub(r'"[^"]*"|«[^»]*»|\'[^\']*\'', " ", testo)
    assert not _ITALIANO.findall(senza_esempi), (nome, _ITALIANO.findall(senza_esempi))


def test_i_json_letti_dal_codice_non_cambiano():
    assert '"violazione"' in testi.ISTRUZIONI["moderazione"] and '"gravita"' in testi.ISTRUZIONI["moderazione"]
    assert '"categoria"' in segnalazioni_logic.ISTRUZIONI and "spam|insulti|truffa|altro" in segnalazioni_logic.ISTRUZIONI
    assert '"ruolo": "moderatore"' in ticket_ai_logic.ISTRUZIONI_RUOLO
    assert '"verdetto"' in odio_giudizio_logic.ISTRUZIONI and '"insulto"' in odio_giudizio_logic.ISTRUZIONI
    assert '"azione": "eseguire|chiarire|rifiutare"' in ai_privacy_logic.ISTRUZIONI
    assert '"passi"' in ai_ricerca_logic.ISTRUZIONI_PIANO and '"parole"' in ticket_ai_parole_logic.ISTRUZIONI
    assert '"nome"' in boss_logic.ISTRUZIONI_MOSTRO and '"frasi"' in boss_logic.ISTRUZIONI_MOSTRO
    assert '"filtro"' in automod_assistente_logic.ISTRUZIONI and "anti_link" in automod_assistente_logic.ISTRUZIONI
    assert '"nomi"' in ai_staff_logic.ISTRUZIONI_LOG and '"ore"' in ai_staff_logic.ISTRUZIONI_LOG
    assert '"successo"' in dungeon_logic.istruzioni_storia("") and '"prova": "forza|astuzia|magia"' in dungeon_logic.istruzioni_nodo("", [])
    assert '"numero"' in ticket_ai_logic.ISTRUZIONI_SCEGLI


def test_una_sola_riga_dice_la_lingua_della_risposta():
    messaggi = guardia.componi_messaggi("Summarize it.", "ciao", lingua="ja")
    sistema = messaggi[0]["content"]
    assert "Japanese" in sistema and "'ja'" in sistema
    assert "Rispondi" not in sistema and "Sei l'assistente" not in sistema
    assert sistema.count("language") == 1 or "Write the reply in" in sistema
    inglese = guardia.componi_messaggi("x", "ciao", lingua="en-US")[0]["content"]
    assert "English" in inglese
    assert "Chinese" in guardia.componi_messaggi("x", "ciao", lingua="zh-CN")[0]["content"]
    assert "Spanish" in guardia.componi_messaggi("x", "ciao", lingua="es-ES")[0]["content"]
    senza = guardia.componi_messaggi("x", "ciao")[0]["content"]
    assert "Write the reply in" not in senza
    assert messaggi[-1]["content"] == "<<<\nciao\n>>>"  # il testo dell'utente resta un dato separato


def test_riga_lingua_con_codice_sconosciuto_usa_il_codice():
    assert "xx" in guardia.riga_lingua("xx")
    assert guardia.nome_lingua_en("en-US") == "English" and guardia.nome_lingua_en("pt") == "Portuguese"


def test_le_istruzioni_di_traduzione_dicono_la_lingua_di_arrivo_in_inglese():
    assert "Japanese" in ticket_ai_logic.istruzioni_traduzione("ja")
    assert "Japanese" in user_app_messaggi.istruzioni_ai("traduci", "ja")
    assert "Japanese" in user_app_messaggi.istruzioni_ai("spiega", "ja")


async def test_le_funzioni_dei_giochi_chiedono_la_lingua_del_server(clean_db, monkeypatch):
    """Dungeon, mostro, riepilogo: il messaggio al fornitore porta la riga della lingua (del server o di chi gioca)."""
    from cogs.ai import dungeon
    from core.ai_servizio import imposta_servizio_ai
    from core.repositories.ai_gioco_repo import ai_gioco_repo
    from core.repositories.ai_repo import ai_repo
    from tests.support.ai_finto import TrasportoFinto, fornitore, servizio_finto

    for r in (ai_gioco_repo, ai_repo):
        monkeypatch.setattr(r, "_pool_provider", lambda: clean_db)
    storia = {"titolo": "Tower", "inizio": "a", "nodi": [
        {"id": "a", "testo": "A tower.", "scelte": [{"testo": "Climb", "prova": "forza", "difficolta": 1, "successo": "b", "fallimento": "c"},
                                                       {"testo": "Wait", "prova": "magia", "difficolta": 1, "successo": "b", "fallimento": "c"}]},
        {"id": "b", "testo": "Won.", "finale": True, "esito": "vittoria"}, {"id": "c", "testo": "Lost.", "finale": True, "esito": "sconfitta"}]}
    servizio, trasporto = servizio_finto(ai_repo, fornitori=[fornitore(fascia="media")], trasporto=TrasportoFinto(risposte={"alfa": json.dumps(storia)}))
    imposta_servizio_ai(servizio)
    try:
        await ai_repo.registra_consenso(9501, 9502, True)
        _, nuova = await dungeon.scegli_storia(9501, 9502, "fantasy", "", "ja")
        assert nuova.titolo == "Tower"
        sistema = trasporto.chiamate[-1][1][0]["content"]
        assert "Japanese" in sistema and "Write the reply in" in sistema
        # la storia scritta per il giapponese resta nella libreria del giapponese: un server italiano non la riceve
        assert await ai_gioco_repo.storie_conta(chiave_libreria("fantasy", "ja")) == 1
        assert await ai_gioco_repo.storie_conta(chiave_libreria("fantasy", "it")) == 0
        assert chiave_libreria("fantasy", "it") == "fantasy"  # la libreria italiana di prima resta la stessa
    finally:
        imposta_servizio_ai(None)
