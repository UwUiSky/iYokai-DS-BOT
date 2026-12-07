"""
tests/test_motivi_salvati.py
============================
D176 (#180): i testi liberi che il bot salva (motivi predefiniti) si scrivono in italiano nei server italiani e in
inglese negli altri; il bottone «Traduci» riconosce quei testi senza chiamare l'AI.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from core import i18n, motivi_salvati as ms

CHIAVI = ("dati_nessun_motivo", "dati_azione_esterna", "dati_chiusura_di_massa", "dati_blocco_senza_motivo")


def test_lingua_dati_italiano_solo_per_it():
    assert ms.lingua_dati("it") == "it"
    for altra in ("en", "en-US", "de", "ja", "ru", None):
        assert ms.lingua_dati(altra) == "en-US"


def test_le_chiavi_esistono_in_tutte_le_lingue():
    catalogo = i18n.carica_catalogo()
    for lingua in i18n.LINGUE:
        for chiave in CHIAVI:
            assert catalogo[lingua].get(chiave), (lingua, chiave)


@pytest.mark.parametrize("server,atteso", [("it", "it"), ("en", "en-US"), ("de", "en-US"), ("ja", "en-US")])
async def test_testo_salvato_segue_la_lingua_del_server(monkeypatch, server, atteso):
    async def lingua(guild_id):
        return server
    monkeypatch.setattr(i18n, "lingua_server", lingua)
    assert await ms.testo_salvato(5, "dati_nessun_motivo") == i18n.t("dati_nessun_motivo", atteso)


async def test_motivo_non_indicato_in_inglese_su_server_non_italiano(monkeypatch):
    from cogs.moderation import _shared

    async def lingua(guild_id):
        return "en"
    monkeypatch.setattr(i18n, "lingua_server", lingua)
    monkeypatch.setattr(_shared.moderation_opzioni, "leggi", AsyncMock(return_value=MagicMock(motivo_obbligatorio=False)))
    interazione = MagicMock()
    interazione.guild.id = 9
    assert await _shared.risolvi_motivo(interazione, None) == i18n.t("dati_nessun_motivo", "en-US")
    assert i18n.t("dati_nessun_motivo", "en-US") != i18n.t("dati_nessun_motivo", "it")


async def test_motivo_non_indicato_in_italiano_su_server_italiano(monkeypatch):
    from cogs.moderation import _shared

    async def lingua(guild_id):
        return "it"
    monkeypatch.setattr(i18n, "lingua_server", lingua)
    monkeypatch.setattr(_shared.moderation_opzioni, "leggi", AsyncMock(return_value=MagicMock(motivo_obbligatorio=False)))
    interazione = MagicMock()
    interazione.guild.id = 9
    assert await _shared.risolvi_motivo(interazione, None) == _shared.MOTIVO_NON_INDICATO == "Nessun motivo indicato"


def test_caso_esterno_ha_il_motivo_nella_lingua_data():
    from core.moderation_casi_esterni_logic import caso_da_voce

    assert caso_da_voce("kick", None, lingua="it").motivo == i18n.t("dati_azione_esterna", "it")
    assert caso_da_voce("kick", None, lingua="en").motivo == i18n.t("dati_azione_esterna", "en-US")
    assert caso_da_voce("kick", "spam", lingua="en").motivo == "spam"


def test_il_bottone_riconosce_i_motivi_salvati_in_inglese_su_server_tedesco():
    """Server tedesco: le etichette sono in tedesco, il motivo salvato in inglese: nessuna chiamata all'AI."""
    from core import moderazione_traduci as mt

    testo = i18n.t("dati_nessun_motivo", "en-US")
    assert mt.riconosci_salvato(testo, "de") is not None
    assert mt.riconosci_salvato("spam", "de") is None


def test_bottone_traduci_ha_il_custom_id_fisso_e_la_vista_lo_usa():
    from core import moderazione_traduci as mt

    b = mt.bottone_traduci("Traduci")
    assert b.custom_id == mt.CUSTOM_ID and b.label == "Traduci"
    assert [x.custom_id for x in mt.VistaTraduci().children] == [mt.CUSTOM_ID]


def test_i_messaggi_con_motivi_salvati_hanno_il_bottone():
    """Storico, scheda del caso e appelli mostrano motivi salvati: il bottone c'e' (un solo punto: `traducibile`)."""
    import inspect
    from cogs.moderation import case_system

    sorgente = inspect.getsource(case_system)
    assert sorgente.count("await traducibile(interaction.guild, embed=embed)") >= 2
