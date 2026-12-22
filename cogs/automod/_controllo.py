"""
cogs/automod/_controllo.py
==========================
L'ascolto dei messaggi, anche modificati (AMD-021), e l'applicazione delle regole. Una modifica non conta come messaggio in più, e
un messaggio modificato più volte vale un solo richiamo per violazione. I file trappola valgono anche per lo staff (D222).
Funzioni coperte: SPEC §6 (AMD-008, 014, 021, 068, 069, 072), D35, D63
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import discord
from discord.ext import commands

from cogs.automod._comune import (
    logger, MODULE_AUTOMOD, _AZIONI_CHE_AVVISANO, _VIOLAZIONI_PHISHING, _VIOLAZIONI_LINK, MODIFICA_RECENTE_S,
    is_member_exempt, _adesso, termometro, canali_fermi, _ETICHETTA_CALORE, _quiete_soglia_canale, _esegui_regola,
    _registra_caso_extra, _log_violation,
)
from cogs.automod._segnali import _testo_embed, _modifica_da_controllare, _invito_per_adulti, build_message_signals
from core import (
    bot_roles, automod_contesto as contesto_regole, automod_regole_service as regole_service,
    automod_liste_service as liste_service, automod_contatori as contatori, automod_emergenza as emergenza_logic,
    automod_avviso, automod_file_service as file_service, automod_calore_logic as calore_logic,
)
from core.automod_advanced_logic import (
    VIOLATION_LINK_PERICOLOSI, VIOLATION_INVITI_ADULTI, VIOLATION_FILE_PERICOLOSI, AZIONI_DI_PARTENZA,
    AZIONI_DI_PARTENZA_GENERALI, evaluate_message_violations,
)
from core.automod_azioni import registra_messaggio
from core.automod_file_logic import nomi_dai_link
from core.automod_innesco_logic import innesco_scatta, parametri_soglia_canale
from core.automod_link_fonti import testo_dei_link
from core.automod_odio_azioni import controlla_sospetta
from core.automod_parole_opzioni import VIOLATION_PAROLE_VIETATE, filtro_sospette, trova_nel_testo
from core.automod_rate_tracker import rate_tracker
from core.automod_regole_logic import azioni_dai_nomi_vecchi, condizioni_ok
from core.database import db
from core.phishing_azione_logic import aggiungi_extra
from core.phishing_list_fetcher import lista_phishing
from core.phishing_logic import codici_invito
from core.repositories.automod_advanced_repo import automod_advanced_repo


@dataclass
class _Controllo:
    """Un messaggio sotto controllo e ciò che serve a giudicarlo."""

    message: discord.Message
    modificato: bool
    solo_embed: bool
    settings: Any
    regole: Any
    esente: bool
    ultimo_nel_canale: float | None  # quando è arrivato il messaggio di prima nel canale (AMD-069)
    frammenti: list[int] = field(default_factory=list)  # i messaggi brevi che insieme formavano la parola vietata
    file_trovati: list = field(default_factory=list)  # (nome, motivo) dei file trappola


def _regola_vale(regola, esente: bool, contesto) -> bool:
    # Il file trappola vale anche per staff e canali esenti (D63: l'account staff rubato è il caso tipico),
    # finché il server non ha scritto la sua regola per questo filtro.
    if regola.chiave == VIOLATION_FILE_PERICOLOSI and regola.id is None:
        esente = False
    return regola.attiva and not (esente and regola.condizioni.esenzioni_globali) and condizioni_ok(regola.condizioni, contesto)


def _porta_file(message: discord.Message) -> bool:
    return bool(file_service.allegati_del_messaggio(message)) or bool(
        nomi_dai_link(f"{message.content or ''}\n{testo_dei_link(message)}")
    )


def _nome_personale(regola) -> str | None:
    """Il nome scelto dallo staff, solo per le regole personali."""
    return regola.nome if regola.tipo == "personale" else None


async def _link_pericolosi(message: discord.Message, segnali, config) -> bool:
    """AMD-030: True se un link del messaggio (o dell'embed) è pericoloso per controllo_link; con livello 2 anche se sospetto."""
    from core import controllo_link

    testo = "\n".join(p for p in (segnali.content, segnali.testo_embed, segnali.testo_link) if p)
    try:
        esito = await controllo_link.primo_pericoloso(
            testo, anche_sospetti=config.link_pericolosi >= 2, consentiti=tuple(config.anti_link.whitelist)
        )
    except Exception:  # noqa: BLE001  # un guasto del controllo non deve fermare l'AutoMod
        logger.warning("Controllo dei link non riuscito (server %s).", message.guild.id)
        return False
    return esito is not None


async def _cancella_frammenti(message: discord.Message, frammenti: list[int]) -> None:
    """Cancella i messaggi brevi di prima che formavano la parola vietata (AMD-014)."""
    for messaggio_id in frammenti:
        try:
            await bot_roles.cancella_messaggio(message.channel.get_partial_message(messaggio_id))
        except (discord.NotFound, discord.Forbidden):
            pass  # gia' cancellato o permesso tolto: il log dice gia' cosa e' successo


class ControlloMessaggi:
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        """
        Motore dei filtri avanzati (SPEC.md §6.3-§6.10): a differenza
        di §6.1/§6.2 (regole native, valutate da Discord stesso prima
        che il bot veda il messaggio), questi filtri esistono solo
        qui — un messaggio bloccato da una regola nativa non arriva
        comunque mai a on_message, quindi non c'è doppia valutazione.
        """
        await self._controlla(message, modificato=False)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        """
        AMD-021: chi modifica un messaggio per far passare ciò che era
        bloccato viene controllato di nuovo. Se il testo è uguale ma sono
        arrivati embed nuovi (l'anteprima di un link arriva così), si
        controllano solo gli embed (AMD-019).
        """
        if before.content != after.content:
            await self._controlla(after, modificato=True)
        elif (nuovi := _testo_embed(getattr(after, "embeds", None))) and nuovi != _testo_embed(
            getattr(before, "embeds", None)
        ):
            await self._controlla(after, modificato=True, solo_embed=True)

    @commands.Cog.listener()
    async def on_raw_message_edit(self, payload: discord.RawMessageUpdateEvent) -> None:
        """
        AMD-021 anche per i messaggi usciti dalla cache (discord.py chiama `on_message_edit` solo per quelli in cache,
        che qui si saltano). Senza il testo di prima: se la modifica è recente si ricontrolla tutto, se no solo gli embed.
        """
        if payload.cached_message is not None:
            return
        message = payload.message
        if message.guild is None:
            return
        quando = message.edited_at
        solo_embed = quando is None or (discord.utils.utcnow() - quando).total_seconds() > MODIFICA_RECENTE_S
        if solo_embed and not message.embeds:
            return
        if _modifica_da_controllare(message.guild.id, message.author.id):
            await self._controlla(message, modificato=True, solo_embed=solo_embed)

    async def _parola_vietata(self, message: discord.Message, testo: str, modificato: bool) -> list[int] | None:
        """
        AMD-014: None se non c'e' parola vietata. Altrimenti gli id dei
        messaggi brevi di prima che insieme a questo la formano ([] se basta
        questo messaggio). I messaggi modificati non entrano nella serie.
        """
        chiave = (message.guild.id, message.channel.id, message.author.id)
        if await trova_nel_testo(message.guild.id, testo, db) is not None:
            self._brevi.svuota(chiave)
            return []
        if modificato:
            return None
        serie = self._brevi.aggiungi(chiave, time.monotonic(), message.id, testo)
        if len(serie) < 2 or await trova_nel_testo(message.guild.id, "\n".join(t for _, t in serie), db) is None:
            return None
        self._brevi.svuota(chiave)
        return [m for m, _ in serie[:-1]]

    async def _personali_scattate(self, message: discord.Message, regole: tuple, testo: str, modificato: bool) -> tuple[str, ...]:
        """Le chiavi delle regole personali (evento messaggio o modifica) il cui innesco scatta su questo testo."""
        candidate = [
            r for r in regole
            if r.tipo == "personale" and r.attiva and r.innesco and (r.evento == "messaggio" or (r.evento == "modifica" and modificato))
        ]
        if not candidate:
            return ()
        liste = await liste_service.voci_per_regole(message.guild.id)
        return tuple(r.chiave for r in candidate if self._innesco_messaggio(r, message, testo, liste, modificato))

    @staticmethod
    def _innesco_messaggio(regola, message: discord.Message, testo: str, liste: dict, modificato: bool) -> bool:
        """Il testo fa scattare l'innesco; la soglia per canale (AMD-008) conta i messaggi di tutti, bot esclusi,
        e dopo uno scatto resta quieta per i secondi della soglia."""
        if regola.innesco.get("tipo") != "soglia_canale":
            return innesco_scatta(regola.innesco, testo, liste)
        if modificato or message.author.bot or isinstance(getattr(message, "webhook_id", None), int):
            return False
        numero, secondi = parametri_soglia_canale(regola.innesco)
        categoria = f"canale:{regola.chiave}"
        conta = rate_tracker.record_and_count(message.guild.id, message.channel.id, categoria, datetime.now(timezone.utc), secondi)
        if conta < numero:
            return False
        rate_tracker.forget(message.guild.id, message.channel.id, (categoria,))  # lo scatto vale una volta, poi si riparte
        chiave, adesso = (message.guild.id, message.channel.id, regola.chiave), _adesso()
        fine_quiete = _quiete_soglia_canale.get(chiave)
        if fine_quiete is not None and adesso < fine_quiete:
            return False  # niente scatti a raffica: dopo uno scatto il canale resta quieto per la finestra
        _quiete_soglia_canale.set(chiave, adesso + secondi)
        return True

    async def _scalda(self, message: discord.Message, regola, settings, modificato: bool, ultimo: float | None) -> None:
        """AMD-068/069/072: la regola dà punti di calore; alla soglia scattano le azioni del server e il calore riparte."""
        c = settings.config.calore
        if not c.attivo or modificato or regola.calore <= 0 or not isinstance(message.author, discord.Member):
            return
        adesso = _adesso()
        totale = termometro.aggiungi(message.guild.id, message.author.id, calore_logic.punti(regola.calore, c, ultimo, adesso),
                                     adesso, c.calo_per_minuto)
        if totale < c.soglia:
            return
        termometro.azzera(message.guild.id, message.author.id)
        await _esegui_regola(message, "calore", calore_logic.azioni_calore(c), etichetta=_ETICHETTA_CALORE,
                             canale_log_id=settings.log_channel_id)

    async def _controlla_soglia(self, message: discord.Message, violazione: str, regola, modificato: bool) -> tuple[str, ...]:
        """AMD-058/059/060: se l'utente ha raggiunto una soglia del contatore, scattano le sue azioni e il contatore riparte."""
        soglia = await contatori.soglia_scattata(message.guild.id, message.author.id, regola.contatore)
        if soglia is None:
            return ()
        if not await contatori.consuma(message.guild.id, message.author.id, regola.contatore):
            return ()  # un altro messaggio arrivato insieme ha già consumato il contatore: la soglia scatta una volta
        return await _esegui_regola(message, violazione, soglia.azioni, modificato, regola.contatore.nome,
                                    regola.nome if regola.tipo == "personale" else None)

    def _e_nostro(self, user_id: int) -> bool:
        return bot_roles.e_un_nostro_bot(user_id, self.bot) if self.bot is not None else False

    async def _controlla(self, message: discord.Message, modificato: bool, solo_embed: bool = False) -> None:
        """Il giro su un messaggio: chi si controlla, quali filtri scattano, quali azioni partono."""
        c = await self._prepara_controllo(message, modificato, solo_embed)
        if c is None:
            return
        violazioni = await self._violazioni(c)
        if not violazioni:
            return
        await self._applica_regole(c, violazioni, await self._contesto_regole(c))

    async def _prepara_controllo(self, message: discord.Message, modificato: bool, solo_embed: bool) -> _Controllo | None:
        """Regole, impostazioni ed esenzioni per questo messaggio; None se non c'è niente da giudicare."""
        if message.guild is None or self._e_nostro(message.author.id):
            return None  # il bot, Mod e i suoi worker non si giudicano mai
        da_webhook = isinstance(getattr(message, "webhook_id", None), int)
        if not isinstance(message.author, discord.Member) and not da_webhook:
            return None  # un utente fuori dal server: niente da giudicare (i webhook sì, AMD-040)
        if not await db.is_module_active_for_guild(message.guild.id, MODULE_AUTOMOD):
            return None

        regole = await regole_service.regole_del_server(message.guild.id)
        if (message.author.bot or da_webhook) and not contesto_regole.serve_chi_non_e_persona(regole):
            return None
        if not modificato and any(a.t == "cancella_ultimi" for r in regole for a in r.azioni):
            registra_messaggio(message.guild.id, message.author.id, message.channel.id, message.id)

        settings = await automod_advanced_repo.get_settings(message.guild.id)
        ultimo_nel_canale = None
        if settings.config.calore.attivo and not modificato:
            ultimo_nel_canale = canali_fermi.segna(message.guild.id, message.channel.id, _adesso())
        esente = is_member_exempt(message.author, settings, message.channel.id)
        porta_file = settings.config.file_pericolosi and _porta_file(message)
        if esente and not porta_file and all(r.condizioni.esenzioni_globali for r in regole):
            return None
        if solo_embed and not settings.config.controlla_embed:
            return None
        return _Controllo(message, modificato, solo_embed, settings, regole, esente, ultimo_nel_canale)

    async def _violazioni(self, c: _Controllo) -> tuple[str, ...]:
        """I filtri scattati, nell'ordine in cui valgono. Vuoto anche quando il caso è passato all'AI (D35)."""
        message, config = c.message, c.settings.config
        nuovo_testo = not c.modificato and not c.solo_embed
        emergenza_config = await emergenza_logic.leggi_config(message.guild.id)
        if nuovo_testo and not c.esente:
            await emergenza_logic.dopo_messaggio(message, emergenza_config)  # AMD-057
        segnali = build_message_signals(message, config, conta_nel_tempo=not c.modificato, solo_embed=c.solo_embed)
        trappole = await self._violazioni_file(c, segnali)
        violazioni = await self._violazioni_link_e_testo(c, segnali)
        if not c.solo_embed:
            parole = await self._violazioni_parole(c, segnali.content)
            if parole is None:
                violazioni, parole = (), ()  # il testo lo giudica l'AI; il file trappola si toglie subito
                if not trappole:
                    return ()
            personali = await self._personali_scattate(message, c.regole, segnali.content, c.modificato)  # AMD-011/012/016/025
            violazioni = (*parole, *violazioni, *personali)
        violazioni = (*trappole, *violazioni)
        if violazioni and nuovo_testo:
            await emergenza_logic.dopo_violazione(message, emergenza_config, c.esente)  # AMD-071
        return violazioni

    async def _violazioni_file(self, c: _Controllo, segnali) -> tuple[str, ...]:
        """B3: i file trappola. Un messaggio modificato non cambia gli allegati: si guardano solo i nomi e i link."""
        if c.solo_embed or not c.settings.config.file_pericolosi:
            return ()
        esito = await file_service.analizza(c.message, segnali.testo_link, scarica=not c.modificato)
        c.file_trovati = esito.pericolosi
        if esito.non_analizzati:
            await file_service.segnala_non_analizzati(c.message, esito.non_analizzati, c.settings.log_channel_id)
        return (VIOLATION_FILE_PERICOLOSI,) if esito.pericolosi else ()

    async def _violazioni_link_e_testo(self, c: _Controllo, segnali) -> tuple[str, ...]:
        """I filtri generali e quelli sui link: phishing, inviti a server per adulti, link pericolosi."""
        message, config = c.message, c.settings.config
        if config.anti_phishing_enabled or config.link_pericolosi:
            lista_phishing.aggiorna_se_serve()
        violazioni = evaluate_message_violations(segnali, config, lista_phishing.domini)
        if c.solo_embed:
            # Il testo è già stato controllato: dagli embed contano solo i link.
            violazioni = tuple(v for v in violazioni if v in _VIOLAZIONI_LINK)
        elif config.phishing_inviti_adulti and self.bot is not None:
            for codice in codici_invito(f"{message.content}\n{segnali.testo_link}"):
                if await _invito_per_adulti(self.bot, codice, message.guild.id):
                    violazioni = (*violazioni, VIOLATION_INVITI_ADULTI)
                    break
        if config.link_pericolosi and await _link_pericolosi(message, segnali, config):  # AMD-030
            violazioni = (*violazioni, VIOLATION_LINK_PERICOLOSI)
        return violazioni

    async def _violazioni_parole(self, c: _Controllo, testo: str) -> tuple[str, ...] | None:
        """Parole vietate (AMD-014). None se una parola sospetta è passata al giudizio dell'AI: il giro finisce lì."""
        message = c.message
        trovata = await self._parola_vietata(message, testo, c.modificato)
        if trovata is not None:
            c.frammenti = trovata
            return (VIOLATION_PAROLE_VIETATE,)
        if not c.esente and not message.author.bot and isinstance(message.author, discord.Member):
            # D35: parola sospetta (anche cognome) da sola: la giudica l'AI. Esenti, bot e webhook mai, come prima.
            sospette, _ = await filtro_sospette(message.guild.id, db)
            if await controlla_sospetta(message, testo, sospette, db):
                return None
        return ()

    async def _contesto_regole(self, c: _Controllo):
        """Ciò che le condizioni delle regole guardano: chi scrive, dove, quando, che livello ha."""
        livello = None
        if contesto_regole.serve_il_livello(c.regole):
            livello = await regole_service.livello_di(c.message.guild.id, c.message.author.id)
        applicazione = getattr(self.bot, "application_id", None)
        return contesto_regole.contesto_da_messaggio(
            c.message, nostro_bot=self._e_nostro,
            id_applicazione=applicazione if isinstance(applicazione, int) else None, livello=livello,
        )

    async def _applica_regole(self, c: _Controllo, violazioni: tuple[str, ...], contesto) -> None:
        """Una violazione alla volta; quando il messaggio è cancellato le altre si elencano soltanto."""
        motivi: list[tuple[str, str | None]] = []  # #116: le regole non rispettate, per l'avviso all'utente
        cancellato = False
        avvisato = False
        for indice, violazione in enumerate(violazioni):
            regola = await regole_service.regola_effettiva(c.message.guild.id, violazione)
            if not _regola_vale(regola, c.esente, contesto):
                continue
            motivi.append((violazione, _nome_personale(regola)))
            eseguite = await self._applica_regola(c, violazione, regola)
            avvisato = avvisato or any(a in eseguite for a in _AZIONI_CHE_AVVISANO)
            if "delete" in eseguite:
                cancellato = True
                for dopo in violazioni[indice + 1:]:
                    altra = await regole_service.regola_effettiva(c.message.guild.id, dopo)
                    if _regola_vale(altra, c.esente, contesto):
                        motivi.append((dopo, _nome_personale(altra)))
                break
        if cancellato and not avvisato:
            await automod_avviso.avvisa(c.message, motivi, db)

    async def _applica_regola(self, c: _Controllo, violazione: str, regola) -> tuple[str, ...]:
        """Le azioni di una regola e ciò che ne segue: log, caso, calore, contatore. Torna le azioni riuscite."""
        message, durata_mute = c.message, c.settings.mute_duration_seconds
        azioni = regola.azioni if regola.id is not None else azioni_dai_nomi_vecchi(
            AZIONI_DI_PARTENZA.get(violazione, AZIONI_DI_PARTENZA_GENERALI), durata_mute
        )
        extra = c.settings.config.phishing_azione_extra if violazione in _VIOLAZIONI_PHISHING else ""
        con_extra = aggiungi_extra(azioni, extra, durata_mute)  # SIC-041
        eseguite = await _esegui_regola(
            message, violazione, con_extra, modificato=c.modificato, contatore=regola.contatore.nome if regola.contatore else None,
            etichetta=_nome_personale(regola), canale_log_id=c.settings.log_channel_id,
        )
        await _log_violation(message, violazione, eseguite, c.settings, regola, c.file_trovati)
        if len(con_extra) > len(azioni) and ("mute" if extra == "timeout" else extra) in eseguite:
            await _registra_caso_extra(message, extra, durata_mute)
        await self._scalda(message, regola, c.settings, c.modificato, c.ultimo_nel_canale)
        if regola.contatore and regola.contatore.soglie and isinstance(message.author, discord.Member):
            if "delete" in await self._controlla_soglia(message, violazione, regola, c.modificato):
                eseguite = (*eseguite, "delete")
        if violazione == VIOLATION_PAROLE_VIETATE:
            if "delete" in eseguite:
                await _cancella_frammenti(message, c.frammenti)
            if self.bot is not None:
                self.bot.dispatch("automod_parole_vietate", message)  # la scala la conta escalation.py
        return eseguite
