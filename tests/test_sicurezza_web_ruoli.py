"""
tests/test_sicurezza_web_ruoli.py
=================================
W1: chi ha solo il ruolo «scrittura» non cambia ruoli né impostazioni di staff e sicurezza, da nessuna rotta;
e nessuno mette un ruolo che non potrebbe dare lui (SICUREZZA.md E2).
Funzioni coperte: SPEC §24.8 (CFG-002)
"""

import pytest

from core import config_impostazioni as ci
from core import web_panel_accesso as accesso
from core import web_panel_logic as regole
from core.database import db
from tests.support.discord_fakes import fake_role
from tests.test_panel_accesso import (  # noqa: F401
    ADMIN, GUILD, R_ALTRO, R_SCRITTURA, SCRITTORE, _come, _csrf, _imposta, ambiente,
)

# Il livello atteso, scritto qui a mano: se lo schema cambia idea il test lo dice.
MODULI_DI_STAFF = {
    "tickets", "moderation_actions", "moderation_report", "automod", "verify", "spam_trap",
    "logging_basic", "logging_advanced",
}

# Ogni rotta del pannello aperta alla «scrittura»: chi ne aggiunge una la scrive qui e dice cosa può cambiare.
ROTTE_SCRITTURA = {
    "/modulo/{nome}",          # le schede: livello per campo, provato sotto
    "/inviti",                 # gemella di /modulo/invites: il ruolo dei link è solo admin
    "/ai", "/ai/altro", "/ai/interruttori",  # nessun ruolo né impostazione di staff
    "/vocali", "/editor/embed", "/editor/benvenuto", "/ticket/{ticket}/rispondi",
    "/editor/benvenuto/immagine", "/editor/benvenuto/sfondo",  # solo l'aspetto dell'immagine di benvenuto
}


@pytest.fixture(autouse=True)
def senza_limite_di_frequenza(monkeypatch):
    monkeypatch.setattr(regole.LimiteFrequenza, "consenti", lambda self, chiave: True)


def _campi():
    return [(nome, campo) for nome in ci.SCHEDE for campo in ci.campi_modulo(nome)]


def test_le_rotte_in_scrittura_sono_tutte_note():
    attuali = {p.removeprefix("/server/{guild_id}") for (m, p), liv in accesso.TABELLA_ROTTE.items() if liv == accesso.SCRITTURA}
    assert attuali == ROTTE_SCRITTURA


def test_il_livello_di_ogni_campo_e_deciso_dallo_schema():
    for nome, campo in _campi():
        atteso = campo.tipo == ci.RUOLO or nome in MODULI_DI_STAFF
        assert ci.richiede_admin(nome, campo.chiave) is atteso, (nome, campo.chiave)


def test_le_pagine_solo_admin_e_le_schede_gemelle_chiedono_lo_stesso_livello():
    """Ogni area con una scrittura solo-admin ha le schede del modulo gemello solo-admin, campo per campo."""
    gemelle = {"ticket": ["tickets"], "automod": ["automod"], "sicurezza": ["verify", "spam_trap"],
               "moderazione": ["moderation_actions", "moderation_report"], "log-personalizzati": ["logging_basic", "logging_advanced"]}
    for area, moduli in gemelle.items():
        solo_admin = [p for (m, p), liv in accesso.TABELLA_ROTTE.items()
                      if m == "POST" and liv == accesso.ADMIN and p.startswith(f"/server/{{guild_id}}/{area}")]
        assert solo_admin, area
        for nome in moduli:
            assert all(ci.richiede_admin(nome, c.chiave) for c in ci.campi_modulo(nome)), nome


@pytest.mark.asyncio
async def test_la_scrittura_non_cambia_ruoli_ne_impostazioni_di_staff(ambiente):  # noqa: F811
    await _imposta(ambiente, "scrittura", [R_SCRITTURA])
    client = await _come(ambiente, SCRITTORE)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}")
        for nome, campo in _campi():
            risposta = await client.post(
                f"/server/{GUILD}/modulo/{nome}", data={"csrf": csrf, "chiave": campo.chiave, "valore": str(R_SCRITTURA)},
                allow_redirects=False,
            )
            vietato = campo.tipo == ci.RUOLO or nome in MODULI_DI_STAFF
            assert (risposta.status == 403) is vietato, (nome, campo.chiave, risposta.status)
            if vietato:
                assert await db.get_guild_setting(GUILD, campo.chiave) is None, (nome, campo.chiave)
        link = await client.post(
            f"/server/{GUILD}/inviti", data={"csrf": csrf, "ruolo_id": str(R_SCRITTURA)}, allow_redirects=False
        )
        assert link.status == 403
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_l_admin_non_mette_un_ruolo_sopra_il_suo(ambiente):  # noqa: F811
    capo = fake_role(7999, "Capo", position=50)
    ambiente.ruoli[7999] = capo
    ambiente.guild.roles = list(ambiente.ruoli.values())
    ambiente.membri[ADMIN].top_role = fake_role(7998, "Basso", position=10)
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}")

        async def prova(percorso, dati):
            r = await client.post(f"/server/{GUILD}{percorso}", data={"csrf": csrf, **dati}, allow_redirects=False)
            return r.headers.get("Location", str(r.status))

        dove = await prova("/modulo/tickets", {"chiave": "ticket_support_role_id", "valore": "7999"})
        assert "non_valido" in dove
        assert await db.get_guild_setting(GUILD, "ticket_support_role_id") is None
        assert "ruolo_non_valido" in await prova("/ticket/impostazioni", {"azione": "ruolo_aggiungi", "ruolo": "7999"})
        rifiuto = await prova("/sicurezza/trappola", {"ruoli_staff": "7999"})
        assert "pari o sopra il tuo ruolo" in await (await client.get(rifiuto)).text()
        assert 7999 not in (await db.get_guild_setting(GUILD, "spam_trap_staff_role_ids", []) or [])
        # un ruolo sotto il suo si mette
        assert "salvato" in await prova("/modulo/tickets", {"chiave": "ticket_support_role_id", "valore": str(R_ALTRO)})
    finally:
        await client.close()
