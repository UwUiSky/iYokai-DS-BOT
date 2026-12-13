"""
cogs/ai/summaries.py
====================
`/ai riassumi` (ultimi messaggi di un canale), `/ai spiega`
(un messaggio dato con il suo link), `/ai stile` (un messaggio nuovo
scritto come scrivi tu, dai tuoi messaggi del canale, o come un'altra persona che l'ha permesso).
Funzioni coperte: SPEC §25.6, §25.36, §25.88 (AI-R-043, AI-R-038, AI-R-095; catalogo AI-024, AI-001)

Senza AI: riassumi mostra i numeri del canale (messaggi, persone, le più attive).
"Nello stile di un utente" (AI-024) usa i messaggi di chi lo chiede, o di un'altra persona solo se
l'ha permesso con `/ai preferenza stile:Sì` (privacy, D19).
"""

from __future__ import annotations

import re
from collections import Counter

import discord
from discord import app_commands
from discord.ext import commands

from cogs.ai._comune import (
    NESSUNA_MENZIONE, SOTTO_AI, chiedi, embed_risposta, registra_modulo_ai, richiede_ai, richiesta_da,
    testo_canale,
)
from core.ai_testi_logic import ISTRUZIONI, riconosci_lingua
from core.repositories.ai_repo import ai_repo
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.i18n import lingua_interazione, t, testo_per

_LINK = re.compile(r"discord(?:app)?\.com/channels/(\d+)/(\d+)/(\d+)")


def numeri_del_canale(autori: list[str], lingua: str = "it") -> str:
    """Il riepilogo senza AI: quanti messaggi, quante persone, le 5 più attive."""
    if not autori:
        return t("ai_summaries_nessun_messaggio_da_riassumere", lingua)
    conta = Counter(autori)
    piu = ", ".join(f"{nome} ({n})" for nome, n in conta.most_common(5))
    return t("ai_summaries_messaggi_da_persone_piu_attive", lingua, autori=len(autori), persone=len(conta), piu=piu)


async def _vede_thread_privato(canale, membro) -> bool:
    """
    I permessi di un thread vengono dal canale padre: per un thread privato servono
    l'iscrizione al thread o "Gestisci thread", altrimenti il link ne svelerebbe il testo.
    """
    if not isinstance(canale, discord.Thread) or not canale.is_private():
        return True
    if canale.permissions_for(membro).manage_threads:
        return True
    try:
        await canale.fetch_member(membro.id)
    except discord.HTTPException:
        return False
    return True


class AiRiassuntiCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @comando_di_gruppo("ai", nome="riassumi", descrizione="Riassunto degli ultimi messaggi di un canale.")
    @app_commands.describe(canale="Il canale (vuoto: questo)", messaggi="Quanti messaggi leggere")
    @richiede_ai()
    async def riassumi(
        self, interaction: discord.Interaction, canale: discord.TextChannel | None = None,
        messaggi: app_commands.Range[int, 10, 200] = 50,
    ) -> None:
        canale = canale or interaction.channel
        permessi = canale.permissions_for(interaction.user)
        if not (permessi.view_channel and permessi.read_message_history):
            await interaction.response.send_message(await testo_per(interaction, "ai_summaries_non_puoi_leggere_quel_canale"), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        try:
            testo = await testo_canale(canale, messaggi)
            autori = [m.author.display_name async for m in canale.history(limit=messaggi) if not m.author.bot]
        except discord.Forbidden:
            await interaction.followup.send(await testo_per(interaction, "ai_summaries_non_riesco_a_leggere_quel_canale"), ephemeral=True)
            return
        if not testo:
            await interaction.followup.send(numeri_del_canale(autori, await lingua_interazione(interaction)), ephemeral=True)
            return
        risposta, locale = await chiedi(richiesta_da(
            interaction, "riassumi", "testo", testo, fascia="media", istruzioni=ISTRUZIONI["riassumi"],
            messaggi_utenti=True, lingua=riconosci_lingua(testo),
        ))
        if risposta is None:
            await interaction.followup.send(f"{locale}\n\n{numeri_del_canale(autori, await lingua_interazione(interaction))}", ephemeral=True)
            return
        await interaction.followup.send(
            embed=embed_risposta(
                await testo_per(interaction, "ai_summaries_riassunto_di_canale", canale=canale.name),
                risposta.testo, da_cache=risposta.da_cache, lingua=await lingua_interazione(interaction),
            ),
            ephemeral=True,
        )

    @comando_di_gruppo("ai", nome="scrivi", descrizione="Scrive un testo che chiedi: una poesia, una spiegazione, una risposta.")
    @app_commands.describe(richiesta="Cosa vuoi che scriva", privato="Sì: solo tu vedi la risposta", a_voce="Sì: anche un vocale in privato")
    @richiede_ai()
    async def scrivi(
        self, interaction: discord.Interaction, richiesta: app_commands.Range[str, 3, 500], privato: bool = False, a_voce: bool = False
    ) -> None:
        """AI-001: testo a richiesta, dalla porta unica dell'AI (consenso, quote, filtri); mai menzioni vere."""
        await interaction.response.defer(ephemeral=privato)
        risposta, locale = await chiedi(richiesta_da(
            interaction, "scrivi", "testo", richiesta, istruzioni=ISTRUZIONI["scrivi"],
            messaggi_utenti=True, lingua=riconosci_lingua(richiesta),
        ))
        if risposta is None:
            await interaction.followup.send(locale, ephemeral=True)
            return
        await interaction.followup.send(
            embed=embed_risposta(
                richiesta[:100], risposta.testo, da_cache=risposta.da_cache,
                lingua=await lingua_interazione(interaction, pubblica=not privato),
            ),
            ephemeral=privato, allowed_mentions=NESSUNA_MENZIONE,
        )
        if a_voce:  # accessibilità: la risposta anche a voce, solo nei messaggi privati di chi l'ha chiesta
            from cogs.ai.voce import vocale_in_privato

            await interaction.followup.send(
                await vocale_in_privato(interaction.client, interaction.user, risposta.testo, guild_id=interaction.guild_id,
                                        lingua_ui=await lingua_interazione(interaction)),
                ephemeral=True, allowed_mentions=NESSUNA_MENZIONE,
            )

    @comando_di_gruppo("ai", nome="spiega", descrizione="Spiega in parole semplici un messaggio (dal suo link).")
    @app_commands.describe(link="Link del messaggio (tasto destro → Copia link)")
    @richiede_ai()
    async def spiega(self, interaction: discord.Interaction, link: app_commands.Range[str, 20, 200]) -> None:
        trovato = _LINK.search(link)
        if trovato is None or int(trovato.group(1)) != interaction.guild_id:
            await interaction.response.send_message(await testo_per(interaction, "ai_summaries_serve_il_link_di_un_messaggio_di"), ephemeral=True)
            return
        canale = interaction.guild.get_channel_or_thread(int(trovato.group(2)))
        if canale is None or not canale.permissions_for(interaction.user).read_message_history:
            await interaction.response.send_message(await testo_per(interaction, "ai_summaries_non_puoi_leggere_quel_messaggio"), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        if not await _vede_thread_privato(canale, interaction.user):
            await interaction.followup.send(await testo_per(interaction, "ai_summaries_non_puoi_leggere_quel_messaggio"), ephemeral=True)
            return
        try:
            messaggio = await canale.fetch_message(int(trovato.group(3)))
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "ai_summaries_messaggio_non_trovato"), ephemeral=True)
            return
        if not messaggio.content:
            await interaction.followup.send(await testo_per(interaction, "ai_summaries_il_messaggio_non_ha_testo_da"), ephemeral=True)
            return
        risposta, locale = await chiedi(richiesta_da(
            interaction, "spiega", "testo", messaggio.content[:3000], istruzioni=ISTRUZIONI["spiega"],
            messaggi_utenti=True, lingua=riconosci_lingua(messaggio.content),
        ))
        if risposta is None:
            await interaction.followup.send(locale, ephemeral=True)
            return
        await interaction.followup.send(embed=embed_risposta(
                await testo_per(interaction, "ai_summaries_spiegazione"), risposta.testo, da_cache=risposta.da_cache,
                lingua=await lingua_interazione(interaction),
            ),
            ephemeral=True,
        )

    @comando_di_gruppo("ai", nome="stile", descrizione="Un messaggio nuovo scritto come scrivi tu (o come chi lo permette).")
    @app_commands.describe(argomento="Di cosa deve parlare il messaggio", di="Un'altra persona che ha permesso il suo stile (vuoto: tu)")
    @richiede_ai()
    async def stile(
        self, interaction: discord.Interaction, argomento: app_commands.Range[str, 3, 200], di: discord.Member | None = None
    ) -> None:
        modello = di or interaction.user
        if di is not None and di.id != interaction.user.id:
            # Imitare un'altra persona solo se l'ha permesso lei (AI-R-038, D19).
            if di.bot or not await ai_repo.stile_consentito(di.id):
                await interaction.response.send_message(
                    await testo_per(interaction, "ai_summaries_questa_persona_non_ha_permesso_il"), ephemeral=True
                )
                return
        await interaction.response.defer(ephemeral=True)
        try:
            esempi = await testo_canale(interaction.channel, 200, autore_id=modello.id, max_caratteri=3000)
        except discord.Forbidden:
            esempi = ""
        if not esempi:
            await interaction.followup.send(await testo_per(interaction, "ai_summaries_non_trovo_messaggi_recenti_di"), ephemeral=True)
            return
        risposta, locale = await chiedi(richiesta_da(
            interaction, "stile", "testo", f"Topic: {argomento}\n\nExamples:\n{esempi}",
            istruzioni=ISTRUZIONI["stile"], messaggi_utenti=True, riusa=False, lingua=riconosci_lingua(esempi),
        ))
        testo = risposta.testo[:1900] if risposta else locale
        if risposta and modello.id != interaction.user.id:
            testo += await testo_per(interaction, "ai_summaries_scritto_dall_ai_nello_stile_di_non", display_name=modello.display_name)
        await interaction.followup.send(testo[:2000], ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

async def setup(bot: commands.Bot) -> None:
    registra_modulo_ai()
    await bot.add_cog(AiRiassuntiCog(bot))
