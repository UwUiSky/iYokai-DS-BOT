"""
core/automod/automod_odio_azioni.py
===================================
Azioni della difesa dalle parole d'odio (D35) che parlano con Discord: la regola nativa
di blocco preventivo (creata e tenuta allineata dal bot) e il trattamento di una parola
sospetta (giudizio dell'AI, messaggio cancellato, richiamo all'utente che si cancella da
solo, timeout dopo N richiami in X minuti; con l'AI ferma si cancella senza contare il
richiamo). La logica sta in core/odio_*.py.
Funzioni coperte: SPEC §6 (D35)
"""

from __future__ import annotations

import logging
import time
from datetime import timedelta

import discord

from core import bot_roles
from core import channel_router as router
from core.moderazione_traduci import traducibile
from core import odio_moderazione
from core.automod_odio_nativo_logic import RULE_NAME_ODIO, costruisci_regex
from core.automod_parole_logic import trova
from core.odio_libreria_logic import MIN_MEMBRI_PER_CONTARE
from core.odio_opzioni import OpzioniOdio
from core.odio_opzioni import leggi as leggi_opzioni
from core.i18n import lingua_risposta, t
from core.odio_richiami_logic import ContatoreRichiami
from core.repositories.automod_advanced_repo import automod_advanced_repo
from core.motivi_salvati import motivo_registro

logger = logging.getLogger("iyokai.automod_odio")

MAX_REGOLE_A_PAROLE = 6  # regole «parole chiave» per server (LIMITI.md 1.7)
SECONDI_RICHIAMO_VISIBILE = 10
VIOLATION_PAROLE_SOSPETTE = "parole_sospette"

contatore = ContatoreRichiami()


async def sincronizza_blocco(guild: discord.Guild, opz: OpzioniOdio) -> tuple[bool, str | None]:
    """
    Crea, aggiorna o toglie la regola nativa di blocco preventivo. Restituisce (riuscito, avviso):
    riuscito e' False se su Discord la regola non e' come chiesto (limite, permessi, errore).
    Le regole dell'admin non si toccano mai: si conta solo il posto libero.
    """
    try:
        regole = await guild.fetch_automod_rules()
    except discord.Forbidden:
        return False, "Non ho il permesso di gestire le regole AutoMod di questo server (serve Gestire server)."
    except discord.HTTPException as errore:
        return False, f"Discord non mi ha fatto leggere le regole AutoMod: {str(errore)[:200]}"
    nostra = next((r for r in regole if r.name == RULE_NAME_ODIO), None)
    try:
        if not opz.blocco:
            if nostra is not None:
                await nostra.delete(reason=await motivo_registro(guild, "reg_automod_odio_azioni_blocco_preventivo_delle_frasi_odio_2"))
            return True, None
        regex = costruisci_regex()
        trigger = discord.AutoModTrigger(type=discord.AutoModRuleTriggerType.keyword, regex_patterns=list(regex.pattern))
        azioni = [discord.AutoModRuleAction(custom_message=opz.messaggio)]
        if nostra is not None:
            await nostra.edit(trigger=trigger, actions=azioni, enabled=True, reason=await motivo_registro(guild, "reg_automod_odio_azioni_blocco_preventivo_delle_frasi_odio"))
        else:
            a_parole = sum(1 for r in regole if r.trigger.type == discord.AutoModRuleTriggerType.keyword)
            if a_parole >= MAX_REGOLE_A_PAROLE:
                return False, (
                    f"Questo server ha già {MAX_REGOLE_A_PAROLE} regole AutoMod a parole chiave, il massimo di Discord: "
                    "non posso creare il blocco. Elimina una regola dal pannello di Discord e riprova."
                )
            await guild.create_automod_rule(
                name=RULE_NAME_ODIO, event_type=discord.AutoModRuleEventType.message_send, trigger=trigger,
                actions=azioni, enabled=True, reason=await motivo_registro(guild, "reg_automod_odio_azioni_blocco_preventivo_delle_frasi_odio"),
            )
    except discord.HTTPException as errore:
        return False, f"Discord ha rifiutato la regola: {str(errore)[:200]}"
    if regex.insulti_esclusi:
        return True, f"{regex.insulti_esclusi} insulti non sono entrati nella regola (limite di Discord): li ferma comunque il filtro del bot."
    return True, None


def _protetto(membro: discord.Member) -> bool:
    """Mai il timeout automatico a chi gestisce il server o a chi lo possiede."""
    return membro.guild.owner_id == membro.id or membro.guild_permissions.administrator or membro.guild_permissions.manage_guild


