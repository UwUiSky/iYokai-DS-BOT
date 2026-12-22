"""
cogs/leveling/_impostazioni.py
==============================
Impostazioni dei livelli: annunci, premi, XP, moneta, negozio, card, esclusioni, moltiplicatori.
Funzioni coperte: SPEC §15; LIV-038, LIV-053
"""

from __future__ import annotations

import time

import discord
from discord import app_commands

from core.allegati_cancello import leggi_allegato
from core.command_groups import SOTTOGRUPPI, comando_di_gruppo
from core.bounded_cache import BoundedCache
from core.i18n import lingua_interazione, t, testo_errore, testo_guild, testo_per
from core.repositories.leveling_repo import leveling_repo
from core.repositories.level_reward_repo import level_reward_repo
from core.repositories.leveling_settings_repo import (
    RegolaPiena,
    leveling_settings_repo,
)
from core.moneta_server import MonetaNonValida, aggiungi_moneta, prepara_moneta
from core.safe_image import MAX_IMAGE_BYTES, run_image_task
from core.repositories.saved_embed_repo import saved_embed_repo
from core.leveling_logic import (
    ConfigLivelli,
    FATTORE_MASSIMO,
    FATTORE_MINIMO,
    MAX_NOME_MONETA,
    MAX_REGOLE_PER_TIPO,
    MAX_TESTO_ANNUNCIO,
    rendi_annuncio,
    colore_valido,
)
from cogs.leveling._comune import _comando_rifiutato, _completa_sfondo_pronto, _sfondo_dal_catalogo, _sfondo_pronto
# LIV-038: una prova dell'annuncio ogni 5 minuti per server.
SECONDI_PAUSA_PROVA = 300
_SG_IMPOSTAZIONI = ("impostazioni", "Impostazioni dei livelli: XP, annunci, ruoli-premio, esclusioni.")

_SCELTE_ANNUNCIO = [
    app_commands.Choice(name="Spento", value="spento"),
    app_commands.Choice(name="Nel canale in cui scrive", value="canale_corrente"),
    app_commands.Choice(name="Messaggio privato", value="dm"),
    app_commands.Choice(name="In un canale scelto", value="canale_scelto"),
]
_SCELTE_PREMI = [
    app_commands.Choice(name="Accumula (tieni tutti i ruoli)", value="accumula"),
    app_commands.Choice(name="Sostituisci (togli i precedenti)", value="sostituisci"),
]
_SCELTE_MOLTIPLICATORI = [
    app_commands.Choice(name="Si sommano", value="somma"),
    app_commands.Choice(name="Vale solo il più alto", value="massimo"),
]
_SCELTE_TEMA = [
    app_commands.Choice(name="Scuro", value="scuro"),
    app_commands.Choice(name="Chiaro", value="chiaro"),
    app_commands.Choice(name="Notte", value="notte"),
]


# Le parole dei riepiloghi stanno in locales/<lingua>/testi.json: qui solo la chiave di ogni valore.
_CHIAVI_AZZERA_SU = {
    "nessuno": "lvl_imp_azzera_nessuno", "uscita": "lvl_imp_azzera_uscita", "ban": "lvl_imp_azzera_ban",
    "entrambi": "lvl_imp_azzera_entrambi",
}
_CHIAVI_ANNUNCIO = {
    "spento": "lvl_imp_annuncio_spento", "canale_corrente": "lvl_imp_annuncio_canale_corrente",
    "dm": "lvl_imp_annuncio_dm", "canale_scelto": "lvl_imp_annuncio_canale_scelto",
}
_CHIAVI_PREMI = {"accumula": "lvl_imp_premi_accumula", "sostituisci": "lvl_imp_premi_sostituisci"}
_CHIAVI_MOLTIPLICATORI = {"somma": "lvl_imp_molt_somma", "massimo": "lvl_imp_molt_massimo"}


