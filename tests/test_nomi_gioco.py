"""
tests/test_nomi_gioco.py
========================
D177 (#180): nomi di gioco (colture, mobili) e nomi e descrizioni dei moduli premium come chiavi tradotte. Nel
database resta la chiave; un nome personalizzato (non e' una chiave nota) si mostra com'e'.
"""

import pytest

from core import i18n, nomi_gioco as ng


@pytest.mark.parametrize("lingua", i18n.LINGUE)
def test_ogni_coltura_e_mobile_ha_il_nome_in_tutte_le_lingue(lingua):
    from core import mondo_logic as ml

    catalogo = i18n.carica_catalogo()[lingua]
    for coltura in ml.COLTURE:
        assert catalogo.get(f"mon_colt_{coltura}"), (lingua, coltura)
    for mobile in ml.MOBILI:
        assert catalogo.get(f"mon_casa_m_{mobile}"), (lingua, mobile)


def test_nome_gioco_nella_lingua_di_chi_guarda():
    assert ng.nome_gioco("coltura", "zucca", "it") == "Zucca"
    assert ng.nome_gioco("coltura", "zucca", "en-US").lower() == "pumpkin"
    assert ng.nome_gioco("mobile", "letto", "ja") != ng.nome_gioco("mobile", "letto", "it")


def test_un_nome_personalizzato_resta_com_era():
    assert ng.nome_gioco("coltura", "Mia Zucca d'oro", "en-US") == "Mia Zucca d'oro"
    assert ng.nome_gioco("categoria_che_non_c_e", "x", "it") == "x"


def test_le_chiavi_salvate_sono_riconosciute():
    assert ng.e_chiave("coltura", "grano") and not ng.e_chiave("coltura", "Grano dorato")


async def test_i_moduli_premium_hanno_nome_e_descrizione_in_tutte_le_lingue(clean_db):
    from core.premium import registry
    from tests.support.full_tree import build_full_bot, close_full_bot

    bot, _ = await build_full_bot()
    try:
        moduli = registry.all_modules()
    finally:
        await close_full_bot(bot)  # i giri dei cog non restano vivi per i test dopo
    assert len(moduli) > 40
    catalogo = i18n.carica_catalogo()
    for m in moduli:
        for lingua in i18n.LINGUE:
            assert catalogo[lingua].get(f"modulo_{m.name}_nome"), (lingua, m.name)
            assert catalogo[lingua].get(f"modulo_{m.name}_desc"), (lingua, m.name)
        assert m.nome_in("it") == m.display_name and m.descrizione_in("it") == m.description
        assert m.nome_in("en-US") and m.descrizione_in("ja")


def test_modulo_sconosciuto_torna_al_testo_di_registrazione():
    from core.premium import PremiumModule

    m = PremiumModule(name="zz_prova", display_name="Nome", description="Descr.", category="utility")
    assert m.nome_in("ja") == "Nome" and m.descrizione_in("de") == "Descr."


async def test_il_pannello_mostra_i_moduli_nella_lingua_del_server(clean_db, monkeypatch):
    from unittest.mock import MagicMock, AsyncMock
    from core import panel_bridge
    from core.premium import PremiumModule, registry

    registry.register(PremiumModule(name="ai", display_name="Intelligenza artificiale", description="x", category="utility")) if registry.get("ai") is None else None
    monkeypatch.setattr(panel_bridge.db, "is_module_active_for_guild", AsyncMock(return_value=True))
    monkeypatch.setattr(panel_bridge, "leggi_ruolo", AsyncMock(return_value=None))
    monkeypatch.setattr(panel_bridge.db, "get_guild_language", AsyncMock(return_value="en"))
    monkeypatch.setattr(i18n, "lingua_server", AsyncMock(return_value="en"))
    guild = MagicMock(id=5, roles=[])
    stato = await panel_bridge.stato_server(guild)
    ai = next(m for m in stato["moduli"] if m["nome"] == "ai")
    assert ai["titolo"] == i18n.t("modulo_ai_nome", "en-US")