async def controlla_sospetta(message: discord.Message, testo: str, filtro_sospette, archivio=None) -> bool:
    """
    True se il messaggio e' stato trattato come insulto (cancellato, richiamo dato): chi chiama
    non deve fare altro. False se non c'e' parola sospetta o l'AI dice che e' un uso normale.
    """
    if not testo or trova(testo, filtro_sospette) is None:
        return False
    guild, autore = message.guild, message.author
    esito = await odio_moderazione.giudica_sospetta(guild.id, message.channel.id, autore.id, testo)
    if not esito.cancella:
        return False
    if esito.giudizio is not None:
        proprietario = guild.owner_id if (guild.member_count or 0) >= MIN_MEMBRI_PER_CONTARE else None
        await odio_moderazione.segnala_varianti(guild.id, testo, esito.giudizio, archivio, proprietario)
    cancellato = False
    try:
        await bot_roles.cancella_messaggio(message)
        cancellato = True
    except discord.HTTPException:  # gia' cancellato, permessi, errore di Discord
        pass
    opz = await leggi_opzioni(guild.id, archivio)
    # Con l'AI ferma il testo non e' stato giudicato (puo' essere un cognome): si cancella, ma
    # non e' un richiamo e non porta al timeout.
    giudicato = esito.motivo != odio_moderazione.MOTIVO_AI_FERMA
    n = contatore.registra(guild.id, autore.id, time.monotonic(), opz.minuti * 60) if giudicato else 0
    azioni = ["delete"] if cancellato else []
    timeout = giudicato and n >= opz.soglia and not _protetto(autore)
    if timeout:
        try:
            await bot_roles.isola(
                autore, timedelta(minutes=opz.timeout_minuti), reason=await motivo_registro(autore, "reg_automod_odio_azioni_automod_richiami_per_parole_odio", soglia=opz.soglia, minuti=opz.minuti)
            )
            azioni.append("timeout")
            contatore.azzera(guild.id, autore.id)
        except (discord.Forbidden, discord.HTTPException):
            timeout = False
    await _avvisa_utente(message, n, opz, timeout, esito.motivo)
    await _registra(message, azioni, esito.motivo, n, opz)
    return True


def _testo_richiamo(n: int, opz: OpzioniOdio, timeout: bool, ai_ferma: bool, lingua: str = "it") -> str:
    base = t("amodio_richiamo_sicurezza" if ai_ferma else "amodio_richiamo_base", lingua)
    if timeout:
        return t("amodio_richiamo_timeout", lingua, base=base, n=n, soglia=opz.soglia, minuti=opz.timeout_minuti)
    if n == 0:
        return base
    return t("amodio_richiamo_conteggio", lingua, base=base, n=n, soglia=opz.soglia, minuti=opz.minuti)


async def _avvisa_utente(message: discord.Message, n: int, opz: OpzioniOdio, timeout: bool, motivo: str) -> None:
    """Risposta nel canale che si cancella dopo pochi secondi; se il canale non lo permette, DM."""
    per_sicurezza = (odio_moderazione.MOTIVO_AI_FERMA, odio_moderazione.MOTIVO_AI_INCERTA, odio_moderazione.MOTIVO_NON_GIUDICABILE)
    lingua = await lingua_risposta(message.guild.id, pubblica=True)
    testo = _testo_richiamo(n, opz, timeout, motivo in per_sicurezza, lingua)
    menzioni = discord.AllowedMentions(users=[message.author], roles=False, everyone=False)
    try:
        await message.channel.send(
            f"{message.author.mention} {testo}", delete_after=SECONDI_RICHIAMO_VISIBILE, allowed_mentions=menzioni
        )
        return
    except (discord.Forbidden, discord.HTTPException):
        pass
    try:
        await message.author.send(f"{message.guild.name}: {testo}")
    except (discord.Forbidden, discord.HTTPException):
        pass  # DM chiusi: il log dello staff dice comunque cosa e' successo


async def _registra(message: discord.Message, azioni: list[str], motivo: str, n: int, opz: OpzioniOdio) -> None:
    guild = message.guild
    contenuto = (message.content or "")[:200]
    await automod_advanced_repo.log_action(
        guild.id, message.author.id, message.channel.id, VIOLATION_PAROLE_SOSPETTE, tuple(azioni), contenuto
    )
    impostazioni = await automod_advanced_repo.get_settings(guild.id)
    canale = await router.destinazione(guild, router.TIPO_AUTOMOD, impostazioni.log_channel_id)
    if canale is None:
        return
    lingua = await lingua_risposta(guild.id, pubblica=True)
    embed = discord.Embed(title=t("amodio_giudicata_titolo", lingua), color=discord.Color.orange())
    embed.add_field(name=t("amodio_utente", lingua), value=f"{message.author.mention} ({message.author.id})", inline=False)
    embed.add_field(name=t("amodio_canale", lingua), value=message.channel.mention, inline=True)
    embed.add_field(name=t("amodio_azioni", lingua), value=", ".join(azioni) or t("amodio_nessuna", lingua), inline=True)
    embed.add_field(name=t("amodio_giudizio", lingua), value=_etichetta_motivo(motivo, lingua), inline=True)
    richiami = (t("amodio_richiami_valore", lingua, n=n, soglia=opz.soglia, minuti=opz.minuti)
                if n else t("amodio_richiami_non_contato", lingua))
    embed.add_field(name=t("amodio_richiami", lingua), value=richiami, inline=True)
    if contenuto:
        embed.add_field(name=t("amodio_contenuto", lingua), value=contenuto, inline=False)
    await router.invia_a(canale, guild, router.TIPO_AUTOMOD, **await traducibile(guild, embed=embed))


def _etichetta_motivo(motivo: str, lingua: str = "it") -> str:
    chiave = {
        odio_moderazione.MOTIVO_AI: "amodio_motivo_ai",
        odio_moderazione.MOTIVO_CACHE: "amodio_motivo_cache",
        odio_moderazione.MOTIVO_AI_FERMA: "amodio_motivo_ai_ferma",
        odio_moderazione.MOTIVO_AI_INCERTA: "amodio_motivo_ai_incerta",
        odio_moderazione.MOTIVO_NON_GIUDICABILE: "amodio_motivo_non_giudicabile",
    }.get(motivo)
    return t(chiave, lingua) if chiave else motivo