def _embed_impostazioni(config: ConfigLivelli, lingua: str = "it") -> discord.Embed:
    """Il riepilogo delle impostazioni dei livelli, nella lingua di chi legge."""
    i = config.impostazioni

    def sn(v) -> str:
        return t("lvl_imp_si" if v else "lvl_imp_no", lingua)

    def tetto(v, chiave: str) -> str:
        return str(v) if v else t(chiave, lingua)

    annuncio = t(_CHIAVI_ANNUNCIO[i.levelup_mode], lingua)
    if i.levelup_mode == "canale_scelto" and i.levelup_channel_id:
        annuncio += f" (<#{i.levelup_channel_id}>)"
    filtri = []
    if i.levelup_min_level:
        filtri.append(t("lvl_imp_dal_livello", lingua, livello=i.levelup_min_level))
    if i.levelup_every > 1:
        filtri.append(t("lvl_imp_ogni_livelli", lingua, quanti=i.levelup_every))
    if i.levelup_only_rewards:
        filtri.append(t("lvl_imp_solo_ruolo_premio", lingua))
    embed = discord.Embed(title=t("lvl_imp_titolo", lingua), color=discord.Color.blurple())
    embed.add_field(
        name=t("lvl_imp_xp_coin", lingua),
        value=t(
            "lvl_imp_xp_coin_testo", lingua,
            xp=f"{i.text_xp}{'-' + str(i.text_xp_max) if i.text_xp_max > i.text_xp else ''}",
            cooldown=i.text_cooldown_seconds, velocita=i.xp_percentuale,
            voce_xp=i.voice_xp_per_minute, voce_coin=i.voice_coins_per_minute,
            daily=i.daily_coins, work_min=i.work_min, work_max=i.work_max, moneta=i.currency_name,
            tassa=i.pay_tax_pct, minimo=tetto(i.pay_min, "lvl_imp_nessuno_m"),
            massimo=tetto(i.pay_max, "lvl_imp_nessun_tetto"), livello_max=tetto(i.max_level, "lvl_imp_nessun_tetto"),
            conferma=sn(i.shop_confirm), sfondi=sn(i.card_images),
            azzera=t(_CHIAVI_AZZERA_SU[i.azzera_su], lingua),
            copia=t("lvl_imp_con_copia", lingua) if i.copia_su_uscita else "",
            blocca_xp=sn(i.blocca_xp), blocca_azzera=sn(i.blocca_azzeramento),
        ),
        inline=False,
    )
    # LIV-073: il riepilogo comprende anche come si guadagna XP (/admin-livelli-guadagno).
    canali_modo = t("lvl_imp_canali_elenco" if i.canali_modo == "solo_questi" else "lvl_imp_canali_tutti", lingua)
    prefissi = " ".join("`" + p.replace("`", "") + "`" for p in i.prefissi_ignorati)
    messaggi = (
        t("lvl_imp_messaggi_parola", lingua, xp=i.xp_per_parola, massimo=i.parole_max)
        if i.xp_modo == "parola" else t("lvl_imp_messaggi_fisso", lingua)
    )
    impegno = (
        t("lvl_imp_impegno_si", lingua, xp=i.bonus_impegno, caratteri=i.impegno_caratteri)
        if i.bonus_impegno else t("lvl_imp_impegno_no", lingua)
    )
    embed.add_field(
        name=t("lvl_imp_guadagno_titolo", lingua),
        value=t(
            "lvl_imp_guadagno_testo", lingua,
            formula=i.formula, messaggi=messaggi, impegno=impegno,
            comandi=sn(i.xp_comandi), thread=sn(i.xp_thread), forum=sn(i.xp_forum), vocale_chat=sn(i.xp_chat_vocale),
            persone=i.voce_min_persone, antifarm=sn(i.anti_farm), canali=canali_modo,
            prefissi=t("lvl_imp_prefissi", lingua, prefissi=prefissi) if prefissi else "",
        ),
        inline=False,
    )
    embed.add_field(
        name=t("lvl_imp_annuncio_titolo", lingua),
        value=annuncio + (f" — {', '.join(filtri)}" if filtri else ""),
        inline=False,
    )
    embed.add_field(name=t("lvl_imp_ruoli_premio", lingua), value=t(_CHIAVI_PREMI[i.reward_mode], lingua), inline=True)
    embed.add_field(
        name=t("lvl_imp_moltiplicatori", lingua), value=t(_CHIAVI_MOLTIPLICATORI[i.multiplier_mode], lingua), inline=True
    )

    def elenco(righe: list[str]) -> str:
        if not righe:
            return t("lvl_imp_nessuno", lingua)
        testo = ", ".join(righe[:15])
        return testo + (t("lvl_imp_e_altri", lingua, quanti=len(righe) - 15) if len(righe) > 15 else "")

    embed.add_field(
        name=t("lvl_imp_senza_xp", lingua),
        value=elenco([f"<#{c}>" for c in sorted(config.canali_esclusi)]
                     + [f"<@&{r}>" for r in sorted(config.ruoli_esclusi)]),
        inline=False,
    )
    embed.add_field(
        name=t("lvl_imp_moltiplicatori_attivi", lingua),
        value=elenco([f"<#{c}> ×{f:g}" for c, f in sorted(config.mult_canali.items())]
                     + [f"<@&{r}> ×{f:g}" for r, f in sorted(config.mult_ruoli.items())]),
        inline=False,
    )
    return embed


class ComandiImpostazioni:
    """Le impostazioni dei livelli (`/admin-livelli`)."""

    # ================================================================
    # Impostazioni dei livelli (NF-15, #86) — /admin-livelli
    # ================================================================
    @comando_di_gruppo(
        "admin-livelli",
        nome="mostra",
        descrizione="Mostra le impostazioni dei livelli di questo server.",
    )
    async def impostazioni_mostra(self, interaction: discord.Interaction) -> None:
        if await _comando_rifiutato(interaction):
            return
        config = await leveling_settings_repo.get_config(interaction.guild.id)
        await interaction.response.send_message(
            embed=_embed_impostazioni(config, await lingua_interazione(interaction)), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-livelli",
        nome="annuncio",
        descrizione="Dove e quando annunciare i level-up.",
    )
    @app_commands.describe(
        modo="Dove annunciare: spento, canale in cui scrive, messaggio privato o canale scelto",
        canale="Il canale (solo con 'canale scelto')",
        livello_minimo="Non annunciare sotto questo livello",
        ogni="Annuncia solo ogni N livelli (5 = ai livelli 5, 10, 15...)",
        solo_premi="Annuncia solo i livelli che danno un ruolo-premio",
        testo="Il tuo testo: {utente} {livello} {xp} {server} {ruolo_premio} {premio:testo se c'è un ruolo}",
        testo_base="Sì = torna al testo di iYokai",
        embed="Nome di un embed salvato per l'annuncio (con gli stessi segnaposto); «-» lo toglie",
        immagine="Sì = allega una piccola card con avatar e livello",
        prova="Sì = manda subito un annuncio di prova (una prova ogni 5 minuti)",
    )
    @app_commands.choices(modo=_SCELTE_ANNUNCIO)
    async def impostazioni_annuncio(
        self,
        interaction: discord.Interaction,
        modo: app_commands.Choice[str] | None = None,
        canale: discord.TextChannel | None = None,
        livello_minimo: app_commands.Range[int, 0, 1000] | None = None,
        ogni: app_commands.Range[int, 1, 100] | None = None,
        solo_premi: bool | None = None,
        testo: app_commands.Range[str, 1, MAX_TESTO_ANNUNCIO] | None = None,
        testo_base: bool | None = None,
        embed: app_commands.Range[str, 1, 32] | None = None,
        immagine: bool | None = None,
        prova: bool | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        campi = {}
        if embed is not None:  # LIV-032
            if embed.strip() == "-":
                campi["levelup_embed"] = ""
            elif await saved_embed_repo.get(interaction.guild.id, embed.strip()) is None:
                await interaction.response.send_message(await testo_per(interaction, "levelup_embed_non_trovato"), ephemeral=True)
                return
            else:
                campi["levelup_embed"] = embed.strip()
        if immagine is not None:  # LIV-033
            campi["levelup_immagine"] = immagine
        if testo is not None:
            campi["levelup_testo"] = testo
        elif testo_base:
            campi["levelup_testo"] = ""
        if modo is not None:
            campi["levelup_mode"] = modo.value
        if canale is not None:
            campi["levelup_channel_id"] = canale.id
        if livello_minimo is not None:
            campi["levelup_min_level"] = livello_minimo
        if ogni is not None:
            campi["levelup_every"] = ogni
        if solo_premi is not None:
            campi["levelup_only_rewards"] = solo_premi
        if prova:
            await self._prova_annuncio(interaction, campi)
            return
        await self._salva_impostazioni(interaction, campi)

    async def _prova_annuncio(self, interaction: discord.Interaction, campi: dict) -> None:
        """LIV-038: salva le novità (se ci sono) e manda un annuncio finto dove andrebbe quello vero."""
        guild = interaction.guild
        prove = self.__dict__.setdefault("_prove", BoundedCache(max_size=5_000))
        ultima = prove.get(guild.id)
        if ultima is not None and time.monotonic() - ultima < SECONDI_PAUSA_PROVA:
            resto = int(SECONDI_PAUSA_PROVA - (time.monotonic() - ultima))
            await interaction.response.send_message(
                await testo_per(interaction, "annuncio_prova_pausa", secondi=resto), ephemeral=True
            )
            return
        if campi:
            try:
                await leveling_settings_repo.set_options(guild.id, **campi)
            except ValueError as errore:
                await interaction.response.send_message(f"❌ {testo_errore(errore, await lingua_interazione(interaction))}", ephemeral=True)
                return
        i = (await leveling_settings_repo.get_config(guild.id, fresco=True)).impostazioni
        if i.levelup_mode == "spento":
            await interaction.response.send_message(await testo_per(interaction, "annuncio_prova_spento"), ephemeral=True)
            return
        if i.levelup_mode == "dm":
            destinazione = interaction.user
        elif i.levelup_mode == "canale_scelto":
            destinazione = guild.get_channel(i.levelup_channel_id or 0)
        else:
            destinazione = interaction.channel
        if destinazione is None:
            await interaction.response.send_message(await testo_per(interaction, "annuncio_prova_spento"), ephemeral=True)
            return
        if not isinstance(destinazione, (discord.User, discord.Member)):
            permessi = destinazione.permissions_for(guild.me)
            if not (permessi.view_channel and permessi.send_messages):
                await interaction.response.send_message(
                    await testo_per(interaction, "annuncio_prova_permessi", canale=destinazione.mention), ephemeral=True
                )
                return
        prove.set(guild.id, time.monotonic())
        livello = max(1, i.levelup_min_level)
        premi = [p for p in await level_reward_repo.list_rewards(guild.id) if p.level_threshold <= livello]
        ruoli = [f"<@&{premi[0].role_id}>"] if premi else [await testo_per(interaction, "leveling_annuncio_ruolo_esempio", pubblica=True)]
        if i.levelup_testo:
            corpo = rendi_annuncio(
                i.levelup_testo, utente=interaction.user.mention, livello=livello,
                server=guild.name, ruoli_premio=ruoli,
            )
        else:
            corpo = await testo_per(interaction, "leveling_levelup_annuncio", mention=interaction.user.mention, livello=livello, pubblica=True)
        prefisso = await testo_guild(guild, "annuncio_prova_prefisso")
        extra: dict = {}
        embed = await self._embed_annuncio(guild, interaction.user, i, corpo, livello, [r for r in ruoli])
        file = await self._immagine_annuncio(interaction.user, i, livello)
        if file is not None:
            extra["file"] = file
            if embed is not None:
                embed.set_image(url=f"attachment://{file.filename}")
        if embed is not None:
            extra["embed"] = embed
        try:
            await destinazione.send(
                (prefisso + corpo)[:2000],
                allowed_mentions=discord.AllowedMentions(users=[interaction.user], roles=False, everyone=False), **extra,
            )
        except discord.HTTPException:
            await interaction.response.send_message(
                await testo_per(interaction, "annuncio_prova_permessi", canale=getattr(destinazione, "mention", "DM")),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "annuncio_prova_inviata", dove=getattr(destinazione, "mention", "DM")),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-livelli",
        nome="modo",
        descrizione="Ruoli-premio: tienili tutti o tieni solo quello più alto.", sottogruppo=SOTTOGRUPPI["admin-livelli premi"],
    )
    @app_commands.describe(modo="'accumula' li tiene tutti, 'sostituisci' toglie i precedenti")
    @app_commands.choices(modo=_SCELTE_PREMI)
    async def impostazioni_premi(
        self, interaction: discord.Interaction, modo: app_commands.Choice[str]
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        await self._salva_impostazioni(interaction, {"reward_mode": modo.value})

    @comando_di_gruppo(
        "admin-livelli",
        nome="xp",
        descrizione="Quanti XP e coin si guadagnano, e come si sommano i moltiplicatori.",
    )
    @app_commands.describe(
        testo="XP per ogni messaggio che conta (1-100); è il minimo se c'è anche un massimo",
        attesa="Secondi tra due messaggi che danno XP (10-3600)",
        testo_max="XP massimo per messaggio: l'XP è a sorte tra testo e questo (0 = fisso)",
        velocita="Velocità dei livelli in % su ogni guadagno (25-500; 100 = normale)",
        voce_xp="XP per ogni minuto in vocale (0-50; 0 = niente XP in vocale)",  # LIV-010
        voce_coin="Coin per ogni minuto in vocale (0-50)",
        moltiplicatori="Più moltiplicatori insieme: si sommano oppure vale solo il più alto",
        daily="Coin di /monete daily (0-10000)",
        lavoro_min="Coin minimi di /monete work (0-10000)",
        lavoro_max="Coin massimi di /monete work (0-10000)",
        livello_massimo="Livello massimo raggiungibile (0 = nessun tetto)",
        nome_moneta="Come chiamate la moneta nei messaggi (di base «coin»)",
        tassa_pay="Percentuale di /monete pay che va alla cassa del server (0-50)",
        massimo_pay="Massimo per ogni /monete pay (0 = nessun tetto)",
        minimo_pay="Minimo per ogni /monete pay (0 = nessuno)",
        immagine_moneta="Immagine della moneta, mostrata accanto al saldo (di base: la moneta di iYokai)",
        senza_immagine="Sì = togli l'immagine e torna alla moneta di iYokai",
    )
    @app_commands.choices(moltiplicatori=_SCELTE_MOLTIPLICATORI)
    async def impostazioni_xp(
        self,
        interaction: discord.Interaction,
        testo: app_commands.Range[int, 1, 100] | None = None,
        attesa: app_commands.Range[int, 10, 3600] | None = None,
        voce_xp: app_commands.Range[int, 0, 50] | None = None,
        voce_coin: app_commands.Range[int, 0, 50] | None = None,
        moltiplicatori: app_commands.Choice[str] | None = None,
        daily: app_commands.Range[int, 0, 10000] | None = None,
        lavoro_min: app_commands.Range[int, 0, 10000] | None = None,
        lavoro_max: app_commands.Range[int, 0, 10000] | None = None,
        livello_massimo: app_commands.Range[int, 0, 1000] | None = None,
        nome_moneta: app_commands.Range[str, 1, MAX_NOME_MONETA] | None = None,
        tassa_pay: app_commands.Range[int, 0, 50] | None = None,
        massimo_pay: app_commands.Range[int, 0, 1_000_000] | None = None,
        minimo_pay: app_commands.Range[int, 0, 1_000_000] | None = None,
        immagine_moneta: discord.Attachment | None = None,
        senza_immagine: bool | None = None,
        testo_max: app_commands.Range[int, 0, 100] | None = None,
        velocita: app_commands.Range[int, 25, 500] | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        campi = {}
        if testo_max is not None:  # LIV-001
            campi["text_xp_max"] = testo_max
        if velocita is not None:  # LIV-003
            campi["xp_percentuale"] = velocita
        if nome_moneta is not None:
            campi["currency_name"] = nome_moneta
        if tassa_pay is not None:
            campi["pay_tax_pct"] = tassa_pay
        if massimo_pay is not None:
            campi["pay_max"] = massimo_pay
        if minimo_pay is not None:
            campi["pay_min"] = minimo_pay
        if testo is not None:
            campi["text_xp"] = testo
        if attesa is not None:
            campi["text_cooldown_seconds"] = attesa
        if voce_xp is not None:
            campi["voice_xp_per_minute"] = voce_xp
        if voce_coin is not None:
            campi["voice_coins_per_minute"] = voce_coin
        if moltiplicatori is not None:
            campi["multiplier_mode"] = moltiplicatori.value
        for nome, valore in (
            ("daily_coins", daily), ("work_min", lavoro_min),  # ECO-024, ECO-028
            ("work_max", lavoro_max), ("max_level", livello_massimo),
        ):
            if valore is not None:
                campi[nome] = valore
        await self._salva_impostazioni_moneta(
            interaction, campi, immagine_moneta, bool(senza_immagine), nome_moneta is not None
        )

    async def _salva_impostazioni_moneta(
        self,
        interaction: discord.Interaction,
        campi: dict,
        allegato: discord.Attachment | None,
        togli: bool,
        nome_cambiato: bool,
    ) -> None:
        """D38: come _salva_impostazioni, con in più l'immagine della moneta."""
        guild_id = interaction.guild.id
        if allegato is not None and togli:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_carichi_un_immagine_la"), ephemeral=True
            )
            return
        immagine = None
        differita = False
        if allegato is not None:
            if allegato.size > MAX_IMAGE_BYTES:
                await interaction.response.send_message(
                    await testo_per(interaction, "asp_immagine_grande"), ephemeral=True
                )
                return
            if not (allegato.content_type or "").startswith("image/"):
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_la_moneta_deve_essere_un"), ephemeral=True
                )
                return
            await interaction.response.defer(ephemeral=True)
            differita = True
            try:
                immagine = await run_image_task(prepara_moneta, await leggi_allegato(allegato))
            except MonetaNonValida:
                await interaction.followup.send(
                    await testo_per(interaction, "leveling_non_riesco_ad_aprire_questa"),
                    ephemeral=True,
                )
                return
            except discord.HTTPException:
                await interaction.followup.send(
                    await testo_per(interaction, "leveling_non_sono_riuscito_scaricare_immagine"), ephemeral=True
                )
                return
        if not campi and immagine is None and not togli:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_almeno_un_valore_da"), ephemeral=True
            )
            return
        try:
            if campi:
                await leveling_settings_repo.set_options(guild_id, **campi)
        except ValueError as errore:
            testo = f"❌ {testo_errore(errore, await lingua_interazione(interaction))}"
            if differita:
                await interaction.followup.send(testo, ephemeral=True)
            else:
                await interaction.response.send_message(testo, ephemeral=True)
            return
        if immagine is not None or togli:
            await leveling_settings_repo.set_immagine_moneta(guild_id, immagine)
        config = await leveling_settings_repo.get_config(guild_id)
        nota = await testo_per(interaction, "leveling_impostazioni_salvate")
        if nome_cambiato and immagine is None and not togli:
            if await leveling_settings_repo.get_immagine_moneta(guild_id) is None:
                nota += await testo_per(interaction, "leveling_moneta_chiedi_immagine")
        embed = _embed_impostazioni(config, await lingua_interazione(interaction))
        file = aggiungi_moneta(embed, await leveling_settings_repo.get_immagine_moneta(guild_id))
        if differita:
            await interaction.followup.send(nota, embed=embed, file=file, ephemeral=True)
        else:
            await interaction.response.send_message(nota, embed=embed, file=file, ephemeral=True)

    @comando_di_gruppo(
        "admin-livelli",
        nome="negozio",
        descrizione="Chiedi conferma prima di ogni acquisto nel negozio (si può spegnere).",
    )
    @app_commands.describe(conferma="Sì = chiede «Confermi?» prima di comprare; No = compra subito")
    async def impostazioni_negozio(
        self, interaction: discord.Interaction, conferma: bool
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        await self._salva_impostazioni(interaction, {"shop_confirm": conferma})

    @comando_di_gruppo(
        "admin-livelli",
        nome="card",
        descrizione="Mostra o nascondi in questo server gli sfondi con immagine di card e profili.",
    )
    @app_commands.describe(
        sfondi="Sì = ognuno vede la sua immagine; No = solo colori e temi",
        sfondo="Sfondo di tutte le card del server per chi non ne ha uno suo (PNG, JPEG, WEBP; max 8 MB)",
        senza_sfondo="Sì = togli lo sfondo del server",
        colore="Colore di tutte le card per chi non ne ha scelto uno: #RRGGBB oppure auto (dall'icona)",
        senza_colore="Sì = togli il colore del server",
        sfondo_pronto="Sfondo già pronto",
    )
    @app_commands.autocomplete(sfondo_pronto=_completa_sfondo_pronto)
    async def impostazioni_card(
        self,
        interaction: discord.Interaction,
        sfondi: bool | None = None,
        sfondo: discord.Attachment | None = None,
        senza_sfondo: bool | None = None,
        colore: app_commands.Range[str, 1, 7] | None = None,
        senza_colore: bool | None = None,
        sfondo_pronto: app_commands.Range[str, 1, 20] | None = None,
    ) -> None:
        """NF-12, LIV-057: lo staff spegne gli sfondi con immagine. LIV-055, LIV-056: sfondo e colore del server."""
        if await _comando_rifiutato(interaction):
            return
        if not interaction.permissions.manage_guild:
            await interaction.response.send_message(
                await testo_per(interaction, "azz_serve_gestire_server"), ephemeral=True
            )
            return
        if (sfondo is not None or sfondo_pronto is not None) and senza_sfondo or (sfondo is not None and sfondo_pronto is not None) or (colore is not None and senza_colore):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_carichi_un_immagine_la"), ephemeral=True
            )
            return
        campi = {}
        if sfondi is not None:
            campi["card_images"] = sfondi
        if colore is not None:
            scelto = "auto" if colore.strip().lower() == "auto" else colore_valido(colore)
            if scelto is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_il_colore_deve_essere_nel"), ephemeral=True
                )
                return
            campi["card_colore"] = scelto
        if senza_colore:
            campi["card_colore"] = ""
        if sfondo is not None:
            await interaction.response.defer(ephemeral=True)
            pronto, errore = await _sfondo_pronto(sfondo)
            if errore:
                await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
                return
            await leveling_repo.set_sfondo_server(interaction.guild.id, pronto)
        elif sfondo_pronto is not None:  # LIV-053
            disegnato = await _sfondo_dal_catalogo(sfondo_pronto)
            if disegnato is None:
                await interaction.response.send_message(await testo_per(interaction, "sfondo_pronto_sconosciuto"), ephemeral=True)
                return
            await leveling_repo.set_sfondo_server(interaction.guild.id, disegnato)
        elif senza_sfondo:
            await leveling_repo.set_sfondo_server(interaction.guild.id, None)
        if not campi and sfondo is None and sfondo_pronto is None and not senza_sfondo:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_almeno_un_valore_da"), ephemeral=True
            )
            return
        if campi:
            try:
                await leveling_settings_repo.set_options(interaction.guild.id, **campi)
            except ValueError as errore:
                await self._rispondi_card(interaction, f"❌ {testo_errore(errore, await lingua_interazione(interaction))}")
                return
        await self._rispondi_card(interaction, await testo_per(interaction, "leveling_impostazioni_salvate"))

    @staticmethod
    async def _rispondi_card(interaction: discord.Interaction, testo: str) -> None:
        if interaction.response.is_done():
            await interaction.followup.send(testo, ephemeral=True)
        else:
            await interaction.response.send_message(testo, ephemeral=True)

    async def _salva_impostazioni(self, interaction: discord.Interaction, campi: dict) -> None:
        if not campi:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_almeno_un_valore_da"), ephemeral=True
            )
            return
        try:
            await leveling_settings_repo.set_options(interaction.guild.id, **campi)
        except ValueError as errore:
            await interaction.response.send_message(f"❌ {testo_errore(errore, await lingua_interazione(interaction))}", ephemeral=True)
            return
        config = await leveling_settings_repo.get_config(interaction.guild.id)
        await interaction.response.send_message(
            await testo_per(interaction, "leveling_impostazioni_salvate"), embed=_embed_impostazioni(config, await lingua_interazione(interaction)), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-livelli",
        nome="escludi",
        descrizione="Un canale, una categoria o un ruolo non dà XP (rifallo per toglierlo).",
    )
    @app_commands.describe(
        canale="Il canale senza XP (anche vocale o forum). Una categoria vale per tutti i suoi canali",
        ruolo="Il ruolo i cui membri non prendono XP",
    )
    async def impostazioni_escludi(
        self,
        interaction: discord.Interaction,
        canale: discord.abc.GuildChannel | None = None,
        ruolo: discord.Role | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if (canale is None) == (ruolo is None):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_un_canale_oppure_un"), ephemeral=True
            )
            return
        tipo, bersaglio = (
            ("canale_escluso", canale) if canale is not None else ("ruolo_escluso", ruolo)
        )
        config = await leveling_settings_repo.get_config(interaction.guild.id)
        gia = bersaglio.id in (
            config.canali_esclusi if canale is not None else config.ruoli_esclusi
        )
        if gia:
            await leveling_settings_repo.remove_rule(interaction.guild.id, tipo, bersaglio.id)
            testo = await testo_per(interaction, "leveling_escludi_di_nuovo_xp", mention=bersaglio.mention)
        else:
            try:
                await leveling_settings_repo.set_rule(interaction.guild.id, tipo, bersaglio.id)
            except RegolaPiena:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_hai_gia_esclusioni_di_questo", v1=MAX_REGOLE_PER_TIPO), ephemeral=True
                )
                return
            testo = await testo_per(interaction, "leveling_escludi_niente_xp", mention=bersaglio.mention)
        await interaction.response.send_message(testo, ephemeral=True)

    @comando_di_gruppo(
        "admin-livelli",
        nome="moltiplicatore",
        descrizione="XP moltiplicati in un canale o per un ruolo (fattore 1 = toglie la regola).",
    )
    @app_commands.describe(
        fattore="Da 0.1 a 10 (2 = XP doppi); 1 toglie la regola",
        canale="Il canale (anche vocale)",
        ruolo="Il ruolo",
    )
    async def impostazioni_moltiplicatore(
        self,
        interaction: discord.Interaction,
        fattore: app_commands.Range[float, FATTORE_MINIMO, FATTORE_MASSIMO],
        canale: discord.abc.GuildChannel | None = None,
        ruolo: discord.Role | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if (canale is None) == (ruolo is None):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_un_canale_oppure_un"), ephemeral=True
            )
            return
        tipo, bersaglio = (
            ("mult_canale", canale) if canale is not None else ("mult_ruolo", ruolo)
        )
        if fattore == 1:
            await leveling_settings_repo.remove_rule(interaction.guild.id, tipo, bersaglio.id)
            testo = await testo_per(interaction, "leveling_molt_nessuno", mention=bersaglio.mention)
        else:
            try:
                await leveling_settings_repo.set_rule(
                    interaction.guild.id, tipo, bersaglio.id, round(fattore, 2)
                )
            except RegolaPiena:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_hai_gia_moltiplicatori_di_questo", v1=MAX_REGOLE_PER_TIPO),
                    ephemeral=True,
                )
                return
            testo = await testo_per(interaction, "leveling_molt_impostato", fattore=f"{fattore:g}", mention=bersaglio.mention)
        await interaction.response.send_message(testo, ephemeral=True)
