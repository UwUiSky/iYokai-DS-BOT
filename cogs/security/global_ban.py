"""
cogs/security/global_ban.py
================================
Ban globale (SPEC.md §7.3) — propagazione cross-server di un ban
scattato dalla Spam Trap (§7.3) verso ogni altro server che condivide
il bot E ha aderito alla stessa rete di ban globali. Modulo CANDIDATO
PREMIUM (come Spam Trap/Anti-Raid/Anti-Nuke).

Vedi core/moderazione/global_ban_logic.py per la nota di design completa sul
perché questo è distinto dal ban globale via fingerprint/alt-
detection descritto in SPEC.md §4.3 (quello resta bloccato,
correttamente, sulla dipendenza da §4.2 — raccolta OAuth2 al momento
del verify — non costruita): qui si banna lo STESSO account Discord
(stesso user id) su ogni server aderente, non un account diverso
sospettato di essere un alt.

L'opt-in usa l'attivazione modulo già esistente
(`db.is_module_active_for_guild`/`set_module_active_for_guild`,
MODULE_GLOBAL_BAN) — nessuna tabella di configurazione dedicata,
vedi core/repositories/global_ban_repo.py. Reciprocità: un ban
scattato nel server A si propaga al server B SOLO SE entrambi hanno
il modulo attivo — un server che non ha aderito non riceve mai un
ban deciso altrove.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

import discord
from discord import app_commands
from discord.ext import commands

from core import ac_ban
from core import ban_rete
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.config import config as config_bot
from core.ui_base import BaseView

from core.database import db
from core.rete_protezione import PREFISSO_MOTIVO_BAN_GLOBALE
from core.global_ban_logic import (
    MAX_SERVER_PER_BAN,
    decisione_propagazione,
    modo_di_arrivo,
    punteggio_affidabilita,
    should_propagate_ban,
)
from core.i18n import lingua_interazione, t, testo_guild, testo_per
from core.premium import PremiumModule, registry, requires_module
from core.repositories.ac_ban_repo import ac_ban_repo
from core.repositories.global_ban_repo import global_ban_repo
from core.repositories.rete_repo import rete_repo
from core.security_raid_state import nuke_in_corso, raid_in_corso
from core.security_access import SETTING_STAFF_ROLES, is_staff_exempt, premium_sbloccato
from core.motivi_salvati import motivo_registro
from core import owner_totp
from core.owner_totp import CodiceTotp

logger = logging.getLogger("iyokai.global_ban")

MODULE_GLOBAL_BAN = "global_ban"

# Pausa tra un ban propagato e il successivo: la rete puo' avere migliaia di
# server e Discord non vuole raffiche di richieste (LIMITI.md, Parte 4, punto 17).
PAUSA_TRA_I_BAN = 0.2

# Il motivo con cui i ban propagati partono: serve a riconoscerli quando si tolgono.
PREFISSO_MOTIVO = PREFISSO_MOTIVO_BAN_GLOBALE


async def _aderisce(bot: commands.Bot, guild_id: int) -> bool:
    """Il server ha attivato il ban globale e, se il modulo è premium, lo ha sbloccato."""
    if not await db.is_module_active_for_guild(guild_id, MODULE_GLOBAL_BAN):
        return False
    return await premium_sbloccato(guild_id, MODULE_GLOBAL_BAN, bot)


async def _direzioni(bot: commands.Bot, guild_id: int) -> tuple[bool, bool]:
    """(invia, ricevi) del server: (False, False) se non partecipa alla rete."""
    if not await _aderisce(bot, guild_id):
        return False, False
    return await global_ban_repo.get_direction(guild_id)


@dataclass
class _Episodio:
    """
    Una propagazione (o la sua revoca) per (server sorgente, utente). La
    propagazione tiene il blocco finche' gira; una revoca arrivata nel
    mezzo alza `revocato`, la propagazione si ferma al ban successivo e la
    revoca, quando prende il blocco, trova il registro completo di cio' che
    e' partito. Cosi' dopo un appello accolto non parte nessun ban in piu'.
    """

    blocco: asyncio.Lock = field(default_factory=asyncio.Lock)
    revocato: bool = False
    in_uso: int = 0


_episodi: dict[tuple[int, int], _Episodio] = {}


def _prendi_episodio(chiave: tuple[int, int]) -> _Episodio:
    episodio = _episodi.get(chiave)
    if episodio is None:
        episodio = _episodi[chiave] = _Episodio()
    episodio.in_uso += 1
    return episodio


def _lascia_episodio(chiave: tuple[int, int], episodio: _Episodio) -> None:
    episodio.in_uso -= 1
    if episodio.in_uso <= 0 and _episodi.get(chiave) is episodio:
        del _episodi[chiave]


async def _staff_nel_server(target: discord.Guild, user_id: int) -> bool:
    """L'utente e' staff (admin/mod, un bot, ruolo staff) nel server di arrivo? Lo staff non si banna."""
    membro = target.get_member(user_id)
    if membro is None:
        return False
    ruoli = await db.get_guild_setting(target.id, SETTING_STAFF_ROLES, default=[])
    return is_staff_exempt(membro, target, set(ruoli or ()))


# Tetto di propagazioni che girano insieme: in un raid la coda non deve rallentare i ban locali,
# che non passano di qui e quindi hanno sempre la precedenza sulle richieste a Discord.
TETTO_PROPAGAZIONI_INSIEME = 2
_coda_propagazioni = asyncio.Semaphore(TETTO_PROPAGAZIONI_INSIEME)

CATEGORIA_RETE = "ban_globale"  # categoria della proposta nella rete dei ban (core/sicurezza/rete_protezione.py)
TETTO_PROPOSTE_AL_GIORNO = 5  # proposte che un server può ricevere in un giorno, da tutti


def _giorni_da(quando) -> int:
    if quando is None:
        return 0
    return max(0, (discord.utils.utcnow() - quando).days)


async def calcola_affidabilita(
    source_guild: discord.Guild, user_id: int, reason: str, con_prova: bool
) -> tuple[int, list[str], int]:
    """Punteggio del server che manda il ban, i codici che hanno pesato e quanti ban ha già mandato oggi."""
    ban_ora = await global_ban_repo.ban_propagati_dal_server(source_guild.id, 1)
    ban_oggi = await global_ban_repo.ban_propagati_dal_server(source_guild.id, 24)
    conferme = await global_ban_repo.conferme_altri_server(user_id, source_guild.id)
    punteggio, codici = punteggio_affidabilita(
        membri=source_guild.member_count or 0,
        giorni_server=_giorni_da(source_guild.created_at),
        giorni_bot=_giorni_da(getattr(source_guild.me, "joined_at", None)),
        ban_ultima_ora=ban_ora + 1,  # il ban che sta partendo conta
        ban_oggi=ban_oggi + 1,
        motivo=reason,
        con_prova=con_prova,
        conferme=conferme,
    )
    return punteggio, codici, ban_oggi + 1


async def propagate_ban(
    bot: commands.Bot, source_guild: discord.Guild, user_id: int, reason: str, *, con_prova: bool = False
) -> list[int]:
    """
    Chiamata dalla Spam Trap (§7.3) subito dopo un ban confermato.
    Restituisce gli ID dei server a cui il ban è arrivato (proposta o ban).

    Cancelli, in ordine: il server sorgente deve avere acceso «invia» (di base è spento);
    non deve essere sotto raid o nuke in questo momento; deve essere abbastanza grande
    e vecchio e non bannare a raffica (punteggio di affidabilità, vedi
    core/moderazione/global_ban_logic.py). Ogni tentativo lascia una riga nel registro, anche se
    rifiutato. Nei server che hanno acceso «ricevi» il ban arriva come PROPOSTA con
    i tasti Banna/Ignora (core/sicurezza/rete_protezione.py); il ban parte da solo solo se lo
    staff di quel server ha scelto il modo automatico E il punteggio è alto.
    Lo staff del server di arrivo e i bot non si propongono mai. Se qualcosa
    fallisce su un server, si salta quello e si va avanti. Se nel frattempo
    l'appello viene accolto (`revoca_ban_propagati`) la propagazione si ferma.
    """
    source_invia, _ = await _direzioni(bot, source_guild.id)
    if not source_invia:
        return []
    punteggio, codici, ban_oggi = await calcola_affidabilita(source_guild, user_id, reason, con_prova)
    rifiuto = decisione_propagazione(
        punteggio=punteggio,
        raid_o_nuke_in_corso=raid_in_corso(source_guild.id) or nuke_in_corso(source_guild.id),
        invia=source_invia,
        ban_oggi=ban_oggi,
    ) or ("bloccato" if await rete_repo.e_bloccato(source_guild.id) else None)
    if rifiuto:
        await global_ban_repo.registra_episodio(source_guild.id, user_id, punteggio, codici, f"rifiutato:{rifiuto}")
        logger.info("Ban globale: server %s rifiutato (%s, punteggio %s).", source_guild.id, rifiuto, punteggio)
        return []
    await global_ban_repo.registra_episodio(source_guild.id, user_id, punteggio, codici, "propagato")
    # La pulizia del registro vecchio una volta per giro, non a ogni riga.
    await global_ban_repo.purge_old()

    chiave = (source_guild.id, user_id)
    episodio = _prendi_episodio(chiave)
    propagati: list[int] = []
    try:
        async with _coda_propagazioni, episodio.blocco:
            for target in list(bot.guilds):
                if episodio.revocato or len(propagati) >= MAX_SERVER_PER_BAN:
                    break
                if target.id == source_guild.id:
                    continue
                _, target_riceve = await _direzioni(bot, target.id)
                if not should_propagate_ban(
                    source_guild_id=source_guild.id,
                    target_guild_id=target.id,
                    source_opted_in=source_invia,
                    target_opted_in=target_riceve,
                ):
                    continue
                if await _staff_nel_server(target, user_id):
                    logger.info(
                        "Ban globale: %s è staff nel server %s, non lo banno lì.", user_id, target.id
                    )
                    continue
                # Il ban e la sua riga di registro non si spezzano se chi chiama viene annullato.
                if await asyncio.shield(_consegna(bot, source_guild, target, user_id, reason, punteggio, codici)):
                    propagati.append(target.id)
                if PAUSA_TRA_I_BAN:
                    await asyncio.sleep(PAUSA_TRA_I_BAN)
    finally:
        _lascia_episodio(chiave, episodio)
    return propagati


async def _consegna(
    bot: commands.Bot, source_guild: discord.Guild, target: discord.Guild, user_id: int,
    reason: str, punteggio: int, codici: list[str],
) -> bool:
    """Un server di arrivo: proposta con i tasti, o ban automatico se scelto dallo staff e punteggio alto."""
    from core import rete_protezione as rete
    from core.rete_protezione_vista import crea_vista

    if await rete_repo.proposte_ricevute_oggi(target.id) >= TETTO_PROPOSTE_AL_GIORNO:
        return False
    impostazioni = await rete_repo.impostazioni(target.id)
    modo = modo_di_arrivo(punteggio=punteggio, il_server_vuole_automatico=impostazioni.ban_modo == "automatico")
    proposta_id = await rete_repo.crea_proposta(
        user_id, source_guild.id, target.id, CATEGORIA_RETE, punteggio, ",".join(codici)
    )
    if proposta_id is None:
        return False  # già proposto da questo server: niente doppioni
    if modo == "automatico":
        return await rete.applica_ban(bot, target, proposta_id, None) == "ok"
    motivo = discord.utils.escape_mentions(discord.utils.escape_markdown(reason))[:300]
    embed = discord.Embed(
        title=await testo_guild(target, "rete_ban_proposta_titolo"),
        description=(await testo_guild(
            target, "rete_ban_proposta_corpo", utente=f"<@{user_id}>", id=user_id,
            categoria=await testo_guild(target, f"rete_cat_{CATEGORIA_RETE}"),
        ))[:4096],
        color=discord.Color.orange(),
    )
    embed.add_field(
        name=await testo_guild(target, "rete_ban_affidabilita_titolo"),
        value=(await testo_guild(target, "rete_ban_affidabilita_corpo", punteggio=punteggio, motivo=motivo or "-"))[:1024],
        inline=False,
    )
    consegnato = await rete._manda_agli_owner(
        bot, target, impostazioni, embed=embed, view=await crea_vista(target, "ap", proposta_id, 0)
    )
    return bool(consegnato)


async def revoca_ban_propagati(bot: commands.Bot, source_guild_id: int, user_id: int) -> int:
    """
    L'appello è stato accolto: toglie il ban anche dai server in cui era
    arrivato da qui. Si tocca solo un ban che porta il motivo della rete:
    uno messo a mano dallo staff di quel server resta, e resta anche se un
    altro server della rete lo ha bannato lì e il suo ban è ancora in piedi.
    Un ban che Discord non lascia togliere resta nel registro e si ritenta
    alla prossima revoca. Restituisce in quanti server il ban è stato tolto.
    """
    chiave = (source_guild_id, user_id)
    episodio = _prendi_episodio(chiave)
    episodio.revocato = True  # una propagazione in corso si ferma al ban successivo
    tolti = 0
    chiusi: list[int] = []
    try:
        async with episodio.blocco:
            # Le proposte non ancora decise non devono più poter essere accettate.
            await rete_repo.chiudi_proposte_aperte(source_guild_id, user_id, None)
            for target_id in await global_ban_repo.active_propagations(source_guild_id, user_id):
                target = bot.get_guild(target_id)
                if target is None:
                    continue
                if await global_ban_repo.banned_by_other_source(target_id, user_id, source_guild_id):
                    chiusi.append(target_id)  # il nostro ban e' chiuso, quello dell'altra sorgente tiene
                    continue
                try:
                    ban = await target.fetch_ban(discord.Object(id=user_id))
                    if not (ban.reason or "").startswith(PREFISSO_MOTIVO):
                        chiusi.append(target_id)  # ban dello staff di quel server: non e' nostro
                        continue
                    await target.unban(
                        discord.Object(id=user_id), reason=await motivo_registro(target, "reg_global_ban_ban_globale_revocato_appello_accolto")
                    )
                    tolti += 1
                    chiusi.append(target_id)
                except discord.NotFound:
                    chiusi.append(target_id)  # già sbannato lì
                except discord.HTTPException:
                    logger.warning(
                        "Ban globale: impossibile togliere %s dal server %s, resta da ritentare.",
                        user_id, target_id,
                    )
                if PAUSA_TRA_I_BAN:
                    await asyncio.sleep(PAUSA_TRA_I_BAN)
            await global_ban_repo.mark_revoked(source_guild_id, user_id, chiusi)
    finally:
        _lascia_episodio(chiave, episodio)
    return tolti


class _ConfermaBanRete(BaseView):
    """Il «sei sicuro?» del ban sulla rete: solo chi ha lanciato il comando può confermare; nessuna azione prima del tasto."""

    def __init__(self, bot, utente_id: int, motivo: str, staff_id: int, etichetta_si: str, etichetta_no: str) -> None:
        super().__init__(timeout=120)
        self.bot, self.utente_id, self.motivo, self.staff_id = bot, utente_id, motivo, staff_id
        si = discord.ui.Button(label=etichetta_si, style=discord.ButtonStyle.danger)
        no = discord.ui.Button(label=etichetta_no, style=discord.ButtonStyle.secondary)
        si.callback, no.callback = self._si, self._no
        self.add_item(si)
        self.add_item(no)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.staff_id:
            return False
        return await super().interaction_check(interaction)

    async def _si(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        voluti = []
        for guild in list(self.bot.guilds):
            _, riceve = await _direzioni(self.bot, guild.id)
            if riceve:
                voluti.append(guild)
        esito = await ban_rete.conferma(self.bot, self.utente_id, self.motivo, voluti, salta=_staff_nel_server)
        chiave = "banrete_gia" if esito.gia_segnato else "banrete_fatto"
        await interaction.edit_original_response(
            content=await testo_per(interaction, chiave, numero=esito.numero, annunciati=esito.annunciati, id=self.utente_id), view=None,
        )

    async def _no(self, interaction: discord.Interaction) -> None:
        await interaction.response.edit_message(content=await testo_per(interaction, "banrete_annullato"), view=None)


class GlobalBanCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @comando_di_gruppo(
        "admin-sicurezza",
        nome="enable",
        descrizione="Aderisci alla rete di ban globali (propaga e ricevi).",
        sottogruppo=("globalban", "Rete di ban globali tra server."),
    )
    @app_commands.describe(
        invia="Propaga i ban della Spam Trap di questo server agli altri server della rete",
        ricevi="Applica qui i ban della Spam Trap degli altri server della rete",
    )
    @requires_module(MODULE_GLOBAL_BAN)
    async def enable(
        self, interaction: discord.Interaction, invia: bool = False, ricevi: bool = False
    ) -> None:
        if not invia and not ricevi:
            await interaction.response.send_message(
                await testo_per(interaction, "globalban_scegli_almeno_una_direzione_invia"),
                ephemeral=True,
            )
            return
        await global_ban_repo.set_direction(interaction.guild.id, send=invia, receive=ricevi)
        await db.set_module_active_for_guild(
            interaction.guild.id, MODULE_GLOBAL_BAN, True, changed_by=interaction.user.id
        )
        lingua = await lingua_interazione(interaction)
        cosa = []
        if invia:
            cosa.append(t("gban_invia", lingua))
        if ricevi:
            cosa.append(t("gban_ricevi", lingua))
        await interaction.response.send_message(
            t("gban_attivato", lingua, cosa=t("gban_e", lingua).join(cosa)), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-sicurezza",
        nome="disable",
        descrizione="Abbandona la rete di ban globali.",
        sottogruppo=("globalban", "Rete di ban globali tra server."),
    )
    async def disable(self, interaction: discord.Interaction) -> None:
        await db.set_module_active_for_guild(
            interaction.guild.id, MODULE_GLOBAL_BAN, False, changed_by=interaction.user.id
        )
        await interaction.response.send_message(await testo_per(interaction, "globalban_ban_globale_disattivato"), ephemeral=True)

    @comando_di_gruppo(
        "admin-sicurezza",
        nome="controlla",
        descrizione="Da quanti server della rete questo utente è stato bannato dalla Spam Trap.",
        sottogruppo=("globalban", "Rete di ban globali tra server."),
    )
    @app_commands.describe(utente="L'utente da controllare (anche se non è nel server)")
    @requires_module(MODULE_GLOBAL_BAN)
    async def controlla(self, interaction: discord.Interaction, utente: discord.User) -> None:
        if not await _aderisce(self.bot, interaction.guild.id):
            await interaction.response.send_message(
                await testo_per(interaction, "globalban_solo_server_che_partecipano_alla"),
                ephemeral=True,
            )
            return
        server, primo, ultimo = await global_ban_repo.network_summary(utente.id)
        if server == 0:
            testo = await testo_per(interaction, "gban_rete_nessuno", mention=utente.mention)
        else:
            testo = await testo_per(
                interaction, "gban_rete_conteggio", mention=utente.mention, server=server,
                primo=discord.utils.format_dt(primo, "d"), ultimo=discord.utils.format_dt(ultimo, "d"),
            )
        await interaction.response.send_message(
            testo, ephemeral=True, allowed_mentions=discord.AllowedMentions.none()
        )

    @comando_di_gruppo(
        "admin-sicurezza",
        nome="status",
        descrizione="Mostra lo stato e la storia recente del ban globale.",
        sottogruppo=("globalban", "Rete di ban globali tra server."),
    )
    @requires_module(MODULE_GLOBAL_BAN)
    async def status(self, interaction: discord.Interaction) -> None:
        attivo = await db.is_module_active_for_guild(interaction.guild.id, MODULE_GLOBAL_BAN)
        invia, ricevi = await global_ban_repo.get_direction(interaction.guild.id)
        outgoing = await global_ban_repo.get_recent_outgoing(interaction.guild.id, limit=5)
        incoming = await global_ban_repo.get_recent_incoming(interaction.guild.id, limit=5)

        embed = discord.Embed(
            title=await testo_per(interaction, "globalban_ban_globale_stato"),
            description=(
                await testo_per(interaction, "globalban_attivo_invia_miei_ban_ricevo", v1=(await testo_per(interaction, "mar_si")) if attivo else (await testo_per(interaction, "mar_no")), v2=(await testo_per(interaction, "mar_si")) if invia else (await testo_per(interaction, "mar_no")), v3=(await testo_per(interaction, "mar_si")) if ricevi else (await testo_per(interaction, "mar_no")))
            ),
            color=discord.Color.blue() if attivo else discord.Color.dark_gray(),
        )
        embed.add_field(
            name=await testo_per(interaction, "globalban_ban_propagati_da_qui"),
            value="\n".join(
                f"<@{e.user_id}> → server {e.target_guild_id}" for e in outgoing
            ) or "Nessuno.",
            inline=False,
        )
        embed.add_field(
            name=await testo_per(interaction, "globalban_ban_ricevuti_da_altri_server"),
            value="\n".join(
                f"<@{e.user_id}> ← server {e.source_guild_id}" for e in incoming
            ) or "Nessuno.",
            inline=False,
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @comando_di_gruppo(
        "owner",
        nome="ban-rete",
        descrizione="Ban di rete (con conferma)",
        sottogruppo=("system", "Codice, annunci, statistiche"),
    )
    @app_commands.describe(utente="Chi bannare dalla rete", motivo="Motivo (max 200 caratteri)", codice="2FA")
    async def ban_rete_cmd(
        self, interaction: discord.Interaction, utente: discord.User, motivo: app_commands.Range[str, 5, 200], codice: CodiceTotp | None = None
    ) -> None:
        """Solo lo staff iYokai (D190 §8): chiede conferma, poi segna a vita e annuncia nei server della rete che lo vogliono."""
        if interaction.user.id != config_bot.OWNER_ID:
            await interaction.response.send_message(await testo_per(interaction, "owner_solo_proprietario"), ephemeral=True)
            return
        if not await owner_totp.richiedi(interaction, codice):
            return
        if utente.bot or utente.id == config_bot.OWNER_ID:
            await interaction.response.send_message(await testo_per(interaction, "banrete_non_possibile"), ephemeral=True)
            return
        vista = _ConfermaBanRete(self.bot, utente.id, motivo, interaction.user.id, await testo_per(interaction, "banrete_conferma"),
                                 await testo_per(interaction, "banrete_annulla"))
        await interaction.response.send_message(
            await testo_per(interaction, "banrete_domanda", id=utente.id, motivo=discord.utils.escape_mentions(motivo)),
            view=vista, ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "owner",
        nome="ban-ac",
        descrizione="Ban dai tornei con l'anticheat",
        sottogruppo=("system", "Codice, annunci, statistiche"),
    )
    @app_commands.describe(utente="Chi", motivo="Motivo (vuoto = stato)", togli="Togli il ban", fiducia="Può sbannare", codice="2FA")
    async def ban_ac_cmd(
        self, interaction: discord.Interaction, utente: discord.User, motivo: app_commands.Range[str, 5, 200] | None = None,
        togli: bool = False, fiducia: bool | None = None, codice: CodiceTotp | None = None,
    ) -> None:
        """D232: con `motivo` banna la persona e i suoi PC da tutti i tornei con l'anticheat, con `togli` la sblocca, se no mostra lo storico.
        D233: con `fiducia` le dà o le toglie il permesso di togliere i ban in tutti i server."""
        if interaction.user.id != config_bot.OWNER_ID:
            await interaction.response.send_message(await testo_per(interaction, "owner_solo_proprietario"), ephemeral=True)
            return
        if not await owner_totp.richiedi(interaction, codice):
            return
        if utente.bot or utente.id == config_bot.OWNER_ID:
            await interaction.response.send_message(await testo_per(interaction, "banrete_non_possibile"), ephemeral=True)
            return
        if fiducia is not None:
            await (ac_ban_repo.aggiungi_fidato(utente.id, interaction.user.id) if fiducia else ac_ban_repo.togli_fidato(utente.id))
            testo = await self._fidati_ac(interaction)
        elif togli:
            tolti = await ac_ban.sblocca(utente.id, interaction.user.id)
            testo = await testo_per(interaction, "acban_tolto", id=", ".join(f"`{u}`" for u in tolti)) if tolti else \
                await testo_per(interaction, "acban_non_bannato", id=utente.id)
        elif motivo:
            await ac_ban.banna(utente.id, motivo, interaction.user.id)
            testo = await testo_per(interaction, "acban_fatto", id=utente.id, pezzi=await self._pezzi_ac(interaction, utente.id))
        else:
            testo = await self._stato_ac(interaction, utente.id)
        await interaction.response.send_message(testo[:2000], ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    @staticmethod
    async def _pezzi_ac(interaction: discord.Interaction, utente_id: int) -> str:
        return ", ".join([await testo_per(interaction, f"ac_ban_pezzo_{p}") for p in await ac_ban_repo.tipi_di_pezzi(utente_id)]) or "-"

    @staticmethod
    async def _fidati_ac(interaction: discord.Interaction) -> str:
        fidati = [f"<@{u}> (`{u}`)" for u in await ac_ban_repo.fidati()]
        return await testo_per(interaction, "acban_fidati", elenco=", ".join(fidati) or "-")

    async def _stato_ac(self, interaction: discord.Interaction, utente_id: int) -> str:
        """Il ban di adesso e gli ultimi eventi, con l'account collegato se c'è. Mai l'indirizzo IP."""
        ban = await ac_ban_repo.attivo(utente_id)
        if ban is None:
            righe = [await testo_per(interaction, "acban_non_bannato", id=utente_id)]
        else:
            righe = [await testo_per(interaction, "acban_stato", id=utente_id, data=discord.utils.format_dt(ban["creato_il"], "d"),
                                     motivo=discord.utils.escape_markdown(ban["motivo"])), await self._pezzi_ac(interaction, utente_id)]
        for e in await ac_ban_repo.eventi(utente_id):
            altro = e["dettaglio"].get("con") or e["dettaglio"].get("collegato_a") or e["dettaglio"].get("da")
            server = e["dettaglio"].get("server")
            pezzi = ", ".join([await testo_per(interaction, f"ac_ban_pezzo_{p}") for p in e["dettaglio"].get("pezzi", [])])
            righe.append(" · ".join(x for x in (discord.utils.format_dt(e["creato"], "f"), await testo_per(interaction, f"acban_evento_{e['azione']}"),
                                                f"`{server}`" if server else "", f"<@{altro}> (`{altro}`)" if altro else "", pezzi) if x))
        return "\n".join([*righe, await self._fidati_ac(interaction)])


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_GLOBAL_BAN,
            display_name="Ban Globale",
            category="security",
            description="Propaga i ban della Spam Trap verso ogni server aderente alla rete.",
            premium_capable=True,
        )
    )
    await bot.add_cog(GlobalBanCog(bot))
