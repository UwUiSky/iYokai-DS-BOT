"""
tests/test_config_impostazioni.py
=================================
SPEC §24.2 (#91): impostazioni interne dei moduli, un punto unico per la pagina del pannello. Stessi controlli
dello schema, storico, niente chiavi riservate al proprietario.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import core.database as database_module
from core import config_impostazioni as ci
from core.config_schema import ImpostazioneNonValida
from core.database import db
from core import i18n

G = 4400


def _ruolo(i, nome, default=False, managed=False):
    return SimpleNamespace(id=i, name=nome, is_default=lambda: default, managed=managed)


def _guild():
    ruoli = [_ruolo(G, "@everyone", default=True), _ruolo(11, "Mod"), _ruolo(12, "Bot", managed=True)]
    testo = [SimpleNamespace(id=21, name="log"), SimpleNamespace(id=22, name="generale")]
    voce = [SimpleNamespace(id=31, name="Musica")]
    g = MagicMock()
    g.id, g.roles, g.text_channels, g.voice_channels = G, ruoli, testo, voce
    g.get_role = lambda i: next((r for r in ruoli if r.id == i), None)
    g.get_channel = lambda i: next((c for c in testo + voce if c.id == i), None)
    g.owner_id = 9  # chi scrive nei test è il proprietario: per lui non c'è gerarchia (E2)
    g.get_member = lambda uid: SimpleNamespace(id=uid)
    return g


@pytest.fixture
async def guild(monkeypatch, clean_db):
    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    await db.ensure_guild_exists(G)
    return _guild()


def test_ogni_chiave_delle_schede_e_nello_schema_con_un_controllo():
    storia = ci._storia()
    for nome, campi in ci.SCHEDE.items():
        for c in campi:
            assert c.chiave in storia.SETTINGS_SCHEMA, (nome, c.chiave)
            assert storia.SETTINGS_SCHEMA[c.chiave] in storia.CONTROLLI_PER_TIPO
            if c.tipo == ci.SCELTA:
                assert ci._scelte(storia.SETTINGS_SCHEMA[c.chiave]), c.chiave


def test_riservate_al_proprietario_non_compaiono():
    storia = ci._storia()
    tutte = {c.chiave for nome in ci.SCHEDE for c in ci.campi_modulo(nome)}
    assert not tutte & set(storia.CHIAVI_SOLO_PROPRIETARIO)
    assert ci.campi_modulo("inesistente") == ()


async def test_valori_con_opzioni(guild):
    await db.set_guild_setting(G, "verify_captcha_tipo", "immagine")
    righe = {r["chiave"]: r for r in await ci.valori_modulo(guild, "verify")}
    assert righe["verify_captcha_tipo"]["valore"] == "immagine" and righe["verify_captcha_tipo"]["scelte"] == ("testo", "immagine")
    assert righe["verify_unverified_role_id"]["opzioni"] == [(11, "Mod")]  # niente @everyone né ruoli dei bot
    musica = {r["chiave"]: r for r in await ci.valori_modulo(guild, "music")}
    assert musica["music_allowed_voice_channel_id"]["opzioni"] == [(31, "Musica")]
    assert [r["chiave"] for r in await ci.valori_modulo(guild, "suggestions")][0] == "suggestions_channel_id"


async def test_scrive_con_storico_e_non_riscrive_il_uguale(guild):
    assert await ci.imposta_impostazione(guild, "music", "music_max_volume", "150", 9) is True
    assert await db.get_guild_setting(G, "music_max_volume") == 150
    assert await ci.imposta_impostazione(guild, "music", "music_max_volume", "150", 9) is False
    assert await ci.imposta_impostazione(guild, "music", "music_stay_when_queue_ends", "1", 9) is True
    assert await db.get_guild_setting(G, "music_stay_when_queue_ends") is True


async def test_canale_e_ruolo_devono_esistere_e_vuoto_toglie(guild):
    assert await ci.imposta_impostazione(guild, "moderation_report", "report_channel_id", "21", 9)
    assert await db.get_guild_setting(G, "report_channel_id") == 21
    for storto in ("999", "abc", str(G)):
        with pytest.raises(ImpostazioneNonValida):
            await ci.imposta_impostazione(guild, "moderation_report", "report_channel_id", storto, 9)
    assert await ci.imposta_impostazione(guild, "moderation_report", "report_channel_id", "", 9)
    assert await db.get_guild_setting(G, "report_channel_id") is None
    assert await ci.imposta_impostazione(guild, "tickets", "ticket_support_role_id", "11", 9)
    with pytest.raises(ImpostazioneNonValida):
        await ci.imposta_impostazione(guild, "tickets", "ticket_support_role_id", "22", 9)  # un canale non è un ruolo


@pytest.mark.parametrize("modulo,chiave,valore", [
    ("music", "music_max_volume", "201"), ("music", "music_max_volume", "x"), ("music", "music_stay_when_queue_ends", "forse"),
    ("verify", "verify_captcha_tipo", "altro"), ("tickets", "ticket_max_per_utente", "6"),
    ("music", "music_banned_words", "x" * 301), ("automod", "automod_parole_base", "1"),
    ("music", "verify_captcha_tipo", "testo"), ("music", "policy_comandi_off", "x"), ("nessuno", "music_max_volume", "1"),
])
async def test_rifiuta_valori_chiavi_e_moduli_sbagliati(guild, modulo, chiave, valore):
    with pytest.raises(ImpostazioneNonValida):
        await ci.imposta_impostazione(guild, modulo, chiave, valore, 9)
    assert await db.get_guild_setting(G, chiave) is None


async def test_canale_del_tipo_giusto(guild):
    """Un canale vocale non va dove serve un canale di testo (e viceversa): i comandi ammettono solo quel tipo."""
    with pytest.raises(ImpostazioneNonValida):
        await ci.imposta_impostazione(guild, "moderation_report", "report_channel_id", "31", 9)
    with pytest.raises(ImpostazioneNonValida):
        await ci.imposta_impostazione(guild, "music", "music_allowed_voice_channel_id", "21", 9)
    assert await ci.imposta_impostazione(guild, "music", "music_allowed_voice_channel_id", "31", 9)


async def test_pagina_senza_tetto_di_25(guild):
    guild.text_channels = [SimpleNamespace(id=100 + i, name=f"c{i}") for i in range(40)]
    righe = {r["chiave"]: r for r in await ci.valori_modulo(guild, "moderation_report")}
    assert len(righe["report_channel_id"]["opzioni"]) == 40
    assert await ci.imposta_impostazione(guild, "moderation_report", "report_channel_id", "139", 9)


async def test_ruolo_non_verificato_con_il_controllo_del_comando(guild, monkeypatch):
    """Come `/verify opzioni`: il ruolo che il bot dà a chi entra passa da check_role_assignable con chi lo sceglie."""
    autore = SimpleNamespace(id=9)
    guild.get_member = lambda i: autore if i == 9 else None
    visti = []

    def controllo(g, ruolo, attore, *, self_service, lingua):
        visti.append((ruolo.id, attore, self_service, lingua))
        return "Questo ruolo è pari o sopra il tuo ruolo più alto: non puoi usarlo qui."

    monkeypatch.setattr(ci, "check_role_assignable", controllo)
    with pytest.raises(ImpostazioneNonValida) as rifiuto:
        await ci.imposta_impostazione(guild, "verify", "verify_unverified_role_id", "11", 9, "en")
    assert "sopra il tuo ruolo" in i18n.testo_errore(rifiuto.value, "en")  # il motivo arriva già scritto da check_role_assignable
    assert visti == [(11, autore, True, "en")]
    with pytest.raises(ImpostazioneNonValida):
        await ci.imposta_impostazione(guild, "verify", "verify_unverified_role_id", "11", 777)  # non è nel server
    assert await db.get_guild_setting(G, "verify_unverified_role_id") is None
    monkeypatch.setattr(ci, "check_role_assignable", lambda *a, **k: None)
    assert await ci.imposta_impostazione(guild, "verify", "verify_unverified_role_id", "11", 9)


def test_moduli_log_e_livelli_hanno_la_loro_scheda():
    """24.2: le impostazioni già validate dello schema per log e livelli hanno una pagina nel pannello."""
    chiavi = {n: {c.chiave for c in ci.campi_modulo(n)} for n in ("logging_basic", "logging_advanced", "leveling")}
    assert chiavi["logging_basic"] == {"log_channel_id", "log_webhook"}
    assert chiavi["logging_advanced"] == {"log_webhook", "log_webhook_utente"}
    assert chiavi["leveling"] == {"progressi_attivi", "progressi_obiettivo_server", "negozio_web"}


async def test_scrive_le_schede_nuove_con_i_controlli_dello_schema(guild):
    assert await ci.imposta_impostazione(guild, "leveling", "progressi_obiettivo_server", "500", 9)
    assert await db.get_guild_setting(G, "progressi_obiettivo_server") == 500
    for male in ("10", "999999", "abc"):
        with pytest.raises(ci.ImpostazioneNonValida):
            await ci.imposta_impostazione(guild, "leveling", "progressi_obiettivo_server", male, 9)
    assert await ci.imposta_impostazione(guild, "logging_basic", "log_channel_id", "21", 9)
    with pytest.raises(ci.ImpostazioneNonValida):  # un canale che non è di questo server
        await ci.imposta_impostazione(guild, "logging_basic", "log_channel_id", "99999", 9)
    with pytest.raises(ci.ImpostazioneNonValida):  # una chiave di un altro modulo non passa da qui
        await ci.imposta_impostazione(guild, "leveling", "log_channel_id", "21", 9)


async def test_colore_del_captcha_si_scrive_come_esadecimale(guild):
    """WP1: `#rrggbb` diventa il numero dello schema; vuoto toglie; il resto è rifiutato."""
    assert ci.colore_da_testo("#C24A3A") == 0xC24A3A and ci.colore_in_testo(0xC24A3A) == "#c24a3a" and ci.colore_in_testo(None) == ""
    assert await ci.imposta_impostazione(guild, "verify", "verify_captcha_colore", "#c24a3a", 9)
    assert await db.get_guild_setting(G, "verify_captcha_colore") == 0xC24A3A
    righe = {r["chiave"]: r for r in await ci.valori_modulo(guild, "verify")}
    assert righe["verify_captcha_colore"]["valore"] == "#c24a3a"
    for male in ("rosso", "#12345", "#12345g", "16777216", "#1234567"):
        with pytest.raises(ci.ImpostazioneNonValida):
            await ci.imposta_impostazione(guild, "verify", "verify_captcha_colore", male, 9)
    assert await ci.imposta_impostazione(guild, "verify", "verify_captcha_colore", "", 9)
    assert await db.get_guild_setting(G, "verify_captcha_colore") is None


async def test_i_ruoli_che_il_bot_da_da_solo_passano_dal_controllo_dei_ruoli(guild, monkeypatch):
    """WP1: mute, isolamento e «secondo account» come i comandi: un ruolo che il bot non può dare è rifiutato."""
    for modulo, chiave in (("moderation_actions", "mute_role_id"), ("moderation_actions", "isolamento_role_id"), ("verify", "verify_alt_ruolo_id")):
        assert chiave in ci.RUOLI_DATI_DAL_BOT
        monkeypatch.setattr(ci, "check_role_assignable", lambda *a, **k: "no")
        with pytest.raises(ci.ImpostazioneNonValida):
            await ci.imposta_impostazione(guild, modulo, chiave, "11", 9)
        assert await db.get_guild_setting(G, chiave) is None


async def test_testi_lunghi_e_scelte_nuove(guild):
    righe = {r["chiave"]: r for r in await ci.valori_modulo(guild, "verify")}
    assert righe["verify_testo_pagina"]["lunghezza"] == 1500 and righe["verify_paesi"]["lunghezza"] >= 1
    assert righe["verify_captcha_misura"]["scelte"] == ("piccola", "media", "grande")
    assert await ci.imposta_impostazione(guild, "verify", "verify_testo_pagina", "x" * 1500, 9)
    with pytest.raises(ci.ImpostazioneNonValida):
        await ci.imposta_impostazione(guild, "verify", "verify_testo_pagina", "x" * 1501, 9)
    with pytest.raises(ci.ImpostazioneNonValida):
        await ci.imposta_impostazione(guild, "verify", "verify_captcha_misura", "enorme", 9)
    with pytest.raises(ci.ImpostazioneNonValida):
        await ci.imposta_impostazione(guild, "verify", "verify_captcha_lunghezza", "9", 9)
    assert await ci.imposta_impostazione(guild, "music", "music_audio_only", "1", 9)
    assert await ci.imposta_impostazione(guild, "voice_temp", "voicetemp_scorta", "1", 9)
    assert await ci.imposta_impostazione(guild, "moderation_actions", "appelli_timeout", "1", 9)
