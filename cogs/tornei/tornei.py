"""
cogs/tornei/tornei.py
=====================
I tornei con iYokai AC (D164, D16): `/torneo` (elenco, iscriviti, ritirati, consenso, revoca, dati, cancella) per i giocatori e
`/admin-torneo` (crea, apri, chiudi, elenco, spazio, impostazioni, match crea|inizia|fine|verdetti|visione) per chi organizza. Qui si legge l'interazione e si
risponde; le regole stanno in `core/anticheat/iyokai_ac_servizio.py`. Il giro della coda verso i partner parte da qui.
Funzioni coperte: SPEC D.17 (#108, D167)
Dipende da: core/anticheat/iyokai_ac_servizio.py, core/anticheat/iyokai_ac_logic.py, core/anticheat/ac_spazio_servizio.py
"""

from __future__ import annotations

import json
import logging
from typing import Literal

import discord
from discord import app_commands
from discord.ext import commands

from core import ac_ban
from core import iyokai_ac_logic as logica
from core import ac_registrazioni_servizio as registrazioni
from core import ac_spazio_servizio as spazio_servizio
from core import tornei_sessione_servizio as sessione_servizio
from core import iyokai_ac_servizio as servizio
from core import tornei_flusso_logic as flusso_logica
from core import tornei_flusso_servizio as flusso
from core import tornei_piattaforme_logic as piattaforme
from core import tornei_punteggi_servizio as punteggi
from core.bot_ready import attendi_bot_pronto
from core.config import config
from core.command_groups import SOTTOGRUPPI, CogConGruppi, comando_di_gruppo
from core.command_translator import scelta_tradotta
from core.giro_periodico import giro_periodico
from core.i18n import lingua_interazione, lingua_risposta, t, testo_per
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import tornei_repo as repo
from core.ui_base import BaseModal, BaseView

logger = logging.getLogger("iyokai.ac")

TEMPO_VISTA = 300.0
NESSUNA_MENZIONE = discord.AllowedMentions.none()
MAX_RIGHE = 20  # righe di un elenco: sempre sotto il tetto di 25 e dei 4.000 caratteri della descrizione
MAX_WHITELIST_MOSTRATI = 20  # le ultime aggiunte: 20 righe stanno in un messaggio


def testo_dichiarazione(dichiarazione: dict, lingua: str) -> str:
    """L'informativa letta prima di accettare: cosa si raccoglie, cosa NON si prende, chi riceve i dati, per quanto si tengono."""
    raccolta = "\n".join("- " + t(f"ac_raccolta_{k}", lingua) for k in dichiarazione["raccolta"])
    non_rileva = "\n".join("- " + t(f"ac_non_rileva_{k}", lingua) for k in dichiarazione["non_rileva"])
    nomi = ", ".join(dichiarazione["partner"])
    partner = t("ac_dich_partner", lingua, partner=nomi) if nomi else t("ac_dich_nessun_partner", lingua)
    partner += "\n" + t("ac_dich_scadenza", lingua, durata=dichiarazione["durata"]["predefinita"])
    return t("ac_dichiarazione", lingua, versione=dichiarazione["versione"], raccolta=raccolta, non_rileva=non_rileva,
             partner=partner, giorni=dichiarazione["giorni"])[:2000]


def embed_documenti(dichiarazione: dict, lingua: str) -> discord.Embed | None:
    """I documenti di QUEL server/torneo (EULA, contratti, privacy, regolamento), uno per campo, tagliati ai limiti di Discord."""
    voci = [(d, testo) for d, testo in dichiarazione["documenti"].items() if testo]
    if not voci:
        return None
    embed = discord.Embed(title=t("ac_documenti_titolo", lingua)[:256])
    for nome, testo in voci[:4]:
        embed.add_field(name=t(f"ac_documento_{nome}", lingua)[:256], value=testo[:1000], inline=False)
    return embed


class _Consenso(BaseView):
    """I bottoni del consenso, solo per chi ha lanciato il comando. Niente è accettato finché non si preme «Accetto»."""

    def __init__(self, utente_id: int, torneo, dichiarazione: dict, lingua: str) -> None:
        super().__init__(timeout=TEMPO_VISTA)
        self.utente_id, self.torneo_id, self.versione, self.lingua = utente_id, torneo["id"], dichiarazione["versione"], lingua
        self.guild_id = torneo["guild_id"]
        solo = discord.ui.Button(label=t("ac_bottone_accetto", lingua)[:80], style=discord.ButtonStyle.success)
        solo.callback = self._solo
        self.add_item(solo)
        if dichiarazione["partner"]:
            con = discord.ui.Button(label=t("ac_bottone_accetto_partner", lingua, partner=", ".join(dichiarazione["partner"]))[:80],
                                    style=discord.ButtonStyle.primary)
            con.callback = self._con_partner
            self.add_item(con)
        no = discord.ui.Button(label=t("ac_bottone_rifiuto", lingua)[:80], style=discord.ButtonStyle.secondary)
        no.callback = self._rifiuto
        self.add_item(no)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):  # blacklist (SEC-10)
            return False
        if interaction.user.id == self.utente_id:
            return True
        await interaction.response.send_message(t("ac_non_tuo", self.lingua), ephemeral=True)
        return False

    async def _accetta(self, interaction: discord.Interaction, invio: bool) -> None:
        self.stop()
        try:
            esito = await flusso.accetta_per_torneo(self.utente_id, self.torneo_id, self.versione, invio, self.guild_id)
            cosa = esito["cosa"]
        except ErroreAC as e:
            await interaction.response.edit_message(content=t(e.chiave, self.lingua, **e.valori), view=None)
            return
        chiave = "ac_consenso_dato_partner" if logica.COSA_INVIO_PARTNER in cosa else "ac_consenso_dato"
        await interaction.response.edit_message(content=t(chiave, self.lingua), view=None)

    async def _solo(self, interaction: discord.Interaction) -> None:
        await self._accetta(interaction, False)

    async def _con_partner(self, interaction: discord.Interaction) -> None:
        await self._accetta(interaction, True)

    async def _rifiuto(self, interaction: discord.Interaction) -> None:
        self.stop()
        await interaction.response.edit_message(content=t("ac_consenso_rifiutato", self.lingua), view=None)


