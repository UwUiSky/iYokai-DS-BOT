"""
cogs/leveling/_monete.py
========================
Saldo, ricompensa del giorno, lavoro, pagamenti, attese, cassa del server e monete date dallo staff.
Funzioni coperte: SPEC §15, §22.14
"""

from __future__ import annotations

from datetime import datetime, timezone

import discord
from discord import app_commands

from core.command_groups import comando_di_gruppo
from core.i18n import lingua_interazione, t, testo_guild, testo_per
from core.repositories.blacklist_repo import blacklist_repo
from core.repositories.leveling_repo import TettoSaldoRaggiunto, leveling_repo
from core.repositories.rischio_repo import rischio_repo
from core.repositories.potenziamenti_repo import potenziamenti_repo
from core.repositories.sociale_repo import BONUS_PRESTIGIO, sociale_repo
from core.anti_automazione import serve_controllo
from core.repositories.animali_repo import animali_repo
from core.repositories.mondo_repo import mondo_repo
from core import economia_autolavoro
from core.economia_autolavoro import paga_lavoro
from core.premium_pricing_logic import TIER_MONTHS_REQUIRED
from core.premium_purchase_service import PurchaseOutcome, purchase_premium_tier
from core.repositories.guild_chest_repo import (
    REASON_EVENT_LOBBY_PRIZE,
    REASON_EVENT_WINNER_PRIZE,
    guild_chest_repo,
)
from core.leveling_logic import (
    attesa_daily_secondi,
    attesa_work_secondi,
    bonus_serie,
    con_potenziamento,
    tassa_su_pagamento,
    seconds_until_next_claim,
)
from cogs.leveling._comune import _comando_rifiutato, _format_seconds, logger
_SCELTE_AZIONE_MONETE = [
    app_commands.Choice(name="Aggiungi coin", value="aggiungi"),
    app_commands.Choice(name="Togli coin", value="togli"),
    app_commands.Choice(name="Imposta il saldo", value="imposta"),
    app_commands.Choice(name="Azzera il saldo", value="azzera"),
]


