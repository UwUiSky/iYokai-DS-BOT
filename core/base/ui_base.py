"""
core/base/ui_base.py
====================
BaseView e BaseModal (SEC-10, anche LC-4): stessa protezione
blacklist di core/moderazione/blacklist_tree.py ma per bottoni, select e modali —
BlacklistAwareCommandTree copre solo i comandi slash, discord.py
chiama interaction_check() separatamente per ogni componente UI.
Ogni View/Modal del progetto eredita da queste invece che
direttamente da discord.ui.View/discord.ui.Modal.
BaseModal accorcia i testi oltre i limiti di Discord: una traduzione troppo lunga non impedisce alla finestra di aprirsi.
Funzioni coperte: SPEC §17.4/17.5 (SEC-10)
"""

from __future__ import annotations

import logging

import discord

from core.i18n import testo_per
from core.repositories.blacklist_repo import blacklist_repo
from core.allegati_cancello import AllegatiSottoCarico
from core.safe_image import SandboxNonDisponibile

logger = logging.getLogger("iyokai.ui_base")

_MESSAGGIO_ERRORE = "Si è verificato un errore imprevisto. Riprova più tardi."


async def _utente_o_server_in_blacklist(interaction: discord.Interaction) -> bool:
    """
    Vero se l'interazione va rifiutata: utente in blacklist (con
    risposta effimera), o server in blacklist (senza risposta — vedi
    la stessa nota in core/moderazione/blacklist_tree.py: il bot dovrebbe già
    essere uscito da quel server, questo è solo un secondo livello di
    difesa).
    """
    if await blacklist_repo.is_user_blacklisted(interaction.user.id):
        try:
            await interaction.response.send_message(
                await testo_per(interaction, "ui_base_sei_stato_bloccato"), ephemeral=True
            )
        except discord.HTTPException:
            pass
        return True

    if interaction.guild is not None and await blacklist_repo.is_guild_blacklisted(
        interaction.guild.id
    ):
        return True

    return False


async def _rispondi_con_errore(interaction: discord.Interaction, errore: BaseException | None = None) -> None:
    """Risposta effimera a un errore di un componente. Se la sandbox non c'e' (blocco B) il messaggio lo dice chiaro."""
    messaggio = _MESSAGGIO_ERRORE
    chiave = (
        "err_sandbox_non_disponibile" if isinstance(errore, SandboxNonDisponibile)
        else "err_allegati_sotto_carico" if isinstance(errore, AllegatiSottoCarico) else "err_imprevisto"
    )
    try:
        messaggio = await testo_per(interaction, chiave)
    except Exception:  # noqa: BLE001 - se i testi non rispondono resta il messaggio di sempre
        pass
    try:
        if interaction.response.is_done():
            await interaction.followup.send(messaggio, ephemeral=True)
        else:
            await interaction.response.send_message(messaggio, ephemeral=True)
    except discord.HTTPException:
        pass


class BaseView(discord.ui.View):
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return not await _utente_o_server_in_blacklist(interaction)

    async def on_error(
        self, interaction: discord.Interaction, error: Exception, item
    ) -> None:
        logger.exception(
            "Errore in un componente UI (%s): %s", type(item).__name__ if item else "?", error
        )
        await _rispondi_con_errore(interaction, error)


class BaseLayoutView(discord.ui.LayoutView):
    """Come BaseView, per i messaggi con i componenti V2 (D69, B4)."""

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return not await _utente_o_server_in_blacklist(interaction)

    async def on_error(
        self, interaction: discord.Interaction, error: Exception, item
    ) -> None:
        logger.exception(
            "Errore in un componente UI (%s): %s", type(item).__name__ if item else "?", error
        )
        await _rispondi_con_errore(interaction, error)


# Limiti di Discord per i testi di una finestra: oltre, l'intera finestra viene rifiutata.
_MASSIMI_FINESTRA = {"title": 45, "label": 45, "placeholder": 100, "description": 100}
_OPZIONI = {"label": 100, "description": 100}


def _accorcia_testi(nodo: dict, massimi: dict[str, int] = _MASSIMI_FINESTRA) -> None:
    """Accorcia sul posto i testi troppo lunghi di una finestra pronta da inviare (etichette, segnaposto, opzioni)."""
    for campo, massimo in massimi.items():
        testo = nodo.get(campo)
        if isinstance(testo, str) and len(testo) > massimo:
            logger.warning("Testo di una finestra oltre %s caratteri, accorciato (%s): %s", massimo, campo, testo)
            nodo[campo] = testo[: massimo - 1] + "…"
    for figlio in (*nodo.get("components", ()), *([nodo["component"]] if "component" in nodo else ())):
        # Il segnaposto di un menu arriva a 150 caratteri, quello di un campo di testo a 100.
        menu = figlio.get("type") in _TIPI_MENU
        _accorcia_testi(figlio, {**_MASSIMI_FINESTRA, "placeholder": 150} if menu else _MASSIMI_FINESTRA)
    for opzione in nodo.get("options", ()):
        _accorcia_testi(opzione, _OPZIONI)


_TIPI_MENU = {
    t.value for t in (
        discord.ComponentType.string_select, discord.ComponentType.user_select, discord.ComponentType.role_select,
        discord.ComponentType.mentionable_select, discord.ComponentType.channel_select,
    )
}


class BaseModal(discord.ui.Modal):
    def to_dict(self) -> dict:
        pronta = super().to_dict()
        _accorcia_testi(pronta)
        return pronta

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return not await _utente_o_server_in_blacklist(interaction)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        logger.exception("Errore in un modale: %s", error)
        await _rispondi_con_errore(interaction, error)