class _ConfermaCancella(BaseView):
    def __init__(self, utente_id: int, lingua: str) -> None:
        super().__init__(timeout=TEMPO_VISTA)
        self.utente_id, self.lingua = utente_id, lingua
        si = discord.ui.Button(label=t("ac_bottone_cancella", lingua)[:80], style=discord.ButtonStyle.danger)
        si.callback = self._si
        self.add_item(si)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):  # blacklist (SEC-10)
            return False
        if interaction.user.id == self.utente_id:
            return True
        await interaction.response.send_message(t("ac_non_tuo", self.lingua), ephemeral=True)
        return False

    async def _si(self, interaction: discord.Interaction) -> None:
        self.stop()
        n = await servizio.cancella_miei_dati(self.utente_id)
        await interaction.response.edit_message(content=t("ac_dati_cancellati", self.lingua, n=n), view=None)


class _ModuloSpazio(BaseModal):
    """Lo spazio S3 del server: cinque campi. Chiave e segreto non si mostrano più: restano cifrati e il programma non li vede mai."""

    def __init__(self, lingua: str) -> None:
        super().__init__(title=t("ac_spazio_titolo", lingua)[:45], timeout=600)
        self.lingua = lingua
        self.endpoint = discord.ui.TextInput(label=t("ac_spazio_campo_endpoint", lingua)[:45], placeholder=t("ac_spazio_esempio_endpoint", lingua), max_length=253)
        self.regione = discord.ui.TextInput(label=t("ac_spazio_campo_regione", lingua)[:45], placeholder=t("ac_spazio_esempio_regione", lingua), max_length=30)
        self.bucket = discord.ui.TextInput(label=t("ac_spazio_campo_bucket", lingua)[:45], max_length=63)
        self.chiave = discord.ui.TextInput(label=t("ac_spazio_campo_chiave", lingua)[:45], max_length=128)
        self.segreto = discord.ui.TextInput(label=t("ac_spazio_campo_segreto", lingua)[:45], max_length=128)
        for campo in (self.endpoint, self.regione, self.bucket, self.chiave, self.segreto):
            self.add_item(campo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        permessi = getattr(interaction.user, "guild_permissions", None)
        if interaction.guild is None or permessi is None or not permessi.manage_guild:  # i permessi si guardano anche qui, adesso
            return await interaction.response.send_message(t("ac_spazio_non_permesso", self.lingua), ephemeral=True)
        await interaction.response.defer(ephemeral=True)  # la prova di collegamento scrive e cancella un oggetto: ci mette un po'
        try:
            stato = await spazio_servizio.imposta_spazio(
                interaction.guild.id, interaction.user.id, self.endpoint.value, self.regione.value, self.bucket.value, self.chiave.value, self.segreto.value)
        except ErroreAC as e:
            return await interaction.followup.send(t(e.chiave, self.lingua, **e.valori), ephemeral=True)
        await interaction.followup.send(testo_spazio(stato, self.lingua), ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)


def testo_spazio(stato: dict, lingua: str) -> str:
    """Lo spazio come si può mostrare: dove sta e come è andata la prova. Mai chiave né segreto."""
    if not stato.get("impostato"):
        return t("ac_spazio_nessuno", lingua)
    return t("ac_spazio_stato", lingua, endpoint=stato["endpoint"][:100], bucket=stato["bucket"], regione=stato["regione"],
             prova=t("ac_spazio_prova_ok" if stato["provato_ok"] else "ac_spazio_prova_no", lingua),
             vincolo=t("ac_spazio_vincolo_si" if stato["vincola"] else "ac_spazio_vincolo_no", lingua))[:1900]


def testo_orari(riga, lingua: str) -> str:
    """Inizio e fine previsti e se serve l'AC, con l'ora che ognuno vede nel suo fuso."""
    def ora(valore) -> str:
        return f"<t:{int(valore.timestamp())}:f>" if valore else t("ac_orari_nessuno", lingua)
    return t("ac_orari_riga", lingua, inizio=ora(riga["inizio_previsto"]), fine=ora(riga["fine_prevista"]),
             ac=t("ac_orari_ac_si" if riga["ac_richiesto"] else "ac_orari_ac_no", lingua))


def testo_classifica(dati: dict, lingua: str) -> str:
    """La classifica come testo: al massimo 20 righe (sotto i 2.000 caratteri di un messaggio)."""
    righe = [t("ac_classifica_riga", lingua, pos=i, giocatore=r["giocatore"], punti=r["punti"], giocati=r["giocati"], diff=r["differenza"])
             for i, r in enumerate(dati["righe"][:MAX_RIGHE], start=1)]
    corpo = "\n".join(righe) or t("ac_classifica_vuota", lingua)
    return (t("ac_classifica_titolo", lingua, nome=dati["torneo"][:80]) + "\n" + corpo)[:1990]


def _riga_torneo(riga, lingua: str) -> str:
    return t("ac_riga_torneo", lingua, id=riga["id"], nome=riga["nome"][:60], gioco=riga["gioco"][:40], stato=t(f"ac_stato_{riga['stato']}", lingua))


class TorneiCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        await super().cog_load()
        punteggi.ascoltatori.append(self._aggiorna_messaggio)
        self._coda.start()
        self._pulizia.start()

    async def cog_unload(self) -> None:
        self._coda.cancel()
        self._pulizia.cancel()
        if self._aggiorna_messaggio in punteggi.ascoltatori:
            punteggi.ascoltatori.remove(self._aggiorna_messaggio)
        await super().cog_unload()

    async def _aggiorna_messaggio(self, torneo_id: int) -> None:
        """A ogni risultato valido il messaggio della classifica del torneo (se l'admin l'ha pubblicato) si modifica."""
        riga = await repo.torneo(torneo_id)
        if riga is None or not riga["classifica_messaggio_id"]:
            return
        canale = self.bot.get_channel(riga["classifica_canale_id"])
        if canale is None:
            return
        try:
            messaggio = await canale.fetch_message(riga["classifica_messaggio_id"])
            await messaggio.edit(content=testo_classifica(await punteggi.classifica_torneo(torneo_id), "it"), allowed_mentions=NESSUNA_MENZIONE)
        except discord.HTTPException:
            logger.info("Messaggio della classifica del torneo %s non aggiornabile.", torneo_id)

    # ---------------------------------------------------------------- coda dei partner
    @giro_periodico(seconds=60)
    async def _coda(self) -> None:
        try:
            await servizio.svuota_coda()
        except Exception:
            logger.warning("Giro della coda dei partner non riuscito.", exc_info=True)
        try:
            await registrazioni.controlla_scadute(self.bot)
        except Exception:
            logger.warning("Controllo delle richieste di registrazione non riuscito.", exc_info=True)
        try:  # T-10: chi non ha accettato l'AC esce dal torneo con la sua squadra (D197)
            await flusso.notifica_esclusioni(self.bot, await flusso.giro_consenso())
        except Exception:
            logger.warning("Giro del consenso all'AC non riuscito.", exc_info=True)

    @_coda.before_loop
    async def _prima(self) -> None:
        await attendi_bot_pronto(self.bot)

    @giro_periodico(hours=1)
    async def _pulizia(self) -> None:
        """Alla fine della finestra di revisione di un torneo chiuso si cancellano i pezzi dallo spazio del server (o dal nostro disco)."""
        await spazio_servizio.pulisci_oggetti()  # gli errori li conta e li scrive il giro
        await sessione_servizio.chiudi_sessioni_dei_tornei_finiti()  # D197: sessioni intere, finestra di revisione
        await sessione_servizio.pulisci()
        await sessione_servizio.pulisci_orfani()  # D199: file di tornei spariti con i dati del server

    @_pulizia.before_loop
    async def _prima_pulizia(self) -> None:
        await attendi_bot_pronto(self.bot)

    async def _errore(self, interaction: discord.Interaction, e: ErroreAC) -> None:
        testo = await testo_per(interaction, e.chiave, **e.valori)
        if interaction.response.is_done():
            await interaction.followup.send(testo, ephemeral=True)
        else:
            await interaction.response.send_message(testo, ephemeral=True)

    # ---------------------------------------------------------------- giocatori
    @comando_di_gruppo("torneo", nome="elenco", descrizione="I tornei aperti di questo server.")
    async def elenco(self, interaction: discord.Interaction) -> None:
        lingua = await lingua_interazione(interaction)
        righe = await repo.tornei_server(interaction.guild.id, solo_aperti=True, limite=MAX_RIGHE)
        testo = "\n".join(_riga_torneo(r, lingua) for r in righe) or t("ac_nessun_torneo", lingua)
        await interaction.response.send_message(testo[:2000], ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("torneo", nome="iscriviti", descrizione="Ti iscrivi a un torneo aperto.")
    @app_commands.describe(torneo="Il numero del torneo (lo vedi nell'elenco)", piattaforma="Da dove giochi (se il torneo ne ammette più di una)")
    async def iscriviti(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9],
                        piattaforma: Literal["pc", "playstation", "xbox", "switch", "mobile"] | None = None) -> None:
        try:
            nuova = await servizio.iscrivi(torneo, interaction.guild.id, interaction.user.id, piattaforma=piattaforma)
            riga = await servizio.torneo_del_server(torneo, interaction.guild.id)
            scelta = await repo.piattaforma_di(torneo, interaction.user.id) or "pc"
        except ErroreAC as e:
            return await self._errore(interaction, e)
        if nuova and riga["ac_richiesto"] and not piattaforme.usa_anticheat(scelta):   # D202: senza AC, si dice chiaro e si ripete la regola dello staff se c'è
            lingua = await lingua_interazione(interaction)
            testo = t("ac_iscritto_senza_ac", lingua, piattaforma=piattaforme.ETICHETTE[scelta])
            if riga["regola_controlli"]:
                testo += "\n" + t("ac_regola_controlli", lingua, regola=riga["regola_controlli"])
            return await interaction.response.send_message(testo[:1900], ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)
        await interaction.response.send_message(await testo_per(interaction, "ac_iscritto" if nuova else "ac_gia_iscritto"), ephemeral=True)

    @comando_di_gruppo("torneo", nome="ritirati", descrizione="Ti ritiri da un torneo.")
    @app_commands.describe(torneo="Il numero del torneo (lo vedi nell'elenco)")
    async def ritirati(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9]) -> None:
        try:
            fatto = await servizio.ritira(torneo, interaction.guild.id, interaction.user.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_ritirato" if fatto else "ac_non_iscritto"), ephemeral=True)

    @comando_di_gruppo("torneo", nome="consenso", descrizione="Leggi cosa raccoglie iYokai AC e decidi se accettare.")
    @app_commands.describe(torneo="Il numero del torneo (lo vedi nell'elenco)")
    async def consenso(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9]) -> None:
        lingua = await lingua_interazione(interaction)
        try:
            riga = await servizio.torneo_del_server(torneo, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        if not await repo.e_iscritto(torneo, interaction.user.id):
            return await self._errore(interaction, ErroreAC("ac_non_iscritto"))
        dich = servizio.dichiarazione(riga)
        documenti = embed_documenti(dich, lingua)
        nota = ""
        if riga["ac_richiesto"] and riga["inizio_previsto"]:
            nota = t("ac_consenso_ac_nota", lingua, minuti=flusso_logica.CONSENSO_MINUTI, inizio=f"<t:{int(riga['inizio_previsto'].timestamp())}:f>") + "\n\n"
        await interaction.response.send_message(
            (nota + testo_dichiarazione(dich, lingua))[:2000], view=_Consenso(interaction.user.id, riga, dich, lingua), ephemeral=True,
            **({"embed": documenti} if documenti else {}))

    @comando_di_gruppo("torneo", nome="revoca", descrizione="Revochi il consenso a iYokai AC per un torneo.")
    @app_commands.describe(torneo="Il numero del torneo (lo vedi nell'elenco)")
    async def revoca(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9]) -> None:
        try:
            await servizio.torneo_del_server(torneo, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        fatto = await servizio.revoca_consenso(interaction.user.id, torneo)
        await interaction.response.send_message(await testo_per(interaction, "ac_revocato" if fatto else "ac_nessun_consenso"), ephemeral=True)

    @comando_di_gruppo("torneo", nome="dati", descrizione="Vedi cosa iYokai AC ha di te: consensi, verdetti e segnalazioni.")
    async def dati(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        lingua = await lingua_interazione(interaction)
        uid = interaction.user.id
        parti = [t("ac_dati_intro", lingua)]
        for c in await repo.consensi_persona(uid, MAX_RIGHE):
            parti.append(t("ac_dati_consenso", lingua, torneo=c["torneo_nome"][:50], azione=c["azione"], versione=c["versione"],
                           quando=c["created_at"].strftime("%Y-%m-%d %H:%M"), cosa=", ".join(c["cosa"]) or "-"))
        for v in await repo.verdetti_persona(uid, MAX_RIGHE):
            segnali = json.loads(v["segnali"]) if isinstance(v["segnali"], str) else v["segnali"]
            parti.append(t("ac_dati_verdetto", lingua, match=v["match_id"], esito=v["esito"], n=len(segnali),
                           quando=v["created_at"].strftime("%Y-%m-%d %H:%M")))
        for s in await repo.segnalazioni_persona(uid, MAX_RIGHE):
            parti.append(t("ac_dati_segnalazione", lingua, partner=s["partner"], stato=s["stato"], quando=s["created_at"].strftime("%Y-%m-%d %H:%M")))
        await interaction.followup.send("\n".join(parti)[:1900], ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("torneo", nome="cancella", descrizione="Cancelli i tuoi verdetti e segnalazioni di iYokai AC.")
    async def cancella(self, interaction: discord.Interaction) -> None:
        lingua = await lingua_interazione(interaction)
        await interaction.response.send_message(t("ac_cancella_chiedi", lingua), view=_ConfermaCancella(interaction.user.id, lingua), ephemeral=True)

    # ---------------------------------------------------------------- organizzatori
    @comando_di_gruppo("admin-torneo", nome="crea", descrizione="Crea un torneo (resta in bozza finché non lo apri).")
    @app_commands.describe(nome="Il nome del torneo", gioco="Il gioco", regole="Le regole in breve", partner="Le chiavi dei partner scelti fra quelli dell'owner (facoltative)",
                           privato="Sì = torneo privato (può non avere partner)",
                           inizio="Inizio previsto in UTC, per esempio 2026-12-07 18:30 (facoltativo)", fine="Fine prevista in UTC (facoltativa)",
                           anticheat="Sì = il torneo richiede iYokai AC (serve l'inizio)")
    async def crea(self, interaction: discord.Interaction, nome: app_commands.Range[str, 1, logica.MAX_NOME],
                   gioco: app_commands.Range[str, 1, logica.MAX_GIOCO], regole: app_commands.Range[str, 0, logica.MAX_REGOLE] = "",
                   partner: app_commands.Range[str, 0, 100] = "", privato: bool = False, inizio: app_commands.Range[str, 0, 40] = "",
                   fine: app_commands.Range[str, 0, 40] = "", anticheat: bool = False) -> None:
        try:
            riga = await servizio.crea_torneo(interaction.guild.id, interaction.user.id, nome, gioco, regole, partner or None, privato,
                                              inizio=inizio, fine=fine, anticheat=anticheat)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_torneo_creato", id=riga["id"], nome=riga["nome"]),
                                                ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    async def _passa(self, interaction: discord.Interaction, torneo: int, stato: str, chiave: str) -> None:
        try:
            riga = await servizio.imposta_stato(torneo, interaction.guild.id, stato)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, chiave, nome=riga["nome"]), ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="apri", descrizione="Apre il torneo: i giocatori possono iscriversi.")
    @app_commands.describe(torneo="Il numero del torneo")
    async def apri(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9]) -> None:
        await self._passa(interaction, torneo, "aperto", "ac_torneo_aperto")

    @comando_di_gruppo("admin-torneo", nome="chiudi", descrizione="Chiude il torneo.")
    @app_commands.describe(torneo="Il numero del torneo")
    async def chiudi(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9]) -> None:
        await self._passa(interaction, torneo, "chiuso", "ac_torneo_chiuso")

    @comando_di_gruppo("admin-torneo", nome="codice", descrizione="Genera il codice del torneo da dare ai giocatori al briefing.")
    @app_commands.describe(torneo="Il numero del torneo", ore="Per quante ore vale il codice (1-336, di base 24)")
    async def codice(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9],
                     ore: app_commands.Range[int, 1, 336] = 24) -> None:
        try:
            codice = await servizio.crea_codice(torneo, interaction.guild.id, interaction.user.id, ore)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_codice_creato", codice=codice, ore=ore), ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="documento", descrizione="Imposta EULA, contratti, privacy o regolamento di questo torneo.")
    @app_commands.describe(torneo="Il numero del torneo", tipo="Quale documento", testo="Il testo del documento (massimo 1000 caratteri qui)")
    async def documento(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9],
                        tipo: Literal["eula", "contratti", "privacy", "regolamento"], testo: app_commands.Range[str, 1, 1000]) -> None:
        try:
            riga = await servizio.imposta_documento(torneo, interaction.guild.id, tipo, testo)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_documento_salvato", nome=riga["nome"], versione=riga["versione_informativa"]),
                                                ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="spazio", descrizione="Lo spazio S3 del server per le registrazioni: imposta, stato o togli.")
    @app_commands.describe(azione="Cosa fare (di base si apre il modulo)")
    async def spazio(self, interaction: discord.Interaction, azione: Literal["imposta", "stato", "togli"] = "imposta") -> None:
        lingua = await lingua_interazione(interaction)
        if azione == "imposta":
            return await interaction.response.send_modal(_ModuloSpazio(lingua))
        if azione == "stato":
            return await interaction.response.send_message(testo_spazio(await spazio_servizio.stato_spazio(interaction.guild.id), lingua), ephemeral=True)
        if azione != "togli":
            return await self._errore(interaction, ErroreAC("ac_regola_non_valida"))
        try:
            fatto = await spazio_servizio.togli_spazio(interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(t("ac_spazio_tolto" if fatto else "ac_spazio_nessuno", lingua), ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="impostazioni", descrizione="Regola del microfono e giorni di revisione delle registrazioni.")
    @app_commands.describe(torneo="Il numero del torneo", microfono="Il microfono dei giocatori (vuoto = invariato)",
                           revisione_giorni="Giorni in cui si tengono le registrazioni dopo la chiusura (1-365, di base 30)",
                           inizio="Inizio previsto in UTC, per esempio 2026-12-07 18:30 (- = toglie, vuoto = invariato)",
                           fine="Fine prevista in UTC (- = toglie, vuoto = invariata)", anticheat="Sì o no: il torneo richiede iYokai AC (vuoto = invariato)")
    async def impostazioni(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9],
                           microfono: Literal["richiesto", "vietato", "facoltativo"] | None = None, revisione_giorni: app_commands.Range[int, 1, 365] | None = None,
                           inizio: app_commands.Range[str, 0, 40] = "", fine: app_commands.Range[str, 0, 40] = "", anticheat: bool | None = None) -> None:
        try:
            riga = await servizio.imposta_regole(torneo, interaction.guild.id, microfono, revisione_giorni)
            if inizio.strip() or fine.strip() or anticheat is not None:
                riga = await servizio.imposta_orari(torneo, interaction.guild.id, inizio.strip() or None, fine.strip() or None, anticheat)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        lingua = await lingua_interazione(interaction)
        await interaction.response.send_message(t("ac_impostazioni_salvate", lingua, nome=riga["nome"][:60], microfono=t(f"ac_microfono_{riga['microfono']}", lingua),
                                                  giorni=riga["revisione_giorni"]) + "\n" + testo_orari(riga, lingua),
                                                ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="elenco", descrizione="Tutti i tornei del server.")
    async def elenco_admin(self, interaction: discord.Interaction) -> None:
        lingua = await lingua_interazione(interaction)
        righe = await repo.tornei_server(interaction.guild.id, limite=MAX_RIGHE)
        testo = "\n".join(_riga_torneo(r, lingua) for r in righe) or t("ac_nessun_torneo", lingua)
        await interaction.response.send_message(testo[:2000], ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="ammetti", descrizione="Iscrive a mano un ritardatario dopo la chiusura delle iscrizioni.")
    @app_commands.describe(torneo="Il numero del torneo", utente="La persona da ammettere", piattaforma="La sua piattaforma (se il torneo ne ammette più di una)")
    async def ammetti(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9], utente: discord.Member,
                      piattaforma: Literal["pc", "playstation", "xbox", "switch", "mobile"] | None = None) -> None:
        await interaction.response.defer(ephemeral=True)  # c'è un messaggio privato da mandare
        try:
            esito = await servizio.ammetti_ritardatario(torneo, interaction.guild.id, utente.id, interaction.user.id,
                                                        e_staff=interaction.user.guild_permissions.manage_guild, piattaforma=piattaforma)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        lingua = await lingua_interazione(interaction)
        consegnato = await flusso.avvisa_ammesso(interaction.client, esito["torneo"], utente.id)
        await interaction.followup.send(
            t("ac_ammesso_ok", lingua, utente=f"<@{utente.id}>", torneo=esito["torneo"]["nome"][:80], dm=t("ac_ammesso_dm_si" if consegnato else "ac_ammesso_dm_no", lingua))[:1900],
            ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="whitelist-ac", descrizione="Chi può giocare qui anche se il suo hardware è bannato.")
    @app_commands.describe(azione="Cosa fare", utente="La persona (per aggiungere o togliere)", ovunque="In tutti i server: solo per le persone di fiducia di iYokai")
    async def whitelist_ac(self, interaction: discord.Interaction, azione: Literal["elenco", "aggiungi", "togli"], utente: discord.User | None = None,
                           ovunque: bool = False) -> None:
        """D233: l'admin decide per il suo server; ovunque decidono il proprietario del bot e le persone scelte da lui. Il proprietario riceve l'avviso."""
        await interaction.response.defer(ephemeral=True)
        io, server, lingua = interaction.user, interaction.guild, await lingua_interazione(interaction)

        async def rispondi(testo: str) -> None:
            await interaction.followup.send(testo[:2000], ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

        if ovunque and not await ac_ban.puo_decidere_ovunque(io.id):
            return await rispondi(t("acwl_solo_fidati", lingua))
        dove = ac_ban.OVUNQUE if ovunque else server.id
        if azione == "elenco":
            righe = [f"<@{r['user_id']}> (`{r['user_id']}`) · <@{r['deciso_da']}> · {discord.utils.format_dt(r['deciso_il'], 'd')}"
                     for r in await ac_ban.ac_ban_repo.elenco_whitelist(dove, MAX_WHITELIST_MOSTRATI)]
            return await rispondi("\n".join([t("acwl_titolo_ovunque" if ovunque else "acwl_titolo", lingua), *(righe or ["-"])]))
        if utente is None or utente.bot:
            return await rispondi(t("acwl_manca_utente", lingua))
        if utente.id == io.id and azione == "aggiungi" and io.id != config.OWNER_ID:
            return await rispondi(t("acwl_non_te", lingua))
        era_bannato = await ac_ban.e_bannato(utente.id)
        cambiato = await (ac_ban.aggiungi_whitelist if azione == "aggiungi" else ac_ban.togli_whitelist)(dove, utente.id, io.id)
        esito = ("ovunque" if ovunque else "server") if cambiato else "niente"
        await rispondi(t(f"acwl_{azione}_{esito}", lingua, utente=f"<@{utente.id}>"))
        if cambiato and azione == "aggiungi" and (era_bannato or ovunque) and io.id != config.OWNER_ID:
            await servizio.avvisa_sospetto(interaction.client, t(
                "acwl_avviso_ovunque" if ovunque else "acwl_avviso_server", await lingua_risposta(None, None), da=io.id, utente=utente.id,
                server=discord.utils.escape_markdown(server.name[:80]), server_id=server.id))

    @comando_di_gruppo("admin-torneo", nome="iscritti", descrizione="Chi è iscritto al torneo e se l'anticheat è pronto.")
    @app_commands.describe(torneo="Il numero del torneo")
    async def iscritti_admin(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9]) -> None:
        await interaction.response.defer(ephemeral=True)
        try:
            righe = await flusso.stato_iscritti(torneo, interaction.guild.id, MAX_RIGHE)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        lingua = await lingua_interazione(interaction)
        testo = [t("ac_iscritti_titolo", lingua, torneo=torneo)]
        regola = (await repo.torneo(torneo))["regola_controlli"]
        if regola:
            testo.append(t("ac_regola_controlli", lingua, regola=regola))
        for r in righe:
            stato = t("ac_iscritto_senza_ac_staff", lingua, piattaforma=piattaforme.ETICHETTE[r["piattaforma"]]) if r["senza_ac"] \
                else t("ac_iscritto_pronto" if r["ac_pronto"] else "ac_iscritto_non_pronto", lingua)
            ammesso = f" ({t('ac_iscritto_ammesso_da', lingua, staff=r['ammesso_da'])})" if r["ammesso_da"] else ""
            tipi = f" ({t('ac_iscritto_tipi_account', lingua, tipi=', '.join(piattaforme.ETICHETTE_ACCOUNT[x] for x in r['tipi_account']))})" if r["tipi_account"] else ""
            testo.append(f"<@{r['user_id']}> · {stato}{ammesso}{tipi}")
        if len(testo) == 1:
            testo.append(t("ac_nessun_iscritto", lingua))
        await interaction.followup.send("\n".join(testo)[:1900], ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="piattaforme", descrizione="Sceglie da quali piattaforme si può giocare il torneo.")
    @app_commands.describe(torneo="Il numero del torneo", pc="Ammetti chi gioca da PC (con l'anticheat)", playstation="Ammetti chi gioca da PlayStation",
                           xbox="Ammetti chi gioca da Xbox", switch="Ammetti chi gioca da Switch", mobile="Ammetti chi gioca da telefono o tablet")
    async def piattaforme_admin(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9], pc: bool = False,
                                playstation: bool = False, xbox: bool = False, switch: bool = False, mobile: bool = False) -> None:
        scelte = [nome for nome, valore in (("pc", pc), ("playstation", playstation), ("xbox", xbox), ("switch", switch), ("mobile", mobile)) if valore]
        try:
            elenco = await servizio.imposta_piattaforme(torneo, interaction.guild.id, scelte)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(
            await testo_per(interaction, "ac_piattaforme_impostate", torneo=torneo, elenco=", ".join(piattaforme.ETICHETTE[p] for p in elenco)), ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="regola", descrizione="Scrive la regola dei controlli dello staff per chi gioca senza anticheat.")
    @app_commands.describe(torneo="Il numero del torneo", testo="Per esempio: screen a fine partita (vuoto = toglie la regola)")
    async def regola_controlli(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9],
                               testo: app_commands.Range[str, 1, piattaforme.MAX_REGOLA_CONTROLLI] | None = None) -> None:
        try:
            pulito = await servizio.imposta_regola_controlli(torneo, interaction.guild.id, testo)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_regola_impostata" if pulito else "ac_regola_tolta", torneo=torneo), ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="piattaforma", descrizione="Corregge la piattaforma di una persona iscritta al torneo.")
    @app_commands.describe(torneo="Il numero del torneo", utente="La persona iscritta", piattaforma="La piattaforma giusta")
    async def correggi_piattaforma(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9], utente: discord.Member,
                                   piattaforma: Literal["pc", "playstation", "xbox", "switch", "mobile"]) -> None:
        try:
            esito = await servizio.correggi_piattaforma(torneo, interaction.guild.id, utente.id, piattaforma, interaction.user.id,
                                                        e_staff=interaction.user.guild_permissions.manage_guild)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        chiave = "ac_piattaforma_corretta_pc" if esito["nuova"] == "pc" and esito["vecchia"] != "pc" else "ac_piattaforma_corretta"
        await interaction.response.send_message(
            (await testo_per(interaction, chiave, utente=f"<@{utente.id}>", vecchia=piattaforme.ETICHETTE[esito["vecchia"]], nuova=piattaforme.ETICHETTE[esito["nuova"]]))[:1900],
            ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="staff", descrizione="Imposta il canale dello staff del torneo per gli avvisi anti-cheat.")
    @app_commands.describe(torneo="Il numero del torneo", canale="Il canale (vuoto = toglie)")
    async def staff_canale(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9],
                           canale: discord.TextChannel | None = None) -> None:
        try:
            await servizio.imposta_canale_staff(torneo, interaction.guild.id, canale.id if canale else None)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        chiave = "ac_staff_impostato" if canale else "ac_staff_tolto"
        await interaction.response.send_message(await testo_per(interaction, chiave, canale=canale.id if canale else 0), ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="aggiungi", descrizione="Aggiunge una variante del programma valida per il torneo.", sottogruppo=SOTTOGRUPPI["admin-torneo variante"])
    @app_commands.describe(torneo="Il numero del torneo", impronta="L'impronta SHA-256 dei file del programma (64 cifre esadecimali)",
                           ore="Per quante ore vale (di base 168, massimo 720)")
    async def variante_aggiungi(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9],
                                impronta: app_commands.Range[str, 1, 80], ore: app_commands.Range[int, 1, 720] = 168) -> None:
        try:
            await servizio.aggiungi_variante(torneo, interaction.guild.id, impronta, ore)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_variante_aggiunta", ore=ore), ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="elenco", descrizione="Le varianti del programma valide per il torneo.", sottogruppo=SOTTOGRUPPI["admin-torneo variante"])
    @app_commands.describe(torneo="Il numero del torneo")
    async def variante_elenco(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9]) -> None:
        try:
            righe = await servizio.elenco_varianti(torneo, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        lingua = await lingua_interazione(interaction)
        testo = "\n".join(t("ac_variante_riga", lingua, impronta=r["sha256"], scade=int(r["scade_il"].timestamp())) for r in righe)
        await interaction.response.send_message((testo or t("ac_variante_nessuna", lingua))[:1900], ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="togli", descrizione="Toglie una variante del programma dal torneo.", sottogruppo=SOTTOGRUPPI["admin-torneo variante"])
    @app_commands.describe(torneo="Il numero del torneo", impronta="L'impronta SHA-256 della variante (dall'elenco)")
    async def variante_togli(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9],
                             impronta: app_commands.Range[str, 1, 80]) -> None:
        try:
            await servizio.togli_variante(torneo, interaction.guild.id, impronta)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_variante_tolta"), ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="crea", descrizione="Crea un match con i giocatori attesi.", sottogruppo=SOTTOGRUPPI["admin-torneo match"])
    @app_commands.describe(torneo="Il numero del torneo", nome="Il nome del match", giocatori="Menzioni o ID dei giocatori (2-32); le squadre si separano con |",
                           orario="Orario previsto in UTC, es. 2026-12-07 18:30 (facoltativo)")
    async def match_crea(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9],
                         nome: app_commands.Range[str, 1, logica.MAX_NOME], giocatori: app_commands.Range[str, 1, 1000],
                         orario: app_commands.Range[str, 0, 40] = "") -> None:
        try:
            elenco, squadre = logica.squadre_da_testo(giocatori)
            riga = await servizio.crea_match(torneo, interaction.guild.id, nome, elenco, squadre or None, logica.orario_da_testo(orario))
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_match_creato", id=riga["id"], nome=riga["nome"]),
                                                ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="inizia", descrizione="Inizia il match: parte solo se tutti hanno dato il consenso.", sottogruppo=SOTTOGRUPPI["admin-torneo match"])
    @app_commands.describe(match="Il numero del match")
    async def match_inizia(self, interaction: discord.Interaction, match: app_commands.Range[int, 1, 10**9]) -> None:
        try:
            riga = await servizio.inizia_match(match, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_match_iniziato", nome=riga["nome"]), ephemeral=True,
                                                allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="fine", descrizione="Chiude il match: iYokai AC si ferma.", sottogruppo=SOTTOGRUPPI["admin-torneo match"])
    @app_commands.describe(match="Il numero del match")
    async def match_fine(self, interaction: discord.Interaction, match: app_commands.Range[int, 1, 10**9]) -> None:
        try:
            riga = await servizio.chiudi_match(match, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_match_chiuso", nome=riga["nome"]), ephemeral=True,
                                                allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="verdetti", descrizione="I verdetti di un match (prima i sospetti).", sottogruppo=SOTTOGRUPPI["admin-torneo match"])
    @app_commands.describe(match="Il numero del match")
    async def match_verdetti(self, interaction: discord.Interaction, match: app_commands.Range[int, 1, 10**9]) -> None:
        await interaction.response.defer(ephemeral=True)
        lingua = await lingua_interazione(interaction)
        try:
            riga, _ = await servizio._match_del_server(match, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        righe = [t("ac_riga_verdetto", lingua, utente=str(v["user_id"]), esito=v["esito"],
                   n=len(json.loads(v["segnali"]) if isinstance(v["segnali"], str) else v["segnali"]),
                   quando=v["created_at"].strftime("%H:%M")) for v in await repo.verdetti_match(riga["id"], MAX_RIGHE)]
        await interaction.followup.send(("\n".join(righe) or t("ac_nessun_verdetto", lingua))[:1900], ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-torneo", nome="visione", descrizione="Link a tempo (15 minuti) ai pezzi caricati da un giocatore.", sottogruppo=SOTTOGRUPPI["admin-torneo match"])
    @app_commands.describe(match="Il numero del match", giocatore="Il giocatore", da="Dal pezzo numero (di base 0; ne escono 4 per volta)")
    async def match_visione(self, interaction: discord.Interaction, match: app_commands.Range[int, 1, 10**9], giocatore: discord.Member,
                            da: app_commands.Range[int, 0, 5000] = 0) -> None:
        await interaction.response.defer(ephemeral=True)
        lingua = await lingua_interazione(interaction)
        try:
            await servizio._match_del_server(match, interaction.guild.id)
            voci = await spazio_servizio.visione(self.bot, interaction.user.id, match, giocatore.id, (config.WEB_PANEL_PUBLIC_URL or "").rstrip("/"))
        except ErroreAC as e:
            return await interaction.followup.send(t(e.chiave, lingua, **e.valori), ephemeral=True)
        scelte = [v for v in voci if v["numero"] >= da][:4]
        righe = [t("ac_visione_riga", lingua, numero=v["numero"], mb=f"{v['byte'] / 1_048_576:.1f}", url=f"<{v['url']}>") for v in scelte]
        resto = len([v for v in voci if v["numero"] >= da]) - len(scelte)
        corpo = "\n".join(righe) or t("ac_visione_vuota", lingua)
        if resto > 0:
            corpo += "\n" + t("ac_visione_altri", lingua, n=resto, da=scelte[-1]["numero"] + 1)
        await interaction.followup.send(corpo[:1990], ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    # ---------------------------------------------------------------- punteggi
    @comando_di_gruppo("torneo", nome="classifica", descrizione="La classifica di un torneo.")
    @app_commands.describe(torneo="Il numero del torneo (lo vedi nell'elenco)")
    async def classifica(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9]) -> None:
        try:
            await servizio.torneo_del_server(torneo, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        lingua = await lingua_interazione(interaction)
        await interaction.response.send_message(testo_classifica(await punteggi.classifica_torneo(torneo), lingua), ephemeral=True,
                                                allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("torneo", nome="risultato", descrizione="Dichiari il risultato del tuo match con uno screenshot.")
    @app_commands.describe(match="Il numero del match", punti_tuoi="I tuoi punti", punti_avversario="I punti del tuo avversario",
                           screenshot="Lo screenshot del punteggio finale")
    async def risultato(self, interaction: discord.Interaction, match: app_commands.Range[int, 1, 10**9],
                        punti_tuoi: app_commands.Range[int, 0, 10_000], punti_avversario: app_commands.Range[int, 0, 10_000],
                        screenshot: discord.Attachment) -> None:
        giocatori = await repo.giocatori_match(match)
        if interaction.user.id not in giocatori:
            return await self._errore(interaction, ErroreAC("ac_match_non_attivo"))
        if len(giocatori) != 2:
            return await self._errore(interaction, ErroreAC("ac_solo_uno_contro_uno"))
        altro = next(g for g in giocatori if g != interaction.user.id)
        immagine = (screenshot.content_type or "").startswith("image/")
        try:
            await punteggi.dichiara_risultato(
                interaction.user.id, match, {str(interaction.user.id): punti_tuoi, str(altro): punti_avversario}, "capitano",
                screenshot.url if immagine else "", interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_risultato_dichiarato"), ephemeral=True)

    @comando_di_gruppo("torneo", nome="conferma", descrizione="Confermi il risultato dichiarato dal tuo avversario.")
    @app_commands.describe(match="Il numero del match")
    async def conferma(self, interaction: discord.Interaction, match: app_commands.Range[int, 1, 10**9]) -> None:
        try:
            await punteggi.conferma_risultato(interaction.user.id, match, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_risultato_confermato"), ephemeral=True)

    @comando_di_gruppo("torneo", nome="contesta", descrizione="Contesti un risultato: decidono i moderatori.")
    @app_commands.describe(match="Il numero del match", motivo="Perché lo contesti")
    async def contesta(self, interaction: discord.Interaction, match: app_commands.Range[int, 1, 10**9],
                       motivo: app_commands.Range[str, 1, 500]) -> None:
        try:
            await punteggi.contesta_risultato(interaction.user.id, match, motivo, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_risultato_contestato"), ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="classifica", descrizione="Pubblica la classifica dal vivo in questo canale.")
    @app_commands.describe(torneo="Il numero del torneo")
    async def classifica_viva(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9]) -> None:
        try:
            await servizio.torneo_del_server(torneo, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        lingua = await lingua_interazione(interaction)
        try:
            messaggio = await interaction.channel.send(testo_classifica(await punteggi.classifica_torneo(torneo), lingua),
                                                       allowed_mentions=NESSUNA_MENZIONE)
        except discord.HTTPException:
            return await self._errore(interaction, ErroreAC("ac_non_inviato"))
        await repo.salva_messaggio_classifica(torneo, messaggio.channel.id, messaggio.id)
        await interaction.response.send_message(t("ac_classifica_pubblicata", lingua), ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="genera", descrizione="Crea i match dagli iscritti: girone o eliminazione.", sottogruppo=SOTTOGRUPPI["admin-torneo match"])
    @app_commands.describe(torneo="Il numero del torneo", formato="Come si affrontano i giocatori")
    async def match_genera(self, interaction: discord.Interaction, torneo: app_commands.Range[int, 1, 10**9],
                           formato: Literal["girone", "eliminazione"]) -> None:
        try:
            n = await punteggi.genera_calendario(torneo, interaction.guild.id, formato)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        nome = scelta_tradotta(formato, await lingua_interazione(interaction)) or formato
        await interaction.response.send_message(await testo_per(interaction, "ac_calendario_creato", n=n, formato=nome), ephemeral=True)

    @comando_di_gruppo("admin-torneo", nome="decidi", descrizione="Decidi un risultato (con il motivo scritto).", sottogruppo=SOTTOGRUPPI["admin-torneo match"])
    @app_commands.describe(match="Il numero del match", giocatore="Uno dei due giocatori", punti_giocatore="I suoi punti",
                           punti_avversario="I punti dell'altro giocatore", motivo="Il motivo della decisione (resta nel registro)")
    async def match_decidi(self, interaction: discord.Interaction, match: app_commands.Range[int, 1, 10**9], giocatore: discord.Member,
                           punti_giocatore: app_commands.Range[int, 0, 10_000], punti_avversario: app_commands.Range[int, 0, 10_000],
                           motivo: app_commands.Range[str, 1, 500]) -> None:
        giocatori = await repo.giocatori_match(match)
        if giocatore.id not in giocatori or len(giocatori) != 2:
            return await self._errore(interaction, ErroreAC("ac_giocatore_non_iscritto", utente=str(giocatore.id)))
        altro = next(g for g in giocatori if g != giocatore.id)
        try:
            await punteggi.decidi_risultato(interaction.user.id, match, {str(giocatore.id): punti_giocatore, str(altro): punti_avversario},
                                            motivo, interaction.guild.id)
        except ErroreAC as e:
            return await self._errore(interaction, e)
        await interaction.response.send_message(await testo_per(interaction, "ac_risultato_deciso"), ephemeral=True)



async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(TorneiCog(bot))
