"""
core/altre_impostazioni_servizio.py
===================================
I punti unici (D16) di alcune scelte dei comandi di giochi, economia, messaggi automatici, AI, AutoMod, avvisi dei feed e NSFW: pacchetti delle carte,
canale del telefono, eventi casuali, citazioni e link corti, risposte globali, eventi della voce AI, azioni di un filtro AutoMod, testo di un avviso,
istanza NSFW. Li usano i comandi e la pagina «Altre impostazioni» del sito. Errori: `ErroreTesto` con la chiave del testo.
Funzioni coperte: SPEC §24.15 (WP1, #91)
Dipende da: i repository e i servizi delle rispettive aree
"""

from __future__ import annotations

import discord

from core import carte_logic as cl
from core import nsfw_servizio, automod_regole_service as regole_service
from core.alert_options_logic import leggi_id_avviso
from core.i18n import ErroreTesto
from core.invite_tracker import invite_tracker
from core.repositories.inviti_extra_repo import TroppeEtichette, inviti_extra_repo
from core.repositories.alert_gestione_repo import alert_gestione_repo
from core.repositories.ai_voce_repo import ai_voce_repo
from core.repositories.automod_advanced_repo import automod_advanced_repo
from core.repositories.autorisposte_globali_repo import autorisposte_globali_repo
from core.repositories.fun_impostazioni_repo import fun_impostazioni_repo
from core.repositories.messaggi_auto_repo import messaggi_auto_repo
from core.repositories.mondo_repo import mondo_repo
from core.repositories.telefono_repo import telefono_repo
from core.repositories.web_repo import web_repo
from core.voce_eventi_logic import EVENTI

from core import automod_advanced_logic as _aal

FILTRI = tuple(sorted(v for k, v in vars(_aal).items() if k.startswith("VIOLATION_") and isinstance(v, str)))
AZIONI_FILTRO = ("delete", "warn", "mute", "kick", "ban")


async def imposta_pacchetti_carte(
    guild_id: int, *, base: bool | None = None, nerd: bool | None = None, gamer: bool | None = None, adulti: bool | None = None,
) -> tuple[str, bool]:
    """Accende o spegne i pacchetti delle carte (None non cambia); ne deve restare uno. Ritorna i pacchetti e il permesso adulti."""
    testo, _ = await fun_impostazioni_repo.carte(guild_id)
    accesi = set(cl.pacchetti_dal_testo(testo))
    for nome, valore in (("base", base), ("nerd", nerd), ("gamer", gamer)):
        if valore is True:
            accesi.add(nome)
        elif valore is False:
            accesi.discard(nome)
    if not accesi:
        raise ErroreTesto("carte_serve_uno")
    nuovo = ",".join(p for p in cl.PACCHETTI if p in accesi)
    return await fun_impostazioni_repo.imposta_carte(guild_id, nuovo, adulti)


async def imposta_canale_telefono(guild: discord.Guild, canale_id: int) -> discord.TextChannel:
    """Il canale del telefono: di questo server, e il bot deve vedere, scrivere e gestire i webhook."""
    canale = guild.get_channel(canale_id)
    if not isinstance(canale, discord.TextChannel):
        raise ErroreTesto("telefono_permessi")
    permessi = canale.permissions_for(guild.me)
    if not (permessi.view_channel and permessi.send_messages and permessi.manage_webhooks):
        raise ErroreTesto("telefono_permessi")
    await telefono_repo.imposta_canale(guild.id, canale.id)
    return canale


async def imposta_eventi_casuali(guild: discord.Guild, canale_id: int, attivi: bool) -> None:
    """Eventi casuali dell'economia in un canale; per accenderli il bot deve poterci scrivere."""
    canale = guild.get_channel(canale_id)
    if not isinstance(canale, discord.TextChannel):
        raise ErroreTesto("neg_canale_no")
    if attivi and not canale.permissions_for(guild.me).send_messages:
        raise ErroreTesto("neg_canale_no")
    await mondo_repo.imposta_eventi(guild.id, canale.id, attivi)


async def imposta_messaggi_automatici(guild_id: int, *, citazioni: bool | None = None, accorcia: bool | None = None) -> None:
    """Citazioni dei link ai messaggi e accorciatore di link (None non cambia)."""
    if citazioni is not None:
        await messaggi_auto_repo.imposta_citazioni(guild_id, citazioni)
    if accorcia is not None:
        await web_repo.imposta_accorcia(guild_id, accorcia)