class ComandiMonete:
    """Saldo, daily, work, pagamenti, cassa del server."""

    @comando_di_gruppo(
        "monete",
        nome="attese",
        descrizione="Quando potrai di nuovo usare daily e work.",
    )
    async def attese(self, interaction: discord.Interaction) -> None:
        """ECO-020: tutte le proprie pause attive in un colpo."""
        if await _comando_rifiutato(interaction):
            return
        totali = await leveling_repo.get_totals(interaction.guild.id, interaction.user.id)
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        adesso = datetime.now(timezone.utc)
        lingua = await lingua_interazione(interaction)
        righe = []
        for nome, ultima, pausa in (
            ("Daily", totali.last_daily_at, attesa_daily_secondi(impostazioni)),
            ("Work", totali.last_work_at, attesa_work_secondi(impostazioni)),
        ):
            attesa = seconds_until_next_claim(ultima, pausa, adesso)
            if attesa <= 0:
                righe.append(t("leveling_attese_disponibile", lingua, nome=nome))
            else:
                pronto = int(adesso.timestamp() + attesa)
                righe.append(t("leveling_attese_tra", lingua, nome=nome, tempo=_format_seconds(attesa), pronto=pronto))
        await interaction.response.send_message("\n".join(righe), ephemeral=True)

    @comando_di_gruppo(
        "monete",
        nome="balance",
        descrizione="Mostra i tuoi coin.",
    )
    @app_commands.describe(
        member="Il membro di cui vedere il saldo (facoltativo)",
        immagine="Sì: il saldo come immagine (il portafoglio)",
    )
    async def balance(
        self, interaction: discord.Interaction, member: discord.Member | None = None, immagine: bool = False
    ) -> None:
        if await _comando_rifiutato(interaction):
            return

        target = member or interaction.user
        if immagine:  # D137: era `/monete conto portafoglio`
            from cogs.leveling._portafoglio import invia_portafoglio

            await invia_portafoglio(interaction, target)
            return
        totali = await leveling_repo.get_totals(interaction.guild.id, target.id)
        posizione = await leveling_repo.get_coins_position(interaction.guild.id, target.id)
        lingua = await lingua_interazione(interaction, pubblica=True)
        in_classifica = t("leveling_saldo_in_classifica", lingua, posizione=posizione) if posizione else ""
        moneta = await self._moneta(interaction.guild.id)
        embed = discord.Embed(
            description=t("leveling_saldo_ha", lingua, mention=target.mention, saldo=totali.coins_total, moneta=moneta, in_classifica=in_classifica),
            color=discord.Color.gold(),
        )
        file = await self._con_moneta(embed, interaction.guild.id)
        await interaction.response.send_message(
            embed=embed, file=file, allowed_mentions=discord.AllowedMentions.none()
        )

    @comando_di_gruppo(
        "monete",
        nome="daily",
        descrizione="Riscuoti la ricompensa giornaliera.",
    )
    async def daily(self, interaction: discord.Interaction) -> None:
        if await _comando_rifiutato(interaction):
            return

        adesso = datetime.now(timezone.utc)
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        if await serve_controllo(interaction, impostazioni.controllo_per_mille):  # ECO-158
            return
        attesa_totale = attesa_daily_secondi(impostazioni)  # ECO-024
        extra = await self._bonus_serie_daily(interaction, impostazioni, adesso)  # ECO-025
        livelli_pot = await potenziamenti_repo.livelli(interaction.guild.id, interaction.user.id)  # ECO-081
        importo = con_potenziamento(impostazioni.daily_coins, livelli_pot["premio"]) + extra
        importo += importo * (await animali_repo.bonus(interaction.guild.id, interaction.user.id, "premio") + BONUS_PRESTIGIO * await sociale_repo.livello_prestigio(interaction.guild.id, interaction.user.id) + await mondo_repo.bonus_percento(interaction.guild.id, interaction.user.id)) // 100  # ECO-131, ECO-148, ECO-056/144
        riscosso = await leveling_repo.claim_daily(
            interaction.guild.id, interaction.user.id,
            importo, attesa_totale, adesso,
        )
        if not riscosso:
            totali = await leveling_repo.get_totals(interaction.guild.id, interaction.user.id)
            attesa = seconds_until_next_claim(totali.last_daily_at, attesa_totale)
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_hai_gia_riscosso_la_ricompensa", attesa=_format_seconds(attesa)),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            await testo_guild(
                interaction.guild, "leveling_daily_riscosso", importo=importo, moneta=await self._moneta(interaction.guild.id),
                extra=await testo_guild(interaction.guild, "leveling_daily_extra", extra=extra) if extra else "",
            )
        )

    async def _bonus_serie_daily(self, interaction, impostazioni, adesso: datetime) -> int:
        """ECO-025: monete in più per i giorni di fila, se il server le ha scelte e la serie è attiva."""
        if impostazioni.daily_bonus_serie <= 0:
            return 0
        from core import progressi_service
        from core.progressi_logic import aggiorna_serie

        try:
            if not await progressi_service.attivo(interaction.guild.id):
                return 0
            serie, record, ultima, scudi, _ = await progressi_service.progressi_repo.serie_di(
                interaction.guild.id, interaction.user.id
            )
            esito = aggiorna_serie(serie, record, ultima, scudi, adesso)
        except Exception:
            logger.warning("Bonus della serie non calcolato (server %s)", interaction.guild.id, exc_info=True)
            return 0
        if not esito.contata:
            return 0
        return bonus_serie(esito.serie, impostazioni.daily_bonus_serie, impostazioni.daily_serie_max)

    @comando_di_gruppo(
        "monete",
        nome="work",
        descrizione="Lavora per guadagnare qualche coin.",
    )
    @app_commands.describe(automatico="Premium: sì = lavori da solo ogni 4 ore, no = smetti (senza: lavori ora)")
    async def work(self, interaction: discord.Interaction, automatico: bool | None = None) -> None:
        if await _comando_rifiutato(interaction):
            return
        if automatico is not None:  # ECO-050
            if automatico:
                ok = await economia_autolavoro.accendi(interaction.guild.id, interaction.user.id, bot=self.bot)
                chiave = "autolavoro_acceso" if ok else "autolavoro_serve_premium"
            else:
                await economia_autolavoro.spegni(interaction.guild.id, interaction.user.id)
                chiave = "autolavoro_spento"
            await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
            return

        adesso = datetime.now(timezone.utc)
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        if await serve_controllo(interaction, impostazioni.controllo_per_mille):  # ECO-158
            return
        guadagno = await paga_lavoro(interaction.guild.id, interaction.user.id, impostazioni)  # ECO-029/081/131/148, punto unico (ECO-050)
        riscosso = await leveling_repo.claim_work(
            interaction.guild.id, interaction.user.id,
            guadagno, attesa_work_secondi(impostazioni), adesso,  # ECO-019, ECO-028
        )
        if not riscosso:
            totali = await leveling_repo.get_totals(interaction.guild.id, interaction.user.id)
            attesa = seconds_until_next_claim(totali.last_work_at, attesa_work_secondi(impostazioni))
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_sei_stanco_riposati_un_po", attesa=_format_seconds(attesa)),
                ephemeral=True,
            )
            return

        await rischio_repo.segna_turno(interaction.guild.id, interaction.user.id)
        moneta = await self._moneta(interaction.guild.id)
        await interaction.response.send_message(await testo_per(interaction, "leveling_hai_lavorato_guadagnato", pubblica=True, guadagno=guadagno, moneta=moneta))

    @comando_di_gruppo(
        "monete",
        nome="pay",
        descrizione="Trasferisci coin a un altro utente.",
    )
    @app_commands.describe(member="Chi riceve i coin", amount="Quanti coin trasferire")
    async def pay(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        amount: app_commands.Range[int, 1, None],
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if member.id == interaction.user.id:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_puoi_pagare_te_stesso"), ephemeral=True
            )
            return
        if member.bot:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_puoi_pagare_un_bot"), ephemeral=True
            )
            return

        if await sociale_repo.ha_bloccato(member.id, interaction.user.id):  # ECO-155: chi ha bloccato non riceve
            await interaction.response.send_message(await testo_per(interaction, "soc_bloccato"), ephemeral=True)
            return
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        moneta = impostazioni.currency_name
        if impostazioni.pay_max and amount > impostazioni.pay_max:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_in_questo_server_si_possono", pay_max=impostazioni.pay_max, moneta=moneta),
                ephemeral=True,
            )
            return
        # ECO-154: tra amici nessuna tassa
        amici = await sociale_repo.sono_amici(interaction.guild.id, interaction.user.id, member.id)
        tassa = 0 if amici else tassa_su_pagamento(amount, impostazioni.pay_tax_pct)
        # Con la tassa per eccesso, 1 finirebbe tutto in cassa: il minimo diventa 2.
        minimo = max(impostazioni.pay_min, 2 if tassa else 0)
        if amount < minimo:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_in_questo_server_si_trasferiscono", minimo=minimo, moneta=moneta),
                ephemeral=True,
            )
            return
        try:
            riuscito = await leveling_repo.transfer_coins(
                interaction.guild.id, interaction.user.id, member.id, amount, tassa=tassa
            )
        except TettoSaldoRaggiunto:  # ECO-003
            await interaction.response.send_message(
                await testo_per(interaction, "eco_tetto_destinatario", moneta=moneta), ephemeral=True
            )
            return
        if not riuscito:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_hai_abbastanza_per_questo", moneta=moneta), ephemeral=True
            )
            return

        lingua = await lingua_interazione(interaction, pubblica=True)
        testo = t("leveling_pay_trasferito", lingua, mention=interaction.user.mention, amount=amount, moneta=moneta, mention2=member.mention)
        if tassa:
            testo += t("leveling_pay_tassa", lingua, tassa=tassa, arrivano=amount - tassa)
        await interaction.response.send_message(testo)

    # ================================================================
    # Cassa di server (SPEC.md §15.15) — alimentata dal decadimento
    # settimanale sui coin personali e da quello mensile della
    # tesoreria di clan, usabile per premi evento e per lo sblocco
    # del bot premium (doppio cancello: tempo dal join del bot +
    # costo in coin, variabile per fascia membri).
    # ================================================================


    @comando_di_gruppo(
        "monete",
        nome="cassa",
        descrizione="Mostra il saldo della cassa del server.",
    )
    async def chest_saldo(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        saldo = await guild_chest_repo.get_balance(guild.id)
        movimenti = await guild_chest_repo.list_ledger(guild.id, limit=5)

        embed = discord.Embed(
            title=await testo_per(interaction, "leveling_cassa_del_server", pubblica=True),
            description=await testo_per(interaction, "leveling_saldo_attuale", pubblica=True, saldo=saldo, v2=await self._moneta(guild.id)),
            color=discord.Color.gold(),
        )
        file = await self._con_moneta(embed, guild.id)
        if movimenti:
            righe = []
            for m in movimenti:
                segno = "+" if m.amount > 0 else ""
                righe.append(f"`{m.created_at:%Y-%m-%d}` {segno}{m.amount} — {m.reason}")
            embed.add_field(name=await testo_per(interaction, "leveling_ultimi_movimenti", pubblica=True), value="\n".join(righe), inline=False)
        await interaction.response.send_message(embed=embed, file=file)

    @comando_di_gruppo(
        "admin-economia",
        nome="cassa-premium",
        descrizione="Sblocca un mese di bot premium spendendo dalla cassa.",
    )
    @app_commands.describe(
        tier="Quale mese sbloccare: 1° (dopo 6 mesi), 2° (dopo 1 anno) o 3° (dopo 2 anni)"
    )
    async def chest_sblocca_premium(
        self, interaction: discord.Interaction, tier: app_commands.Range[int, 1, 3]
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        risultato = await purchase_premium_tier(
            guild.id, tier=tier, member_count=guild.member_count or 0
        )

        if risultato.outcome == PurchaseOutcome.GUILD_NOT_CONFIGURED:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_configurazione_del_server_non_trovata"), ephemeral=True
            )
        elif risultato.outcome == PurchaseOutcome.ALREADY_PURCHASED:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_mese_di_premium_gia", tier=tier),
                ephemeral=True,
            )
        elif risultato.outcome == PurchaseOutcome.TIME_NOT_UNLOCKED:
            mesi_richiesti = TIER_MONTHS_REQUIRED[tier]
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_mese_di_premium_si", tier=tier, mesi_richiesti=mesi_richiesti),
                ephemeral=True,
            )
        elif risultato.outcome == PurchaseOutcome.INSUFFICIENT_FUNDS:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_cassa_non_basta_servono", cost=risultato.cost, tier=tier),
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_mese_di_premium_sbloccato_per", pubblica=True, tier=tier, cost=risultato.cost, new_premium_until=risultato.new_premium_until)
            )

    @comando_di_gruppo(
        "admin-economia",
        nome="assegna-lobby",
        descrizione="Premio partecipazione: assegna coin a chi è in vocale ORA, dalla cassa del server.",
    )
    @app_commands.describe(importo="Quante coin assegnare a CIASCUNO dei presenti in vocale")
    async def assegna_lobby(
        self, interaction: discord.Interaction, importo: app_commands.Range[int, 1, 1_000_000]
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: con molte persone il lavoro supera i 3 secondi.
        await interaction.response.defer()

        # I presenti si leggono una volta sola, tutti insieme. SEC-21:
        # chi è in blacklist non riceve il premio e non viene contato
        # nel costo per la cassa.
        in_vocale = {
            membro.id
            for canale in guild.voice_channels
            for membro in canale.members
            if not membro.bot
        }
        presenti = [
            membro_id
            for membro_id in sorted(in_vocale)
            if not await blacklist_repo.is_user_blacklisted(membro_id)
        ]
        if not presenti:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_nessuno_in_vocale_in_questo"), ephemeral=True
            )
            return

        # LC-1: addebito e accrediti in una sola transazione.
        costo_totale = importo * len(presenti)
        riuscito = await guild_chest_repo.pay_members(
            guild.id, presenti, importo, reason=REASON_EVENT_LOBBY_PRIZE
        )
        if not riuscito:
            saldo = await guild_chest_repo.get_balance(guild.id)
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_cassa_non_basta_servono_2", costo_totale=costo_totale, v2=len(presenti), saldo=saldo),
                ephemeral=True,
            )
            return

        await interaction.followup.send(
            await testo_per(interaction, "leveling_assegnate_coin_persone_in_vocale", pubblica=True, importo=importo, v2=len(presenti), costo_totale=costo_totale)
        )

    @comando_di_gruppo(
        "admin-economia",
        nome="assegna-winner",
        descrizione="Premio vincitore: assegna coin a un membro, dalla cassa del server.",
    )
    @app_commands.describe(membro="Il membro da premiare", importo="Quante coin assegnare")
    async def assegna_winner(
        self,
        interaction: discord.Interaction,
        membro: discord.Member,
        importo: app_commands.Range[int, 1, 1_000_000],
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # SEC-21: nessun premio a chi è in blacklist.
        if await blacklist_repo.is_user_blacklisted(membro.id):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_questo_utente_non_puo_ricevere"), ephemeral=True
            )
            return

        # Addebito e accredito nella stessa transazione, come /admin-economia assegna-lobby.
        riuscito = await guild_chest_repo.pay_members(
            guild.id, [membro.id], importo, reason=REASON_EVENT_WINNER_PRIZE
        )
        if not riuscito:
            saldo = await guild_chest_repo.get_balance(guild.id)
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_cassa_non_basta_servono_3", importo=importo, saldo=saldo),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            await testo_per(interaction, "leveling_ha_vinto_coin_dalla_cassa", pubblica=True, mention=membro.mention, importo=importo)
        )

    @comando_di_gruppo(
        "admin-economia",
        nome="monete",
        descrizione="Modifica il saldo di un membro.",
    )
    @app_commands.describe(
        azione="Cosa fare", membro="Il membro", importo="Quante coin (non serve per azzerare)"
    )
    @app_commands.choices(azione=_SCELTE_AZIONE_MONETE)
    async def gestione_monete(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str],
        membro: discord.Member,
        importo: app_commands.Range[int, 0, 1_000_000_000] | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if membro.bot:
            await interaction.response.send_message(await testo_per(interaction, "leveling_bot_non_hanno_coin"), ephemeral=True)
            return
        if azione.value != "azzera" and not importo and not (azione.value == "imposta" and importo == 0):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_indica_importo"), ephemeral=True
            )
            return
        guild = interaction.guild
        esito = await leveling_repo.modifica_monete(
            guild.id, membro.id, azione.value, importo or 0
        )
        logger.info(
            "Coin modificate dallo staff: server %s, staff %s, membro %s, %s %s (%s -> %s).",
            guild.id, interaction.user.id, membro.id, azione.value, importo,
            esito.prima, esito.dopo,
        )
        await interaction.response.send_message(
            await testo_per(interaction, "leveling_saldo", mention=membro.mention, prima=esito.prima, dopo=esito.dopo, v4=await self._moneta(guild.id)),
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )
