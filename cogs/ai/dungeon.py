"""
cogs/ai/dungeon.py
==================
Dungeon di gruppo con scelte votate: l'admin avvia la partita in un canale, ognuno sceglie la classe,
poi a ogni stanza il gruppo vota con i bottoni (a tempo). La riuscita dipende da classi e livelli di chi
partecipa. La storia è un albero di stanze scritto dall'AI in anticipo, salvato nella libreria comune e
riusato in ogni server con lo stesso tema; l'AI scrive solo i rami che mancano. Con l'AI ferma c'è
una storia pronta.
Funzioni coperte: SPEC §25.53–§25.55, §25.99 (AI-R-058..060, AI-R-106)

I comandi stanno in `/admin-ai dungeon` (D43): `/fun` ha già 25 figli. I bottoni sono di tutti.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from cogs.ai._comune import NESSUNA_MENZIONE, chiedi, registra_modulo_ai, taglia
from core import dungeon_logic as logica
from core.voce_eventi_logic import lancia_evento_vocale
from core.ai_servizio import RichiestaAI
from core.ai_impostazioni import lore_del_server
from core.ai_testi_logic import chiave_libreria, estrai_json, testo_lore
from core.bot_ready import attendi_bot_pronto
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.repositories.ai_gioco_repo import Partita, ai_gioco_repo
from core.repositories.ai_repo import ai_repo
from core.repositories.leveling_repo import leveling_repo
from core.repositories.leveling_settings_repo import leveling_settings_repo
from core.ui_base import BaseView
from core.giro_periodico import giro_periodico
from core.i18n import lingua_interazione, lingua_risposta, t, testo_per

logger = logging.getLogger("iyokai.ai_dungeon")

SOTTO_DUNGEON = ("dungeon", "Dungeon di gruppo con scelte votate")
PREMIO_MONETE, PREMIO_XP, MAX_PREMIATI = 50, 30, 25
AGGIORNA: set[int] = set()
TOKEN_STORIA = 1800


# ---------------------------------------------------------------- storia: libreria, AI, riserva
async def tema_del_server(guild_id: int) -> tuple[str, str]:
    """(chiave del tema, testo della lore) del server; senza tema vale quello degli yokai."""
    cfg = await ai_repo.get_config(guild_id)
    return cfg.lore_tema or "yokai", await lore_del_server(guild_id, cfg)


async def testi_del_server(guild_id: int) -> tuple[str, str, bool]:
    """
    (tema, lore per l'AI, libreria del solo server). Con le parole libere dell'admin nella lore, i testi nascono con quella lore
    e restano nella libreria del solo server; senza, nascono col solo tema pronto e valgono per tutti (SC2-7).
    """
    cfg = await ai_repo.get_config(guild_id)
    tema = cfg.lore_tema or "yokai"
    if (cfg.lore_testo or "").strip():
        return tema, await lore_del_server(guild_id, cfg), True
    return tema, testo_lore(cfg.lore_tema, None), False


async def scegli_storia(guild_id: int, user_id: int, tema: str, lore: str, lingua: str = "it", privata: bool = False):
    """(id, Storia). Libreria del tema (non giocata di recente) → AI → storia pronta nella lingua del server. Salva ciò che l'AI scrive.
    `privata`: la storia nasce dalla lore libera del server e resta nella libreria di quel solo server."""
    giocate = await ai_gioco_repo.storie_giocate(guild_id)
    libreria = chiave_libreria(tema, lingua) + (f"#{guild_id}" if privata else "")  # ogni lingua ha la sua libreria
    trovata = await ai_gioco_repo.storia_trova(libreria, giocate)
    if trovata is not None:
        storia = await ai_gioco_repo.storia_carica(trovata)
        if storia is not None and storia.nodo(storia.inizio) is not None:
            return trovata, storia
    risposta, _ = await chiedi(RichiestaAI(
        user_id=user_id, funzione="dungeon_storia", tipo="testo", testo=f"Theme: {tema}", guild_id=guild_id, fascia="media",
        istruzioni=logica.istruzioni_storia(lore), riusa=False, max_token=TOKEN_STORIA, lingua=lingua,
        libreria_comune=not privata,
    ))
    nuova = logica.leggi_storia(risposta.testo) if risposta else None
    if nuova is not None:
        salvata = await ai_gioco_repo.storia_salva(libreria, nuova)  # testo scritto dall'AI da zero: vale per ogni server
        if salvata is not None:
            return salvata, nuova
    pronta = logica.storia_pronta(tema, lingua)
    chiave = f"pronta_{tema}" if lingua == "it" else f"pronta_{tema}_{lingua}"  # una storia pronta per lingua
    salvata = await ai_gioco_repo.storia_salva(chiave, pronta) or await ai_gioco_repo.storia_trova(chiave)
    return salvata, pronta


async def scrivi_nodo(
    guild_id: int, user_id: int, lore: str, cronologia: list[str], id_nodo: str, lingua: str = "it", privata: bool = False,
) -> tuple[logica.Nodo, bool]:
    """La stanza che manca (AI-R-059): (stanza, scritta dall'AI). Senza AI un finale pronto, che non va in libreria."""
    risposta, _ = await chiedi(RichiestaAI(
        user_id=user_id, funzione="dungeon_stanza", tipo="testo", guild_id=guild_id, fascia="media", riusa=False, max_token=700,
        testo="Path: " + (logica.riassunto_per_storia(cronologia) or "start"), istruzioni=logica.istruzioni_nodo(lore, cronologia),
        conta_utente=False, lingua=lingua, libreria_comune=not privata,
    ))
    if risposta:
        nodo = logica.leggi_nodo(estrai_json(risposta.testo), id_forzato=id_nodo)
        if nodo is not None:
            return nodo, True
    return logica.nodo_finale_locale(id_nodo, "neutro", lingua), False


# ---------------------------------------------------------------- aspetto
def embed_stanza(p: Partita, storia: logica.Storia, nodo: logica.Nodo, voti: list[int] | None = None, giocatori: int = 0, lingua: str = "it") -> discord.Embed:
    embed = discord.Embed(title=taglia(storia.titolo, 256), description=taglia(nodo.testo, 3000), color=discord.Color.dark_purple())
    if not nodo.finale:
        righe = [f"{i + 1}. {s.testo}" + (t("ai_dungeon_voti_della_scelta", lingua, voti=voti[i]) if voti else "") for i, s in enumerate(nodo.scelte)]
        embed.add_field(name=t("ai_dungeon_cosa_fate", lingua), value="\n".join(righe), inline=False)
        embed.set_footer(text=t("ai_dungeon_votate_entro_secondi_giocatori", lingua, secondi_voto=logica.SECONDI_VOTO, giocatori=giocatori, stanza=len(p.cronologia) + 1))
    return embed


def embed_lobby(storia: logica.Storia, tema: str, giocatori: dict[str, int], lingua: str = "it") -> discord.Embed:
    embed = discord.Embed(
        title=taglia(t("ai_dungeon_titolo", lingua, titolo=storia.titolo), 256), color=discord.Color.dark_purple(),
        description=t("ai_dungeon_si_parte_tra_secondi_scegli_la_tua", lingua, secondi_lobby=logica.SECONDI_LOBBY),
    )
    classi = ", ".join(f"{logica.nome_classe(nome, lingua)} ({logica.nome_prova(prova, lingua)})" for nome, prova in logica.classi_del_tema(tema))
    embed.add_field(name=t("ai_dungeon_classi", lingua), value=classi, inline=False)
    if giocatori:
        embed.add_field(name=t("ai_dungeon_nel_gruppo", lingua), value=", ".join(f"{logica.nome_classe(c, lingua)}: {n}" for c, n in giocatori.items()), inline=False)
    return embed


# ---------------------------------------------------------------- bottoni
class _Bottone(discord.ui.Button):
    def __init__(self, custom_id: str, label: str, stile, indice: int, tipo: str) -> None:
        super().__init__(label=label[:80], style=stile, custom_id=custom_id)
        self.indice = indice
        self.tipo = tipo

    async def callback(self, interaction: discord.Interaction) -> None:
        await (scelta_classe if self.tipo == "classe" else voto)(interaction, self.indice)


class DungeonView(BaseView):
    """Senza argomenti: tutti i bottoni, registrati all'avvio per i messaggi vecchi. Con argomenti: quelli della fase."""

    def __init__(self, classi: list[str] | None = None, scelte: list[str] | None = None) -> None:
        super().__init__(timeout=None)
        if classi is None and scelte is None:
            classi = [f"Classe {i + 1}" for i in range(3)]
            scelte = [f"Scelta {i + 1}" for i in range(logica.MAX_SCELTE)]
            for i, nome in enumerate(classi):
                self.add_item(_Bottone(f"aidg:c{i}", nome, discord.ButtonStyle.secondary, i, "classe"))
            for i, nome in enumerate(scelte):
                self.add_item(_Bottone(f"aidg:v{i}", nome, discord.ButtonStyle.primary, i, "voto"))
            return
        for i, nome in enumerate(classi or []):
            self.add_item(_Bottone(f"aidg:c{i}", nome, discord.ButtonStyle.secondary, i, "classe"))
        for i, nome in enumerate(scelte or []):
            self.add_item(_Bottone(f"aidg:v{i}", nome, discord.ButtonStyle.primary, i, "voto"))


async def scelta_classe(interaction: discord.Interaction, indice: int) -> None:
    p = await ai_gioco_repo.partita_per_messaggio(interaction.message.id) if interaction.message else None
    if p is None or p.stato != "lobby":
        await interaction.response.send_message(await testo_per(interaction, "ai_dungeon_la_partita_e_gia_cominciata_o_e"), ephemeral=True)
        return
    tema, _ = await tema_del_server(p.guild_id)
    classi = logica.classi_del_tema(tema)
    if not 0 <= indice < len(classi):
        await interaction.response.send_message(await testo_per(interaction, "ai_dungeon_classe_sconosciuta"), ephemeral=True)
        return
    await ai_gioco_repo.partita_giocatore(p.id, interaction.user.id, classi[indice][0])
    lingua = await lingua_interazione(interaction)
    await interaction.response.send_message(t("ai_dungeon_sei_nel_gruppo_come", lingua, classe=logica.nome_classe(classi[indice][0], lingua)), ephemeral=True)
    AGGIORNA.add(p.id)


async def voto(interaction: discord.Interaction, indice: int) -> None:
    p = await ai_gioco_repo.partita_per_messaggio(interaction.message.id) if interaction.message else None
    if p is None or p.stato != "in_corso":
        await interaction.response.send_message(await testo_per(interaction, "ai_dungeon_il_voto_non_e_aperto"), ephemeral=True)
        return
    if not await ai_gioco_repo.partita_voto(p.id, interaction.user.id, indice):
        tema, _ = await tema_del_server(p.guild_id)
        await ai_gioco_repo.partita_giocatore(p.id, interaction.user.id, logica.classi_del_tema(tema)[0][0])  # arriva in corsa
        await ai_gioco_repo.partita_voto(p.id, interaction.user.id, indice)
    await interaction.response.send_message(await testo_per(interaction, "ai_dungeon_voto_registrato_puoi_cambiarlo"), ephemeral=True)
    AGGIORNA.add(p.id)


# ---------------------------------------------------------------- andamento della partita
async def _carica(p: Partita):
    storia = await ai_gioco_repo.storia_carica(p.storia_id)
    return storia


async def _messaggio(bot: commands.Bot, p: Partita) -> discord.Message | None:
    canale = bot.get_channel(p.channel_id)
    if canale is None or p.message_id is None:
        return None
    try:
        return await canale.fetch_message(p.message_id)
    except discord.HTTPException:
        return None


async def aggiorna_messaggio(bot: commands.Bot, partita_id: int) -> None:
    """Ridisegna lobby o stanza con i voti contati (al più ogni 5 secondi)."""
    p = await ai_gioco_repo.partita(partita_id)
    if p is None or p.stato == "finita":
        return
    storia = await _carica(p)
    messaggio = await _messaggio(bot, p)
    if storia is None or messaggio is None:
        return
    giocatori = await ai_gioco_repo.partita_giocatori(p.id)
    tema, _ = await tema_del_server(p.guild_id)
    lingua = await lingua_risposta(p.guild_id, pubblica=True)  # il messaggio lo leggono tutti
    if p.stato == "lobby":
        conta: dict[str, int] = {}
        for _, classe, _ in giocatori:
            conta[classe] = conta.get(classe, 0) + 1
        await messaggio.edit(embed=embed_lobby(storia, tema, conta, lingua))
        return
    nodo = storia.nodo(p.nodo)
    voti = [sum(1 for _, _, v in giocatori if v == i) for i in range(len(nodo.scelte))] if nodo else None
    if nodo:
        await messaggio.edit(embed=embed_stanza(p, storia, nodo, voti, len(giocatori), lingua))


async def _mostra_stanza(bot: commands.Bot, p: Partita, storia: logica.Storia, nodo: logica.Nodo, giocatori: int) -> None:
    messaggio = await _messaggio(bot, p)
    if messaggio is None:
        return
    vista = None if nodo.finale else DungeonView(scelte=[s.testo for s in nodo.scelte])
    lingua = await lingua_risposta(p.guild_id, pubblica=True)
    await messaggio.edit(embed=embed_stanza(p, storia, nodo, None, giocatori, lingua), view=vista)
    # Racconto a voce (facoltativo, per server): la stanza viene dalla libreria della storia, mai dai messaggi del server.
    lancia_evento_vocale(p.guild_id, "dungeon", messaggio.channel, [], lingua, testo=nodo.testo)


async def premia_gruppo(guild_id: int, user_ids: list[int]) -> int:
    """Monete e XP a chi ha giocato fino alla vittoria (piccoli e a tetto fisso), più un frammento da collezione."""
    tetto = (await leveling_settings_repo.get_config(guild_id)).impostazioni.max_level
    dati = 0
    for user_id in user_ids[:MAX_PREMIATI]:
        try:
            await leveling_repo.add_coins(guild_id, user_id, PREMIO_MONETE)
            await leveling_repo.modifica_xp(guild_id, user_id, "aggiungi", PREMIO_XP, tetto)
            await ai_gioco_repo.frammento_sblocca(guild_id, user_id, "dungeon")
            dati += 1
        except Exception:
            logger.warning("Premio del dungeon non assegnato a %s.", user_id, exc_info=True)
    return dati


async def avanza(bot: commands.Bot, p: Partita, rng=None) -> None:
    """Il tempo è scaduto: la lobby parte, oppure il voto si chiude e il gruppo passa alla stanza dopo (o alla fine)."""
    storia = await _carica(p)
    giocatori = await ai_gioco_repo.partita_giocatori(p.id)
    adesso = datetime.now(timezone.utc)
    if storia is None:
        await ai_gioco_repo.partita_chiudi(p.id, "annullata")
        return
    if p.stato == "lobby":
        if not giocatori:
            await ai_gioco_repo.partita_chiudi(p.id, "annullata")
            messaggio = await _messaggio(bot, p)
            if messaggio is not None:
                await messaggio.edit(
                    content=t("ai_dungeon_nessuno_si_e_unito_il_dungeon_e", await lingua_risposta(p.guild_id, pubblica=True)),
                    embed=None, view=None,
                )
            return
        await ai_gioco_repo.partita_avanza(p.id, storia.inizio, adesso + timedelta(seconds=logica.SECONDI_VOTO), None)
        p = await ai_gioco_repo.partita(p.id)
        await _mostra_stanza(bot, p, storia, storia.nodo(storia.inizio), len(giocatori))
        return
    nodo = storia.nodo(p.nodo)
    if nodo is None or nodo.finale:
        await ai_gioco_repo.partita_chiudi(p.id, nodo.esito if nodo else "annullata")
        return
    tema, lore, _ = await testi_del_server(p.guild_id)
    # Un ramo scritto resta nella storia: con una storia comune non entra la lore libera di questo server (SC2-7).
    storia_privata = (await ai_gioco_repo.storia_tema(p.storia_id) or "").endswith(f"#{p.guild_id}")
    if not storia_privata:
        lore = testo_lore(tema, None)
    scelta_idx = logica.scelta_vincente({u: v for u, _, v in giocatori if v is not None}, len(nodo.scelte), rng)
    scelta = nodo.scelte[scelta_idx]
    livelli = {}
    for u, _, _ in giocatori:
        livelli[u] = (await leveling_repo.get_totals(p.guild_id, u)).level
    squadra = [(logica.prova_della_classe(tema, classe), livelli[u]) for u, classe, _ in giocatori]
    prob = logica.probabilita_successo(scelta.prova, scelta.difficolta, squadra)
    riuscita = logica.riesce(prob, rng)
    destinazione = scelta.successo if riuscita else scelta.fallimento
    traccia = f"{scelta.testo} ({'succeeded' if riuscita else 'failed'})"
    prossimo = storia.nodo(destinazione)
    if len(p.cronologia) + 1 >= logica.MAX_STANZE and (prossimo is None or not prossimo.finale):
        prossimo = logica.nodo_finale_locale(destinazione, "neutro", await lingua_risposta(p.guild_id, pubblica=True))  # la storia non si allunga all'infinito
    elif prossimo is None:
        prossimo, dall_ai = await scrivi_nodo(p.guild_id, giocatori[0][0] if giocatori else 0, lore, list(p.cronologia) + [traccia], destinazione, await lingua_risposta(p.guild_id, pubblica=True), storia_privata)
        if dall_ai:
            await ai_gioco_repo.storia_nodo_salva(p.storia_id, prossimo)  # il ramo scritto resta nella libreria
    if prossimo.finale:
        await ai_gioco_repo.partita_avanza(p.id, prossimo.id, adesso + timedelta(minutes=5), traccia)
        await ai_gioco_repo.partita_chiudi(p.id, prossimo.esito)
        p = await ai_gioco_repo.partita(p.id)
        premiati = await premia_gruppo(p.guild_id, [u for u, _, _ in giocatori]) if prossimo.esito == "vittoria" else 0
        messaggio = await _messaggio(bot, p)
        if messaggio is not None:
            lingua = await lingua_risposta(p.guild_id, pubblica=True)
            embed = embed_stanza(p, storia, prossimo, lingua=lingua)
            embed.add_field(
                name=t("ai_dungeon_fine", lingua),
                value=t({"vittoria": "ai_dungeon_vittoria", "sconfitta": "ai_dungeon_sconfitta", "neutro": "ai_dungeon_neutro"}[prossimo.esito], lingua)
                + (t("ai_dungeon_premio_a_giocatori", lingua, giocatori=premiati) if premiati else ""),
                inline=False,
            )
            await messaggio.edit(embed=embed, view=None)
        return
    await ai_gioco_repo.partita_avanza(p.id, prossimo.id, adesso + timedelta(seconds=logica.SECONDI_VOTO), traccia)
    p = await ai_gioco_repo.partita(p.id)
    await _mostra_stanza(bot, p, storia, prossimo, len(giocatori))


async def avvia_partita(bot: commands.Bot, guild: discord.Guild, canale: discord.TextChannel, user_id: int) -> tuple[int | None, str]:
    """(id, "") oppure (None, chiave del motivo): la traduce chi risponde alla persona."""
    tema, lore, privata = await testi_del_server(guild.id)
    lingua = await lingua_risposta(guild.id, pubblica=True)  # la partita la leggono tutti: decide il server
    storia_id, storia = await scegli_storia(guild.id, user_id, tema, lore, lingua, privata)
    if storia_id is None:
        return None, "ai_dungeon_storia_non_pronta"
    scade = datetime.now(timezone.utc) + timedelta(seconds=logica.SECONDI_LOBBY)
    partita_id = await ai_gioco_repo.partita_crea(guild.id, canale.id, storia_id, storia.inizio, scade)
    if partita_id is None:
        return None, "ai_dungeon_canale_occupato"
    try:
        messaggio = await canale.send(
            embed=embed_lobby(storia, tema, {}, lingua), view=DungeonView(classi=[logica.nome_classe(c, lingua) for c, _ in logica.classi_del_tema(tema)], scelte=[]),
            allowed_mentions=NESSUNA_MENZIONE,
        )
    except discord.HTTPException:
        await ai_gioco_repo.partita_chiudi(partita_id, "annullata")
        return None, "ai_boss_canale_non_scrivibile"
    await ai_gioco_repo.partita_imposta_messaggio(partita_id, messaggio.id)
    return partita_id, ""


class AiDungeonCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_view(DungeonView())
        self._ciclo.start()
        await super().cog_load()

    async def cog_unload(self) -> None:
        self._ciclo.cancel()
        await super().cog_unload()

    @giro_periodico(seconds=5)
    async def _ciclo(self) -> None:
        for partita_id in list(AGGIORNA):
            AGGIORNA.discard(partita_id)
            await aggiorna_messaggio(self.bot, partita_id)
        for p in await ai_gioco_repo.partite_scadute():
            try:
                await avanza(self.bot, p)
            except Exception:
                logger.warning("Dungeon %s non avanzato.", p.id, exc_info=True)
                await ai_gioco_repo.partita_chiudi(p.id, "annullata")

    @_ciclo.before_loop
    async def _prima(self) -> None:
        await attendi_bot_pronto(self.bot)

    @comando_di_gruppo("admin-ai", nome="avvia", descrizione="Avvia un dungeon di gruppo in un canale.", sottogruppo=SOTTO_DUNGEON)
    @app_commands.describe(canale="Dove giocare (vuoto: questo canale)")
    async def dungeon_avvia(self, interaction: discord.Interaction, canale: discord.TextChannel | None = None) -> None:
        destinazione = canale or interaction.channel
        if not isinstance(destinazione, discord.TextChannel):
            await interaction.response.send_message(await testo_per(interaction, "embedbuilder_scegli_un_canale_di_testo"), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        partita_id, motivo = await avvia_partita(self.bot, interaction.guild, destinazione, interaction.user.id)
        await interaction.followup.send(
            await testo_per(interaction, "ai_dungeon_dungeon_aperto_in", mention=destinazione.mention) if partita_id else await testo_per(interaction, motivo), ephemeral=True,
        )

    @comando_di_gruppo("admin-ai", nome="storie", descrizione="Storie di dungeon pronte per il tema", sottogruppo=SOTTO_DUNGEON)
    async def dungeon_storie(self, interaction: discord.Interaction) -> None:
        tema, _ = await tema_del_server(interaction.guild_id)
        n = await ai_gioco_repo.storie_conta(chiave_libreria(tema, await lingua_risposta(interaction.guild_id, pubblica=True)))
        await interaction.response.send_message(
            await testo_per(interaction, "ai_dungeon_per_il_tema_ci_sono_storie_pronte", tema=tema, n=n), ephemeral=True,
        )


async def setup(bot: commands.Bot) -> None:
    registra_modulo_ai()
    await bot.add_cog(AiDungeonCog(bot))
