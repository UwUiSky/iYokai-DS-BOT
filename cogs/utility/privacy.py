"""
cogs/utility/privacy.py
=======================
I tuoi dati personali: esportazione (art. 15) e richiesta di cancellazione
(art. 17), più il lavoro del proprietario sulle richieste.
Comandi: `/utility privacy esporta|cancella`, `/owner privacy richieste|approva|rifiuta`.
Funzioni coperte: SPEC §19 (NF-04, #37, #75)
Dipende da: core/backup/forget_user_service.py, core/base/data_registry.py, core/utilita/invio_file.py

Ban e kick di sicurezza non si cancellano (#37, #46): la risposta lo dice chiaro.
"""

from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from cogs.utility._owner_pagine import invia_a_pagine
from core import forget_user_service as servizio
from core.i18n import lingua_interazione, lingua_risposta, lingua_utente, t, testo_per
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.database import db
from core.invio_file import invia_file
from cogs.ai._privacy_ai import proposte_per
from core.repositories.data_deletion_request_repo import (
    MOTIVO_MAX,
    STATO_RIFIUTATA,
    data_deletion_request_repo,
)
from core import owner_totp
from core.owner_totp import CodiceTotp

logger = logging.getLogger("iyokai.privacy")

SOTTOGRUPPO_UTENTE = ("privacy", "I tuoi dati personali: copia e cancellazione")
SOTTOGRUPPO_OWNER = ("privacy", "Cancellazione dei dati")

CHIAVE_CANCELLA = "privacy_richiesta_ricevuta"  # «Richiesta ricevuta (numero {numero})...»


class PrivacyCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ------------------------------------------------------------ utente
    @comando_di_gruppo(
        "utility",
        nome="esporta",
        descrizione="Ricevi una copia dei dati che il bot conserva su di te.",
        sottogruppo=SOTTOGRUPPO_UTENTE,
    )
    @app_commands.checks.cooldown(1, 60.0, key=lambda i: i.user.id)
    async def privacy_esporta(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        dati = await servizio.esporta_utente(db.pool, interaction.user.id, lingua=await lingua_interazione(interaction))
        testo, accorciate = servizio.serializza_esportazione(dati)
        lingua = await lingua_interazione(interaction)
        messaggio = t("privacy_copia_pronta", lingua)
        if not dati["tabelle"]:
            messaggio = t("privacy_nessun_dato", lingua)
        if accorciate:
            messaggio += t("privacy_accorciate", lingua, tabelle=", ".join(accorciate))
        if dati.get("troncate"):
            messaggio += t("privacy_troncate", lingua, righe=servizio.RIGHE_MAX_PER_TABELLA, tabelle=", ".join(dati["troncate"]))
        await invia_file(
            interaction.followup.send,
            testo,
            f"iyokai-dati-{interaction.user.id}.json",
            contenuto=messaggio,
            ephemeral=True,
        )

    @comando_di_gruppo(
        "utility",
        nome="cancella",
        descrizione="Chiedi la cancellazione dei tuoi dati personali.",
        sottogruppo=SOTTOGRUPPO_UTENTE,
    )
    @app_commands.describe(motivo="Perché lo chiedi (facoltativo)")
    async def privacy_cancella(
        self,
        interaction: discord.Interaction,
        motivo: app_commands.Range[str, 1, MOTIVO_MAX] | None = None,
    ) -> None:
        await interaction.response.defer(ephemeral=True)
        numero, nuova = await data_deletion_request_repo.crea(interaction.user.id, motivo)
        if not nuova:
            await interaction.followup.send(
                await testo_per(interaction, "priv_gia_in_attesa", numero=numero),
                ephemeral=True,
            )
            return
        await interaction.followup.send(await testo_per(interaction, CHIAVE_CANCELLA, numero=numero), ephemeral=True)

    # ------------------------------------------------------------ proprietario
    @comando_di_gruppo(
        "owner",
        nome="richieste",
        descrizione="Richieste di cancellazione in attesa.",
        sottogruppo=SOTTOGRUPPO_OWNER,
    )
    async def privacy_richieste(self, interaction: discord.Interaction) -> None:
        richieste = await data_deletion_request_repo.in_attesa()
        if not richieste:
            await interaction.response.send_message(await testo_per(interaction, "privacy_nessuna_richiesta_in_attesa"), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)  # l'AI può metterci qualche secondo
        proposte = await proposte_per([r["motivo"] for r in richieste])
        righe = [
            f"**{r['id']}** · utente `{r['user_id']}` · {discord.utils.format_dt(r['richiesta_il'], 'R')}"
            + (f" · {r['motivo']}" if r["motivo"] else "") + f"\n{proposta.riga()}"
            for r, proposta in zip(richieste, proposte)
        ]
        await invia_a_pagine(interaction, "Richieste di cancellazione", righe, dopo_defer=True)

    @comando_di_gruppo(
        "owner",
        nome="approva",
        descrizione="Esegue una cancellazione e avvisa.",
        sottogruppo=SOTTOGRUPPO_OWNER,
    )
    @app_commands.describe(richiesta="Il numero della richiesta", codice="Codice TOTP")
    async def privacy_approva(
        self, interaction: discord.Interaction, richiesta: app_commands.Range[int, 1, 2**53 - 1], codice: CodiceTotp | None = None
    ) -> None:
        if not await owner_totp.richiedi(interaction, codice):
            return
        await interaction.response.defer(ephemeral=True)
        esito = await servizio.esegui_richiesta(db.pool, richiesta, interaction.user.id)
        if esito is None:
            await interaction.followup.send(
                await testo_per(interaction, "privacy_richiesta_non_trovata_gia_chiusa", richiesta=richiesta), ephemeral=True
            )
            return
        testo = servizio.testo_rapporto(esito["rapporto"])
        lingua_dm = await lingua_utente(esito["user_id"]) or "it"  # il DM va alla persona: la sua lingua, se l'ha scelta
        avvisato = await self._avvisa(esito["user_id"], t("privacy_dati_cancellati", lingua_dm) + "\n" + testo)
        chiusura = "" if avvisato else "\nL'utente ha i messaggi privati chiusi: non è stato avvisato."
        await interaction.followup.send(
            await testo_per(interaction, "privacy_richiesta_eseguita_per", richiesta=richiesta, v2=esito['user_id'], testo=testo, chiusura=chiusura), ephemeral=True
        )

    @comando_di_gruppo(
        "owner",
        nome="rifiuta",
        descrizione="Rifiuta una richiesta.",
        sottogruppo=SOTTOGRUPPO_OWNER,
    )
    @app_commands.describe(richiesta="Il numero della richiesta", motivo="Il motivo per l'utente", codice="Codice TOTP")
    async def privacy_rifiuta(
        self,
        interaction: discord.Interaction,
        richiesta: app_commands.Range[int, 1, 2**53 - 1],
        motivo: app_commands.Range[str, 1, MOTIVO_MAX], codice: CodiceTotp | None = None,
    ) -> None:
        if not await owner_totp.richiedi(interaction, codice):
            return
        await interaction.response.defer(ephemeral=True)
        riga = await data_deletion_request_repo.get(richiesta)
        chiusa = riga is not None and await data_deletion_request_repo.chiudi(
            richiesta, STATO_RIFIUTATA, interaction.user.id, {"motivo": motivo}
        )
        if not chiusa:
            await interaction.followup.send(
                await testo_per(interaction, "privacy_richiesta_non_trovata_gia_chiusa", richiesta=richiesta), ephemeral=True
            )
            return
        avvisato = await self._avvisa(
            riga["user_id"], t("privacy_richiesta_rifiutata_utente", await lingua_risposta(None, riga["user_id"]), motivo=motivo)
        )
        await interaction.followup.send(
            await testo_per(
                interaction, "privacy_richiesta_rifiutata", richiesta=richiesta,
                avviso="" if avvisato else await testo_per(interaction, "privacy_dm_chiusi_non_avvisato"),
            ),
            ephemeral=True,
        )

    async def _avvisa(self, user_id: int, testo: str) -> bool:
        """Messaggio privato all'utente. False se non si può (DM chiusi): mai un'eccezione."""
        try:
            utente = await self.bot.fetch_user(user_id)
            await utente.send(testo)
            return True
        except discord.HTTPException:
            logger.info("Utente %s non raggiungibile in privato.", user_id)
            return False


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(PrivacyCog(bot))
