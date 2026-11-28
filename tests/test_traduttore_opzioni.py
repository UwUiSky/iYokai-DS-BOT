"""
tests/test_traduttore_opzioni.py
================================
Il traduttore dei comandi gestisce anche i NOMI delle opzioni (`parameter_name`) e delle scelte (`choice_name`)
(#77, D1): chiavi nelle sezioni `opzioni` e `scelte` di locales/<lingua>/comandi.json. Una traduzione non valida
o che scontra con un'altra opzione dello stesso comando si scarta e resta l'italiano.
"""

import discord
import pytest
from discord import app_commands

from core import command_translator as tr

pytestmark = pytest.mark.asyncio

L = app_commands.TranslationContextLocation


@pytest.fixture
def dati(monkeypatch):
    """Dati finti: tutte le lingue vuote, tranne «fr» che il test riempie (non si usano le traduzioni vere)."""
    for lingua in tr.LINGUE:
        monkeypatch.setitem(tr.carica_tutte(), lingua, {s: {} for s in tr.SEZIONI})
    return tr.carica_tutte()["fr"]


def _comando():
    gruppo = app_commands.Group(name="prova", description="Prova")

    @gruppo.command(name="vai", description="Vai")
    @app_commands.choices(tipo=[app_commands.Choice(name="Rosso", value="r"), app_commands.Choice(name="Blu", value="b")])
    async def vai(interaction: discord.Interaction, utente: str, canale: str, tipo: str = "r"):
        ...

    return gruppo, gruppo.get_command("vai")


def _ctx_param(comando, nome):
    return app_commands.TranslationContext(location=L.parameter_name, data=next(p for p in comando.parameters if p.name == nome))


def _ctx_scelta(comando, nome):
    scelta = next(c for p in comando.parameters for c in p.choices if c.name == nome)
    return app_commands.TranslationContext(location=L.choice_name, data=scelta)


async def test_nome_opzione_tradotto_dalla_chiave_generale(dati):
    _, cmd = _comando()
    dati["opzioni"]["utente"] = "membre"
    assert tr.tradotto_per(_ctx_param(cmd, "utente"), "fr") == "membre"
    assert tr.tradotto_per(_ctx_param(cmd, "canale"), "fr") is None  # nessuna traduzione: resta l'italiano


async def test_la_chiave_del_comando_vince_su_quella_generale(dati):
    _, cmd = _comando()
    dati["opzioni"]["utente"] = "membre"
    dati["opzioni"]["prova vai:utente"] = "personne"
    assert tr.tradotto_per(_ctx_param(cmd, "utente"), "fr") == "personne"


@pytest.mark.parametrize("cattivo", ["Membre", "mem bre", "a" * 33, "mem!bre", ""])
async def test_nome_opzione_non_valido_si_scarta(dati, cattivo):
    _, cmd = _comando()
    dati["opzioni"]["utente"] = cattivo
    assert tr.tradotto_per(_ctx_param(cmd, "utente"), "fr") is None


async def test_due_opzioni_con_lo_stesso_nome_tradotto_restano_in_italiano(dati):
    _, cmd = _comando()
    dati["opzioni"].update({"utente": "cible", "canale": "cible"})
    assert tr.tradotto_per(_ctx_param(cmd, "utente"), "fr") is None
    assert tr.tradotto_per(_ctx_param(cmd, "canale"), "fr") is None


async def test_traduzione_uguale_al_nome_di_un_altra_opzione_cede(dati):
    _, cmd = _comando()
    dati["opzioni"]["utente"] = "canale"  # scontra con l'opzione italiana «canale» che non è tradotta
    assert tr.tradotto_per(_ctx_param(cmd, "utente"), "fr") is None
    assert tr.nomi_opzioni_del_comando(cmd, "fr") == {"utente": "utente", "canale": "canale", "tipo": "tipo"}


async def test_nome_scelta_tradotto_e_limiti(dati):
    _, cmd = _comando()
    dati["scelte"]["Rosso"] = "Rouge"
    dati["scelte"]["Blu"] = "x" * 101
    assert tr.tradotto_per(_ctx_scelta(cmd, "Rosso"), "fr") == "Rouge"
    assert tr.tradotto_per(_ctx_scelta(cmd, "Blu"), "fr") is None


async def test_italiano_e_lingue_senza_dati_non_traducono(dati):
    _, cmd = _comando()
    dati["opzioni"]["utente"] = "membre"
    assert tr.tradotto_per(_ctx_param(cmd, "utente"), "it") is None
    assert tr.tradotto_per(_ctx_param(cmd, "utente"), "de") is None


async def test_il_payload_di_discord_ha_le_localizzazioni_di_opzioni_e_scelte(dati, monkeypatch):
    gruppo, cmd = _comando()
    dati["opzioni"]["utente"] = "membre"
    dati["scelte"]["Rosso"] = "Rouge"
    monkeypatch.setattr(tr, "da_locale_discord", lambda loc: "fr" if loc == discord.Locale.french else None)
    carico = await cmd.get_translated_payload(None, tr.TraduttoreYokai())
    opzioni = {o["name"]: o for o in carico["options"]}
    assert opzioni["utente"]["name_localizations"] == {"fr": "membre"}
    assert "name_localizations" not in opzioni["canale"]
    scelte = {c["name"]: c for c in opzioni["tipo"]["choices"]}
    assert scelte["Rosso"]["name_localizations"] == {"fr": "Rouge"}
    assert "name_localizations" not in scelte["Blu"]


async def test_il_peso_conta_i_nomi_tradotti(dati):
    _, cmd = _comando()
    prima = tr.caratteri_con_traduzioni(cmd)
    dati["opzioni"]["utente"] = "x" * 32
    dati["scelte"]["Rosso"] = "y" * 100
    # «utente» (6) -> stima 8 contro 32 vero (+24); «Rosso» (5) -> stima 7 contro 100 vero (+93)
    assert tr.caratteri_con_traduzioni(cmd) == prima + 24 + 93