async def imposta_risposte_globali(guild_id: int, accese: bool) -> None:
    """Il bot usa anche le risposte automatiche comuni a tutti i server (la cache si rinnova da sola entro pochi secondi)."""
    await autorisposte_globali_repo.imposta_spente(guild_id, not accese)


async def imposta_evento_voce(guild_id: int, evento: str, acceso: bool) -> None:
    """Accende o spegne un evento dei saluti della voce AI."""
    if evento not in EVENTI:
        raise ErroreTesto("pw_rmenu_non_valido")
    if evento == "annunci" and not acceso:  # D203: solo un server con piano a pagamento spegne gli annunci dei brani
        from core.music_annuncio import server_puo_saltare

        if not await server_puo_saltare(guild_id):
            raise ErroreTesto("voce_annunci_serve_piano")
    await ai_voce_repo.imposta_evento(guild_id, evento, acceso)


async def imposta_azioni_del_filtro(guild_id: int, chiave: str, azioni: tuple[str, ...], autore_id: int | None) -> None:
    """Le azioni di un filtro AutoMod (delete, warn, mute, kick, ban); il timeout è quello scelto per il server."""
    if chiave not in FILTRI or any(a not in AZIONI_FILTRO for a in azioni):
        raise ErroreTesto("pw_rmenu_non_valido")
    impostazioni = await automod_advanced_repo.get_settings(guild_id)
    await regole_service.imposta_azioni_filtro(guild_id, chiave, tuple(azioni), impostazioni.mute_duration_seconds, autore_id)


async def imposta_testo_avviso(guild_id: int, id_avviso: str, testo: str, quale: str = "inizio") -> tuple[str, int]:
    """Il testo di un avviso del server («inizio» o «fine»). Ritorna sigla e numero."""
    letto = leggi_id_avviso(id_avviso)
    if letto is None:
        raise ErroreTesto("feedalerts_formato_id_non_valido_usa_2")
    if not await alert_gestione_repo.esiste(letto[0], letto[1], guild_id):
        raise ErroreTesto("feedalerts_nessuna_sottoscrizione_trovata_con_quest")
    if quale not in ("inizio", "fine") or not await alert_gestione_repo.imposta_modello(letto[0], letto[1], guild_id, quale, testo):
        raise ErroreTesto("alertgest_nessun_modello_di_fine")
    return letto


async def imposta_istanza_nsfw(guild_id: int, attivo: bool, conferma: bool, da: int) -> None:
    """Accende o spegne l'istanza NSFW. Per accenderla serve la conferma delle regole sui contenuti per adulti."""
    if attivo and not conferma:
        raise ErroreTesto("nsfw_ricerca_avviso_attiva")
    await nsfw_servizio.imposta_attivo(guild_id, attivo, da)


def motivo_ruolo_invito(guild: discord.Guild, utente: discord.Member, ruolo: discord.Role) -> str | None:
    """Chiave del testo se il ruolo non si può legare a un invito, None se va bene. Chi configura non può dare un ruolo più alto del suo (salvo il proprietario)."""
    if ruolo.is_default() or ruolo.managed:
        return "invites_ruolo_non_valido"
    if not guild.me.guild_permissions.manage_roles or ruolo.position >= guild.me.top_role.position:
        return "invites_ruolo_troppo_alto_per_il_bot"
    if utente.id != guild.owner_id and ruolo.position >= getattr(utente.top_role, "position", 0):
        return "invites_ruolo_troppo_alto_per_te"
    return None


async def imposta_etichetta_invito(guild: discord.Guild, utente: discord.Member, codice: str, testo: str, ruolo: discord.Role | None) -> str:
    """Nome (e ruolo) di un codice invito del server. Ritorna il codice pulito."""
    codice = codice.rsplit("/", 1)[-1].strip()
    if codice not in (invite_tracker.codici(guild.id) or set()):
        try:
            inviti = await guild.invites()
        except (discord.Forbidden, discord.HTTPException):
            inviti = None
        if inviti is None or codice not in {i.code for i in inviti}:
            raise ErroreTesto("invites_codice_sconosciuto")
    if ruolo is not None:
        chiave = motivo_ruolo_invito(guild, utente, ruolo)
        if chiave:
            raise ErroreTesto(chiave)
    try:
        await inviti_extra_repo.imposta_etichetta(guild.id, codice, testo, ruolo.id if ruolo else None)
    except TroppeEtichette:
        raise ErroreTesto("invites_troppe_etichette") from None
    return codice
