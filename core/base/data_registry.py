"""
core/base/data_registry.py
==========================
Elenco di tutte le tabelle con dati personali e di server, e di cosa farne:
cancellazione di un utente, esportazione, pulizia di un server uscito da 90
giorni, scadenza delle righe vecchie.
Funzioni coperte: SPEC §19 (NF-04, #75, #19, #37, #46, GDPR-1/2/3)

Una tabella nuova DEVE comparire qui: `tests/test_data_registry.py` legge lo
schema vero e fallisce se ne trova una non dichiarata. Così nessun cog crea una
tabella con dati personali che la cancellazione dimentica.

L'ordine dell'elenco è l'ordine di cancellazione: le tabelle figlie prima
delle madri (voci di un menu prima del menu, iscritti prima del giveaway).
Tutto il testo SQL qui dentro è scritto a mano, mai preso dall'utente.

Regole (decisioni D6 e #46):
- `utente`: che cosa succede alle righe che riguardano la persona quando chiede
  la cancellazione. "cancella" le toglie; "anonimizza" azzera i campi personali
  e tiene il resto (statistiche); "conserva" le lascia (sicurezza, #37);
  "nessuna" se la tabella non riguarda persone.
- `anonimizza_json`: istruzioni SQL (con $1) per i dati di una persona dentro un campo JSON, dove non c'è una colonna
  con il suo ID (messaggi, ban e membri delle copie di backup).
- `conserva_se`: righe che restano comunque (ban e kick: `retain_for_security`).
- `conserva_server_se`: righe che restano solo alla pulizia di un server (uno sban
  programmato: senza, il tempban diventerebbe permanente).
- `dopo_purga_server`: SQL (con $1) eseguito dopo la cancellazione del server, per
  ricostruire ciò che deve sopravvivere (il contatore dei casi).
- Esportazione: solo le righe DELL'utente (`colonne_utente`), mai quelle dove è solo
  autore di un'azione su altri; i campi di altre persone (staff) escono vuoti.
- `server`: che cosa succede alla tabella 90 giorni dopo l'uscita del bot.
- `scadenza`: righe più vecchie di N giorni, tolte dal lavoro giornaliero.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

# L'identità di un utente cancellato. Nessun utente vero ha id 0.
UTENTE_CANCELLATO = 0
TESTO_CANCELLATO = "[cancellato]"

# Giorni di conservazione dopo l'uscita del bot da un server (D6).
GIORNI_DOPO_USCITA = 90

# Tabelle da non dichiarare: dell'infrastruttura, senza dati personali né di server.
TABELLE_ESCLUSE = frozenset({"schema_migrations", "giri_periodici"})

GIORNI_COPIE_PREDEFINITI = 90


def giorni_copie_backup() -> int:
    """Giorni di conservazione delle copie di un server fermo (variabile `BACKUP_COPIE_GIORNI`, di base 90; da 7 a 3650)."""
    try:
        valore = int(os.environ.get("BACKUP_COPIE_GIORNI", "").strip() or GIORNI_COPIE_PREDEFINITI)
    except ValueError:
        return GIORNI_COPIE_PREDEFINITI
    return valore if 7 <= valore <= 3650 else GIORNI_COPIE_PREDEFINITI


GIORNI_COPIE_BACKUP = giorni_copie_backup()

_UTENTE_TESTO = "($1::bigint)::text"


_CODICE_CASO = "(SELECT codice FROM codici_caso WHERE user_id = $1::bigint)"


def _testo_senza_menzione(campo: str) -> str:
    """SQL: il testo `campo` con la menzione dell'utente ($1) sostituita dal suo codice di caso."""
    return (
        "replace(replace(COALESCE(" + campo + ", ''), '<@' || $1::bigint::text || '>', " + _CODICE_CASO + "), "
        "'<@!' || $1::bigint::text || '>', " + _CODICE_CASO + ")"
    )


def _messaggi_senza(elenco: str) -> str:
    """
    SQL: l'elenco di messaggi `elenco` con quelli dell'utente ($1) resi anonimi (D185): autore, id e menzione dell'autore
    diventano il suo codice di caso, il testo resta senza la sua menzione; avatar e allegati vanno via.
    """
    return (
        "(SELECT COALESCE(jsonb_agg(CASE WHEN a.m->>'autore_id' = " + _UTENTE_TESTO + " THEN a.m || jsonb_build_object("
        "'autore', " + _CODICE_CASO + ", 'autore_id', " + _CODICE_CASO + ", 'autore_menzione', " + _CODICE_CASO + ", "
        "'avatar', NULL, 'contenuto', " + _testo_senza_menzione("a.m->>'contenuto'") + ", "
        "'allegati', '[]'::jsonb) ELSE a.m END ORDER BY a.o), '[]'::jsonb) "
        "FROM jsonb_array_elements(" + elenco + ") WITH ORDINALITY AS a(m, o))"
    )


_ANONIMIZZA_COPIE = (
    # chat salvata: «messaggi» è un elenco
    "UPDATE backup_strutture SET dati = jsonb_set(dati, '{messaggi}', " + _messaggi_senza("dati->'messaggi'") + ") "
    "WHERE jsonb_typeof(dati->'messaggi') = 'array' AND dati::text LIKE '%\"autore_id\": ' || $1::bigint::text || '%'",
    # copia del server: «messaggi» è un oggetto canale -> elenco
    "UPDATE backup_strutture SET dati = jsonb_set(dati, '{messaggi}', (SELECT COALESCE(jsonb_object_agg(e.k, "
    + _messaggi_senza("e.v") + "), '{}'::jsonb) FROM jsonb_each(dati->'messaggi') AS e(k, v))) "
    "WHERE jsonb_typeof(dati->'messaggi') = 'object' AND dati::text LIKE '%\"autore_id\": ' || $1::bigint::text || '%'",
    # ban: l'ID resta (serve al server, D169), nome e motivo no
    "UPDATE backup_strutture SET dati = jsonb_set(dati, '{ban}', (SELECT COALESCE(jsonb_agg(CASE WHEN b.x->>'user_id' = "
    + _UTENTE_TESTO + " THEN b.x || jsonb_build_object('nome', '" + TESTO_CANCELLATO + "', 'motivo', NULL) ELSE b.x END "
    "ORDER BY b.o), '[]'::jsonb) FROM jsonb_array_elements(dati->'ban') WITH ORDINALITY AS b(x, o))) "
    "WHERE jsonb_typeof(dati->'ban') = 'array' AND dati::text LIKE '%\"user_id\": ' || $1::bigint::text || '%'",
    # membri: la riga dell'utente va via
    "UPDATE backup_strutture SET dati = jsonb_set(dati, '{membri}', (SELECT COALESCE(jsonb_agg(m.x ORDER BY m.o), '[]'::jsonb) "
    "FROM jsonb_array_elements(dati->'membri') WITH ORDINALITY AS m(x, o) WHERE m.x->>'user_id' <> " + _UTENTE_TESTO + ")) "
    "WHERE jsonb_typeof(dati->'membri') = 'array' AND dati::text LIKE '%\"user_id\": ' || $1::bigint::text || '%'",
)

_IDENTIFICATORE = re.compile(r"^[a-z_][a-z0-9_]*$")
# Libreria dei testi AI fatta con la lore di un server: il tema finisce con "#<id del server>" (cogs/ai/boss.py, dungeon.py).
_LIBRERIA_DEL_SERVER = "tema LIKE ('%#' || $1::bigint::text)"


@dataclass(frozen=True)
class Scadenza:
    """Righe più vecchie di `giorni`, giudicate sulla colonna (o espressione) `colonna`."""

    colonna: str
    giorni: int
    solo_se: str | None = None


@dataclass(frozen=True)
class TabellaDati:
    nome: str
    descrizione: str
    colonne_utente: tuple[str, ...] = ()
    colonne_attore: tuple[str, ...] = ()
    colonna_server: str | None = None
    filtro_server: str | None = None  # SQL con $1, se non basta una colonna
    utente: str = "nessuna"  # cancella | anonimizza | conserva | nessuna
    anonimizza: tuple[tuple[str, str], ...] = ()  # (colonna, espressione SQL)
    anonimizza_json: tuple[str, ...] = ()  # istruzioni SQL con $1 = utente: toglie i suoi dati dentro un campo JSON
    conserva_se: str | None = None  # righe che restano sia per l'utente sia per il server
    conserva_utente_se: str | None = None  # righe che restano solo alla cancellazione di un utente
    conserva_server_se: str | None = None  # righe che restano solo alla pulizia di un server
    dopo_purga_server: str | None = None  # SQL con $1, dopo la cancellazione del server
    filtro_esportazione: str | None = None  # SQL con $1, se non bastano le colonne dell'utente
    esporta: bool = False
    escludi_dall_esportazione: tuple[str, ...] = ()
    server: str = "cancella"  # cancella | conserva
    scadenza: Scadenza | None = None
    gestita_da: str | None = None  # chi già la pulisce, se non il lavoro giornaliero
    azzera_attore: bool | None = None  # None = sì, tranne nelle tabelle di sicurezza ("conserva")
    nota: str = ""
    # derivato
    colonne_tutte: tuple[str, ...] = field(init=False, default=())

    def __post_init__(self) -> None:
        object.__setattr__(self, "colonne_tutte", self.colonne_utente + self.colonne_attore)

    def attori_da_azzerare(self) -> tuple[str, ...]:
        """Colonne in cui l'utente compare come staff, da portare a UTENTE_CANCELLATO."""
        azzera = self.utente != "conserva" if self.azzera_attore is None else self.azzera_attore
        return self.colonne_attore if azzera else ()

    def _conserva_utente(self) -> str | None:
        parti = [p for p in (self.conserva_se, self.conserva_utente_se) if p]
        if not parti:
            return None
        return "(" + ") OR (".join(parti) + ")"

    # ---- SQL (tutto statico: nomi dal registro, valori sempre come parametro) ----
    def _dove_utente(self, colonne: tuple[str, ...]) -> str:
        return " OR ".join(f"{c} = $1" for c in colonne)

    def sql_cancella_utente(self) -> str:
        dove = f"({self._dove_utente(self.colonne_utente)})"
        if self._conserva_utente():
            dove += f" AND NOT COALESCE({self._conserva_utente()}, FALSE)"
        return f"DELETE FROM {self.nome} WHERE {dove}"

    def sql_anonimizza_utente(self) -> str:
        assegnazioni = ", ".join(f"{c} = {valore}" for c, valore in self.anonimizza)
        dove = f"({self._dove_utente(self.colonne_utente)})"
        if self._conserva_utente():
            dove += f" AND NOT COALESCE({self._conserva_utente()}, FALSE)"
        return f"UPDATE {self.nome} SET {assegnazioni} WHERE {dove}"

    def sql_azzera_attore(self, colonna: str) -> str:
        return f"UPDATE {self.nome} SET {colonna} = {UTENTE_CANCELLATO} WHERE {colonna} = $1"

    def sql_conta_conservate(self) -> str:
        if self.utente == "conserva":
            return f"SELECT count(*) FROM {self.nome} WHERE {self._dove_utente(self.colonne_utente)}"
        return (
            f"SELECT count(*) FROM {self.nome} WHERE ({self._dove_utente(self.colonne_utente)}) "
            f"AND COALESCE({self._conserva_utente()}, FALSE)"
        )

    def sql_esporta(self, limite: int, ordine: tuple[str, ...] = ()) -> str:
        """
        Solo le righe dove l'utente è il SOGGETTO. `ordine` (la chiave primaria) rende il
        taglio a `limite` ripetibile; se ne chiede una in più per accorgersi del taglio.
        """
        dove = self.filtro_esportazione or self._dove_utente(self.colonne_utente)
        if not all(_IDENTIFICATORE.match(c) for c in ordine):
            raise ValueError("Colonna d'ordine non valida.")
        ordinamento = ", ".join(ordine) if ordine else "ctid"
        return f"SELECT * FROM {self.nome} WHERE {dove} ORDER BY {ordinamento} LIMIT {int(limite)}"

    def _conserva_server(self) -> str | None:
        parti = [p for p in (self.conserva_se, self.conserva_server_se) if p]
        return "(" + ") OR (".join(parti) + ")" if parti else None

    def _filtro_server(self) -> str | None:
        if self.filtro_server:
            return self.filtro_server
        if self.colonna_server:
            return f"{self.colonna_server} = $1"
        return None

    def sql_cancella_server(self) -> str | None:
        filtro = self._filtro_server()
        if filtro is None or self.server != "cancella":
            return None
        dove = filtro
        if self._conserva_server():
            dove += f" AND NOT COALESCE({self._conserva_server()}, FALSE)"
        return f"DELETE FROM {self.nome} WHERE {dove}"

    def sql_cancella_server_a_lotti(self, lotto: int) -> str | None:
        """Come `sql_cancella_server`, ma toglie al massimo `lotto` righe per volta (si ripete finché ne toglie `lotto`)."""
        grezzo = self.sql_cancella_server()
        if grezzo is None:
            return None
        return _a_lotti(self.nome, grezzo.split(" WHERE ", 1)[1], lotto)

    def sql_scaduti_a_lotti(self, lotto: int) -> str | None:
        """Come `sql_scaduti`, ma toglie al massimo `lotto` righe per volta."""
        grezzo = self.sql_scaduti()
        if grezzo is None:
            return None
        return _a_lotti(self.nome, grezzo.split(" WHERE ", 1)[1], lotto)

    def sql_scaduti(self) -> str | None:
        if self.scadenza is None:
            return None
        s = self.scadenza
        dove = f"{s.colonna} < now() - make_interval(days => $1)"
        if s.solo_se:
            dove += f" AND ({s.solo_se})"
        return f"DELETE FROM {self.nome} WHERE {dove}"


def _a_lotti(nome: str, dove: str, lotto: int) -> str:
    """Una DELETE di al massimo `lotto` righe: in una sola istruzione, così `ctid` non può cambiare tra la scelta e la cancellazione."""
    return f"DELETE FROM {nome} WHERE ctid IN (SELECT ctid FROM {nome} WHERE {dove} LIMIT {int(lotto)})"


def _t(nome: str, descrizione: str, **kw) -> TabellaDati:
    return TabellaDati(nome=nome, descrizione=descrizione, **kw)


# fmt: off
REGISTRO: tuple[TabellaDati, ...] = (
    # ---------------------------------------------------------------- moderazione
    _t("moderation_notes", "Note dello staff su un utente",
       colonne_utente=("user_id",), colonne_attore=("moderator_id",), colonna_server="guild_id",
       utente="cancella", esporta=True),
    _t("moderation_cases", "Casi di moderazione (avvisi, timeout, ban, kick)",
       colonne_utente=("user_id",), colonne_attore=("moderator_id", "revoked_by"), colonna_server="guild_id",
       utente="cancella", conserva_se="retain_for_security", esporta=True,
       nota="ban e kick restano (#37, #46)"),
    _t("moderation_case_counters", "Contatore dei numeri di caso", colonna_server="guild_id",
       dopo_purga_server=(
           "INSERT INTO moderation_case_counters (guild_id, next_number) "
           "SELECT guild_id, max(case_number) + 1 FROM moderation_cases WHERE guild_id = $1 GROUP BY guild_id "
           "ON CONFLICT (guild_id) DO UPDATE SET next_number = "
           "GREATEST(moderation_case_counters.next_number, EXCLUDED.next_number)"
       ),
       nota="ban e kick restano: il contatore riparte dal numero più alto trattenuto"),
    _t("ban_appelli", "Appelli contro i ban manuali (NF-30)",
       colonne_utente=("user_id",), colonne_attore=("deciso_da",), colonna_server="guild_id",
       utente="cancella", esporta=True,
       scadenza=Scadenza("creato_il", 365, solo_se="stato <> 'aperto'"),
       nota="appelli decisi: 365 giorni, poi spariscono; quelli aperti restano"),
    _t("tempban_stato", "Ruoli salvati e invito di un ban temporaneo con rientro o isolamento",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("finisce_il", 30),
       nota="serve solo fino al rientro: 30 giorni dopo la fine non serve più a nessuno"),
    _t("mute_stato", "Mute con ruolo in corso: fine, ruoli tolti da un hardmute",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("finisce_il", 30),
       nota="serve finché il mute dura; senza fine resta finché lo staff non lo toglie"),
    _t("moderation_vocale_sorveglia", "Avvisi dello staff per l'ingresso di un utente in vocale (24 ore)",
       colonne_utente=("user_id",), colonne_attore=("staff_id",), colonna_server="guild_id",
       utente="cancella", esporta=True, scadenza=Scadenza("scade_at", 0),
       nota="dura 24 ore; la riga sparisce quando l'avviso parte"),
    _t("moderation_prove", "Prove allegate a un caso o a una nota (MOD-038)",
       colonne_utente=("user_id",), colonne_attore=("autore_id",), colonna_server="guild_id",
       utente="cancella", scadenza=Scadenza("created_at", 180, solo_se="tipo = 'file'"),
       nota="immagini solo ricodificate; PDF e TXT grezzi, mai aperti, tolti dopo 180 giorni; non si esportano (file di terzi)"),
    _t("allegati_copie", "Copie degli allegati dei messaggi cancellati o modificati (log, D61)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella",
       scadenza=Scadenza("created_at", 30),
       nota="byte in una cartella fuori dal sito, mai aperti; solo immagini pulite, con anteprima ricodificata; "
            "30 giorni (anche le copie dei transcript di ticket e ModMail, origine «ticket» e «modmail», D74); "
            "i file senza riga si tolgono entro un'ora; non si esportano (file di terzi)"),
    _t("moderation_motivi", "Motivi pronti di moderazione del server", colonne_attore=("autore_id",),
       colonna_server="guild_id", nota="testi scelti dallo staff, senza dati degli utenti"),
    _t("moderation_motivi_semina", "Server a cui è già stato dato l'elenco di base dei motivi pronti (D68)",
       colonna_server="guild_id", nota="solo il server e la data, senza dati degli utenti"),
    _t("moderation_slowmode_lungo", "Canali con slowmode lungo gestito dal bot (MOD-099)", colonna_server="guild_id",
       nota="solo canali e secondi, senza dati degli utenti"),
    _t("moderation_slowmode_ultimi", "Ultimo messaggio di ogni utente nei canali con slowmode lungo",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("ultimo_at", 8), nota="serve al massimo 7 giorni (lo slowmode lungo)"),
    _t("automod_action_log", "Azioni dell'automod",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("created_at", 180)),
    _t("automod_violations", "Infrazioni contate dall'automod",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("automod_violazioni_date", "Date delle infrazioni contate dalla scala (finestra in giorni)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("quando", 90)),
    _t("moderation_ruoli_azioni", "Azioni di moderazione concesse a un ruolo", colonne_attore=("dato_da",), colonna_server="guild_id"),
    _t("automod_config", "Configurazione dell'automod", colonna_server="guild_id"),
    _t("automod_advanced_config", "Configurazione avanzata dell'automod", colonna_server="guild_id"),
    _t("automod_regole", "Regole AutoMod del server: condizioni, azioni, contatore",
       colonne_attore=("aggiornata_da",), colonna_server="guild_id"),
    _t("automod_decisioni", "Decisioni chieste allo staff dalle regole AutoMod",
       colonne_utente=("user_id",), colonne_attore=("decisa_da",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("creata_il", 30)),
    _t("automod_pulizie", "Pulizia dei canali a intervalli (AutoMod)", colonne_attore=("creata_da",), colonna_server="guild_id"),
    _t("automod_liste", "Liste con nome dell'AutoMod (parole e domini)", colonna_server="guild_id"),
    _t("automod_escalation_config", "Scala delle punizioni: impostazioni", colonna_server="guild_id"),
    _t("automod_escalation_steps", "Scala delle punizioni: gradini", colonna_server="guild_id"),
    _t("automod_last_synced", "Ultima sincronizzazione delle regole automod", colonna_server="guild_id"),
    # ---------------------------------------------------------------- sicurezza
    _t("security_action_log", "Azioni della suite di sicurezza",
       colonne_attore=("actor_id",), colonna_server="guild_id", utente="conserva",
       scadenza=Scadenza("created_at", 365),
       nota="registro di sicurezza: l'attore resta"),
    _t("security_config", "Configurazione della sicurezza", colonna_server="guild_id"),
    _t("nuke_cases", "Casi di anti-nuke",
       colonne_utente=("actor_id",), colonna_server="guild_id", utente="conserva", server="conserva",
       esporta=True, nota="storico di affidabilità al rientro (#46)"),
    _t("anti_raid_lockdown", "Blocco anti-raid in corso", colonna_server="guild_id"),
    _t("lockdown_config", "Scelte del blocco totale e del panico", colonna_server="guild_id"),
    _t("lockdown_stato", "Blocco totale o panico in corso", colonne_attore=("avviato_da",),
       colonna_server="guild_id", nota="dura quanto il blocco: si cancella allo sblocco"),
    _t("moderation_quarantena", "Quarantena a mano: ruoli da ridare", colonne_utente=("user_id",), colonne_attore=("dato_da",),
       colonna_server="guild_id", utente="cancella", esporta=True),
    _t("moderation_shadowban", "Shadowban in corso: ruoli da ridare", colonne_utente=("user_id",), colonne_attore=("dato_da",),
       colonna_server="guild_id", utente="cancella", esporta=True),
    _t("moderation_shadowban_config", "Ruolo e canali dedicati dello shadowban (nessun dato personale)", colonna_server="guild_id"),
    _t("moderation_nomi", "Storico dei nomi e dei soprannomi (se il server lo accende)", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True, scadenza=Scadenza("quando", 90)),
    _t("moderation_persistenza", "Soprannome e mute vocale da ridare a chi rientra (se il server lo accende)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("quando", 30)),
    _t("moderation_chat_log", "Ultimi messaggi del canale salvati con un caso (se il server lo accende)",
       colonna_server="guild_id", scadenza=Scadenza("creato", 30)),
    _t("moderation_archivio_utente", "Archivio dei messaggi di un utente (3 giorni) legato a un caso (LOG-029)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       escludi_dall_esportazione=("testi_cifrato",),
       nota="resta finché esiste il caso (D121); i 30 giorni partono dalla chiusura del server o dall'azzeramento; "
            "il testo (D122) è cifrato (AES-256-GCM, chiave nel .env, mai nel database), si apre solo dal pannello per lo staff "
            "di moderazione e non si esporta (contiene anche chi ha risposto); base giuridica: sicurezza e moderazione "
            "del server (GDPR art. 6.1.f), conservato quanto il caso"),
    _t("log_messaggi_testi", "Testo dei messaggi dei canali registrati, cifrato, finestra di 7 giorni (LOG-029, D122)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella",
       scadenza=Scadenza("creato", 7),
       nota="solo cifrato (AES-256-GCM, chiave LOG_TESTI_KEY nel .env, mai nel database); 7 giorni a scorrimento e al massimo "
            "20.000 righe per server; allegati solo nome, tipo e peso (D74); non si esporta; base giuridica: sicurezza e "
            "moderazione del server (GDPR art. 6.1.f); la cancellazione su richiesta toglie le righe dell'utente"),
    _t("lockdown_ruoli", "Permessi tolti ai ruoli durante il blocco", colonna_server="guild_id"),
    _t("lockdown_canali", "Permessi di @everyone prima del blocco, per canale", colonna_server="guild_id",
       nota="si cancella allo sblocco"),
    _t("global_ban_direction", "Direzione del ban globale per server", colonna_server="guild_id"),
    _t("global_ban_log", "Ban propagati tra server",
       colonne_utente=("user_id",), utente="conserva", server="conserva", esporta=True,
       nota="storico di sicurezza (#46)"),
    _t("global_ban_episodi", "Tentativi di propagare un ban, con punteggio di affidabilità (blocco A)",
       colonne_utente=("user_id",), colonna_server="source_guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("creato_il", 90), nota="serve al ritmo dei ban e alle conferme tra server"),
    _t("spam_trap_config", "Configurazione della trappola spam", colonna_server="guild_id"),
    _t("spam_trap_incidents", "Incidenti della trappola spam con trascrizione",
       colonne_attore=("invite_creator_id",), colonna_server="guild_id", utente="conserva",
       scadenza=Scadenza("created_at", 180), nota="prova di sicurezza; la trascrizione scade a 180 giorni"),
    _t("spam_trap_join_invites", "Inviti usati da chi è entrato",
       colonne_utente=("user_id",), colonne_attore=("invite_creator_id",), colonna_server="guild_id",
       utente="conserva", esporta=True, scadenza=Scadenza("joined_at", 180)),
    _t("spam_trap_message_index", "Indice dei messaggi per la trappola spam",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella",
       scadenza=Scadenza("created_at", 30), nota="serve solo alla pulizia dei 30 giorni dopo un ban"),
    _t("spam_trap_appeals", "Ricorsi alla trappola spam",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="conserva", esporta=True),
    _t("verify_attempts", "Tentativi di verifica",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("attempted_at", 90)),
    _t("verify_eventi", "Ingressi, uscite e captcha inviati della verifica (statistiche)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella",
       scadenza=Scadenza("at", 90)),
    _t("verify_blacklist", "Utenti esclusi dalla verifica",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="conserva", server="conserva",
       esporta=True),
    _t("verify_whitelist", "Utenti esentati dalla verifica",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("verify_config", "Configurazione della verifica", colonna_server="guild_id"),
    # ---------------------------------------------------------------- log
    _t("event_log", "Registro eventi unificato",
       colonne_utente=("target_user_id", "actor_id"), colonna_server="guild_id", utente="anonimizza",
       anonimizza=(("target_user_id", "CASE WHEN target_user_id = $1 THEN NULL ELSE target_user_id END"),
                   ("actor_id", "CASE WHEN actor_id = $1 THEN NULL ELSE actor_id END"),
                   ("details", "'{}'::jsonb")),
       conserva_se="event_type IN ('ban', 'tempban', 'softban', 'kick', 'spam_trap_ban', 'spam_trap_kick', 'isolamento')",
       filtro_esportazione=("target_user_id = $1 OR (actor_id = $1 AND "
                            "(target_user_id IS NULL OR target_user_id = actor_id))"),
       escludi_dall_esportazione=("details",),
       esporta=True, gestita_da="core/log/event_log_retention.py (30 giorni, 180 con il premium)"),
    _t("log_ignora", "Canali, utenti e prefissi ignorati dai log", colonna_server="guild_id"),
    _t("log_eventi_spenti", "Eventi di log spenti dal server", colonna_server="guild_id"),
    _t("log_rotte", "Canale scelto per un singolo evento di log (LOG-016)", colonna_server="guild_id"),
    _t("log_formati", "Testo scritto dal server per un evento di log (LOG-026)", colonna_server="guild_id"),
    _t("log_istantanee_righe", "Messaggi di una istantanea di canale sul pannello web (LOG-028)",
       colonne_utente=("author_id",), colonna_server="guild_id", utente="anonimizza", esporta=True,
       anonimizza=(("author_id", "NULL"), ("autore_nome", _CODICE_CASO), ("testo", _testo_senza_menzione("testo"))),
       nota="solo testo e nomi dei file, mai i file; spariscono con l'istantanea (al massimo 7 giorni). Chi chiede la "
            "cancellazione resta con il suo codice di caso al posto del nome (D185)"),
    _t("log_istantanee", "Istantanee di canale consultabili sul pannello web: solo l'impronta del link (LOG-028)",
       colonne_attore=("creata_da",), colonna_server="guild_id", scadenza=Scadenza("scade_il", 0),
       nota="scade da sola; chi l'ha creata resta come autore finché dura"),
    _t("output_channels", "Canali di destinazione dei log e degli avvisi", colonna_server="guild_id"),
    _t("progress_missioni", "Avanzamento delle missioni del giorno", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True, scadenza=Scadenza("giorno", 30)),
    _t("progress_serie", "Serie di giorni di fila con la ricompensa giornaliera", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True),
    _t("progress_traguardi", "Traguardi ottenuti", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True),
    _t("progress_server_riscatti", "Premi delle missioni di tutto il server già riscossi", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True, scadenza=Scadenza("settimana", 30)),
    _t("progress_stagione", "Livelli del pass di 90 giorni (XP e premi riscossi)", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True, scadenza=Scadenza("make_date(left(stagione, 4)::int, right(stagione, 2)::int, 1)", 400)),
    _t("log_forum_viste", "Forum scelto per la vista dei log per canale o per caso", colonna_server="guild_id"),
    _t("log_forum_post", "Post del forum dei log di ogni canale o caso", colonna_server="guild_id"),
    _t("guild_config_history", "Storico delle modifiche alla configurazione",
       colonne_attore=("changed_by",), colonna_server="guild_id", scadenza=Scadenza("created_at", 365)),
    _t("command_usage", "Ultimo comando usato per server e utente",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("used_at", 90), gestita_da="core/repositories/command_usage_repo.py (anche)"),
    _t("eval_shell_log", "Registro di eval e shell del proprietario",
       colonne_attore=("executor_id",), utente="conserva", server="conserva",
       nota="registro di controllo del proprietario"),
    _t("hot_patch_log", "Registro degli aggiornamenti a caldo del proprietario",
       colonne_attore=("applied_by",), utente="conserva", server="conserva",
       nota="registro di controllo del proprietario"),
    # ---------------------------------------------------------------- livelli e economia
    _t("leveling_totals", "XP, monete e livello",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("leveling_activity", "XP e monete per periodo",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("leveling_settings", "Impostazioni dei livelli", colonna_server="guild_id"),
    _t("leveling_reazioni", "Reazioni messe e ricevute (XP e classifica)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("leveling_ruoli_classifica", "Ruoli dati ai primi della classifica", colonna_server="guild_id"),
    _t("guild_card_sfondi", "Sfondo predefinito delle card del server", colonna_server="guild_id",
       escludi_dall_esportazione=("immagine",), nota="L'immagine l'ha caricata l'admin: si esporta solo la data."),
    _t("guild_coin_images", "Immagine della moneta del server", colonna_server="guild_id"),
    _t("economia_accrediti_iniziali", "Saldo di partenza già dato (ECO-002)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_giochi_stat", "Partite, vincite e perdite nei giochi con le monete (ECO-115)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_inventario", "Oggetti del negozio posseduti (ECO-058)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_lasciti", "Monete lasciate in un canale (ECO-052)",
       colonne_utente=("user_id", "preso_da"), colonna_server="guild_id", utente="cancella",
       scadenza=Scadenza("scade_at", 30)),
    _t("economia_eventi", "Eventi di monete in un canale (ECO-057)",
       colonne_attore=("avviato_da",), colonna_server="guild_id", scadenza=Scadenza("avviato_at", 90, solo_se="NOT attivo")),
    _t("economia_pause", "Pause tra un'azione e l'altra dell'economia (ECO-030)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", scadenza=Scadenza("ultima_at", 30)),
    _t("economia_lavoro", "Turni di lavoro fatti (ECO-029)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_duelli", "Storico dei duelli con posta in monete (ECO-106)",
       colonne_utente=("vincitore", "perdente"), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("giocato_at", 365)),
    _t("economia_creature", "Creature di fantasia comprate al negozio (ECO-101)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_lotte_creature", "Storico degli scontri tra creature con posta in monete (ECO-101)",
       colonne_utente=("vincitore", "perdente"), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("giocata_at", 365)),
    _t("economia_partite_aperte", "Partite a più passi in corso, con la puntata già tolta (ECO-088)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", scadenza=Scadenza("scade_at", 1)),
    _t("fun_auto_foto", "Foto delle auto da collezione: solo la copia PNG ricodificata, mai l'originale (FUN-017, D74)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=False,
       nota="immagine binaria: si cancella con l'utente, non si esporta"),
    _t("fun_auto_garage", "Garage delle auto da collezione (FUN-017)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("tela_pixel", "Pixel della tela del server, con chi li ha messi (FUN-013, FUN-014)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="anonimizza", anonimizza=(("user_id", "0"),), esporta=True,
       nota="il pixel resta sulla tela, senza più l'autore"),
    _t("tela_utenti", "Pausa, pixel messi e blocco di ogni persona sulla tela (FUN-013, FUN-014)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", conserva_se="bloccato", esporta=True,
       nota="chi è bloccato dallo staff resta registrato (sicurezza)"),
    _t("tela_impostazioni", "Impostazioni della tela di pixel del server", colonna_server="guild_id"),
    _t("fun_battaglie_stat", "Battaglie a turni vinte e perse (FUN-019)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_canali_monete", "Canali dove i messaggi danno monete (ECO-033)", colonna_server="guild_id"),
    _t("economia_msg_giorno", "Monete da messaggi prese oggi (ECO-033)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", scadenza=Scadenza("giorno", 3)),
    _t("economia_stipendi", "Stipendi e tasse per ruolo (ECO-034)", colonna_server="guild_id"),
    _t("economia_negozio_conf", "Impostazioni del negozio avanzato: rotazione (ECO-075)", colonna_server="guild_id"),
    _t("economia_offerte", "Offerte lampo del negozio (ECO-076)", colonne_attore=("creata_da",), colonna_server="guild_id",
       scadenza=Scadenza("scade_at", 7)),
    _t("economia_premi_giorno", "Premi del giorno di quiz e impiccato, per il tetto giornaliero (ECO-113)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", scadenza=Scadenza("giorno", 3)),
    _t("economia_profilo_righe", "Righe del profilo scelte dall'utente (ECO-152)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_comandi_guadagno", "Comandi di guadagno creati dal server (ECO-039)",
       colonne_attore=("creato_da",), colonna_server="guild_id"),
    _t("economia_mercato", "Annunci del mercato tra utenti (ECO-074)", colonne_utente=("venditore",), colonna_server="guild_id",
       utente="cancella", esporta=True, scadenza=Scadenza("scade_at", 30)),
    _t("economia_mercato_offerte", "Offerte sugli annunci del mercato (ECO-074)", colonne_utente=("offerente",),
       filtro_server="annuncio_id IN (SELECT id FROM economia_mercato WHERE guild_id = $1)", utente="cancella", esporta=True),
    _t("economia_animali_incontri", "Incontri tra animali di un giorno (ECO-129)", colonna_server="guild_id", scadenza=Scadenza("giorno", 7)),
    _t("economia_pesca_profilo", "Profilo di pesca: abilità, perle, attrezzi (ECO-135, 137)", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_pesca_stagione", "Punti del pass stagionale di pesca (ECO-136)", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_pesca_storico", "Storico di pescato e venduto (ECO-141)", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True, scadenza=Scadenza("quando", 30)),
    _t("economia_gettoni", "Gettoni, la moneta globale dell'utente (ECO-018)", colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("economia_casa", "Mobili della casa dell'utente (ECO-087)", colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("economia_diretta", "Serie della diretta (ECO-045)", colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_fattoria", "Orto dell'utente (ECO-146)", colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_personaggi", "Missioni dei personaggi fatte oggi (ECO-142)", colonne_utente=("user_id",), colonna_server="guild_id",
       utente="cancella", scadenza=Scadenza("giorno", 30)),
    _t("economia_borsa_prezzi", "Prezzi della borsa finta, uguali per tutti (ECO-084)"),
    _t("economia_borsa", "Titoli della borsa finta posseduti (ECO-084)", colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_borsa_ordini", "Ordini automatici della borsa finta (ECO-085)", colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_autovendita", "Regole di vendita automatica (ECO-083)", colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_chat_eventi", "Eventi in chat: codice, bonus e raro (ECO-054, 056, 145)", colonne_utente=("preso_da",), colonne_attore=("creato_da",),
       colonna_server="guild_id", utente="anonimizza", anonimizza=(("preso_da", "0"),), scadenza=Scadenza("scade_at", 7)),
    _t("economia_bonus_tempo", "Bonus a tempo di lavoro e premio (ECO-056, 144)", colonne_utente=("user_id",), colonna_server="guild_id",
       utente="cancella", scadenza=Scadenza("fino", 7)),
    _t("economia_eventi_conf", "Canale degli eventi casuali (ECO-144)", colonna_server="guild_id"),
    _t("economia_ricette", "Ricette per creare oggetti (ECO-078)", colonna_server="guild_id"),
    _t("economia_ricette_ingredienti", "Ingredienti delle ricette (ECO-078)",
       filtro_server="ricetta_id IN (SELECT id FROM economia_ricette WHERE guild_id = $1)"),
    _t("economia_stipendi_giro", "Giri automatici degli stipendi (ECO-035)", colonna_server="guild_id",
       scadenza=Scadenza("giorno", 7)),
    _t("economia_potenziamenti", "Potenziamenti personali del lavoro e del premio (ECO-081)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_rimborsi", "Punto da cui si misurano le perdite per il rimborso (ECO-117)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella"),
    _t("economia_lotteria_biglietti", "Biglietti della lotteria giornaliera (ECO-118)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("giorno", 8)),
    _t("economia_lotteria_estrazioni", "Registro delle estrazioni della lotteria (ECO-121)",
       colonne_utente=("vincitore",), colonna_server="guild_id", utente="cancella", scadenza=Scadenza("estratta_at", 90)),
    _t("economia_animali", "Animali da accudire (ECO-122)",
       colonne_utente=("user_id",), colonne_attore=("ex_proprietario",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_animali_posti", "Posti in più per gli animali (ECO-124)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_pesci", "Deposito dei pesci (ECO-133)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_pesci_visti", "Specie di pesci viste (ECO-134)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_pesca_giorno", "Punti di pesca del giorno (ECO-138)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", scadenza=Scadenza("giorno", 3)),
    _t("economia_depositi", "Deposito vincolato (ECO-005)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("reputazione_impostazioni", "Impostazioni della reputazione (LIV-076)", colonna_server="guild_id"),
    _t("reputazione_punti", "Punti reputazione di ogni membro",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("reputazione_registro", "Chi ha dato o tolto reputazione, e quando (90 giorni)",
       colonne_utente=("a_id", "da_id"), colonna_server="guild_id", utente="cancella", esporta=True,
       filtro_esportazione="a_id = $1 OR da_id = $1", scadenza=Scadenza("creato", 90)),
    _t("reputazione_pausa", "Ultima volta che un membro ha dato reputazione",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella"),
    _t("reputazione_premi", "Ruoli dati a soglie di reputazione", colonna_server="guild_id"),
    _t("voto_impostazioni", "Premio del voto al bot scelto dal server (LIV-019)", colonna_server="guild_id"),
    _t("voti", "Voti al bot ricevuti dal sito di elenchi (30 giorni)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, server="conserva",
       scadenza=Scadenza("ricevuto_at", 30), nota="Il voto è al bot, non a un server: resta quando un server è cancellato."),
    _t("voto_utenti", "Server dove riscattare da solo il premio del voto (ECO-049)",
       colonne_utente=("user_id",), colonna_server="auto_guild", utente="cancella", esporta=True),
    _t("voto_bonus", "Bonus XP attivo dopo un voto", colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("fino_a", 2)),
    _t("economia_blocchi", "Utenti bloccati da una persona (ECO-155)",
       colonne_utente=("user_id", "bloccato_id"), utente="cancella", esporta=True),
    _t("economia_amici", "Amici dell'economia (ECO-154)",
       colonne_utente=("a", "b"), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_matrimoni", "Matrimoni tra utenti (ECO-153)",
       colonne_utente=("a", "b"), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_prestigio", "Livello di prestigio (ECO-148)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_movimenti", "Storico personale dei movimenti di monete (ECO-007)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True, scadenza=Scadenza("at", 30)),
    _t("economia_premi_periodici", "Ultima riscossione dei premi settimanale e mensile (ECO-026)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("leveling_xp_rules", "Regole dei moltiplicatori XP", colonna_server="guild_id"),
    _t("leveling_copie_righe", "Righe delle copie di sicurezza degli XP",
       colonne_utente=("user_id",), filtro_server="copia_id IN (SELECT id FROM leveling_copie WHERE guild_id = $1)",
       utente="cancella", esporta=True),
    _t("leveling_copie_attivita", "XP di mese e settimana delle copie di sicurezza",
       colonne_utente=("user_id",), filtro_server="copia_id IN (SELECT id FROM leveling_copie WHERE guild_id = $1)",
       utente="cancella", esporta=True),
    _t("leveling_copie", "Copie di sicurezza degli XP (30 giorni)",
       colonna_server="guild_id", colonne_attore=("autore_id",), scadenza=Scadenza("scade_il", 0)),
    _t("level_reward_roles", "Ruoli premio per livello", colonna_server="guild_id"),
    _t("user_language", "Lingua personale (italiano o inglese)",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("user_app_notes", "Note e liste personali di iYokai App",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("user_app_bookmarks", "Segnalibri di iYokai App (testo e link dei messaggi salvati)",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("user_app_replies", "Risposte salvate di iYokai App",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("user_app_settings", "Impostazioni personali di iYokai App",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("user_app_history", "Storico dei propri comandi (solo se acceso dall'utente)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("used_at", 90),
       nota="Si salva solo se l'utente lo accende; al massimo 100 righe a persona."),
    _t("user_app_playlists", "Playlist personali di iYokai App",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("desktop_tokens", "Dispositivi collegati a iYokai Desktop: nome, ambiti, ultimo uso (si conserva solo l'impronta del token)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, escludi_dall_esportazione=("token_hash",),
       scadenza=Scadenza("scade_il", 1), nota="il token in chiaro non si salva: non si può esportare; vale 90 giorni"),
    _t("desktop_licenze", "Licenza di iYokai Desktop dell'account: piano, stato e limite dei dispositivi",
       colonne_utente=("user_id",), colonne_attore=("aggiornata_da",), utente="conserva", esporta=True,
       nota="misura contro gli abusi come user_blacklist: l'oblio non toglie una revoca"),
    _t("desktop_accoppiamenti", "Codici brevi con cui un programma iYokai Desktop si collega (valgono 5 minuti)",
       colonne_utente=("user_id",), utente="cancella", esporta=False, scadenza=Scadenza("scade_il", 1),
       nota="Solo l'impronta del codice e del token; la riga sparisce quando il programma ritira l'esito."),
    _t("hub_canali", "Hub degli streamer: il canale collegato (Kick) e la scelta di comparire nella sezione iYokai",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("hub_preferiti", "Hub degli streamer: i canali preferiti della persona",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("clip", "Clip caricate da iYokai Desktop: titolo, gioco e gli ID del messaggio nel canale archivio (il video sta su Discord)",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       nota="Il file è un allegato nel canale archivio del server del bot: cancellare i dati toglie le righe, il messaggio resta nell'archivio finché non lo si toglie (pagina della clip o a mano)."),
    _t("clip_condivisioni", "Clip condivise in un server (ID dei messaggi del bot)",
       colonna_server="guild_id", utente="nessuna", esporta=False),
    _t("clip_segnalazioni", "Segnalazioni «qualità troppo bassa» sulle clip (una per persona)",
       colonne_utente=("user_id",), utente="cancella", esporta=False),
    _t("clip_connettori", "Account social collegati per l'invio automatico delle clip (token cifrato)",
       colonne_utente=("user_id",), utente="cancella", esporta=False, escludi_dall_esportazione=("token_cifrato",)),
    # ---------------------------------------------------------------- tornei e iYokai AC (D164): i figli prima dei padri
    _t("ac_oggetti", "iYokai AC: dove sta il video di un pezzo caricato su richiesta dei moderatori (chiave nello spazio S3, dimensione, impronte)",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)",
       nota="L'oggetto nello spazio del server lo cancella il giro dei tornei alla fine della revisione."),
    _t("tornei_spazi", "Tornei: lo spazio S3 scelto dal server per le registrazioni (indirizzo, bucket; chiave e segreto cifrati)",
       colonne_attore=("impostato_da",), colonna_server="guild_id", utente="nessuna", esporta=False,
       escludi_dall_esportazione=("chiave_cifrata", "segreto_cifrato")),
    _t("ac_caricamenti", "iYokai AC: i pezzi di registrazione caricati su richiesta dei moderatori (solo impronta e se coincide, mai il video)",
       utente="nessuna", esporta=False, scadenza=Scadenza("created_at", 90),
       filtro_server="richiesta_id IN (SELECT r.id FROM ac_richieste_registrazione r JOIN tornei_match m ON m.id = r.match_id "
                     "JOIN tornei t ON t.id = m.torneo_id WHERE t.guild_id = $1)",
       nota="Si cancella insieme alla richiesta della persona."),
    _t("ac_richieste_registrazione", "iYokai AC: richieste di registrazione di un match (chi la chiede, motivo, scadenza, stato)",
       colonne_utente=("user_id",), colonne_attore=("richiesta_da",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 90),
       filtro_server="match_id IN (SELECT m.id FROM tornei_match m JOIN tornei t ON t.id = m.torneo_id WHERE t.guild_id = $1)"),
    _t("ac_impronte", "iYokai AC: impronta SHA-256 di ogni pezzo di registrazione chiuso durante un match (il video resta sul PC del giocatore)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 90),
       filtro_server="match_id IN (SELECT m.id FROM tornei_match m JOIN tornei t ON t.id = m.torneo_id WHERE t.guild_id = $1)"),
    _t("ac_segnalazioni", "iYokai AC: segnalazioni ai partner del torneo (solo con il consenso della persona, dati minimi)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 90),
       filtro_server="verdetto_id IN (SELECT v.id FROM ac_verdetti v JOIN tornei_match m ON m.id = v.match_id "
                     "JOIN tornei t ON t.id = m.torneo_id WHERE t.guild_id = $1)",
       nota="Il payload contiene solo l'esito e le categorie dei segnali, mai i nomi dei programmi."),
    _t("ac_verdetti", "iYokai AC: verdetti e segnali raccolti durante un match, con il consenso della persona",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 90),
       filtro_server="match_id IN (SELECT m.id FROM tornei_match m JOIN tornei t ON t.id = m.torneo_id WHERE t.guild_id = $1)"),
    _t("ac_nonce", "iYokai AC: nonce monouso del rapporto firmato (solo l'impronta, scade in pochi minuti; si tiene 8 giorni per il rapporto di pulizia tardivo)",
       colonne_utente=("user_id",), utente="cancella", scadenza=Scadenza("created_at", 1),
       nota="Non contiene il nonce, solo la sua impronta SHA-256."),
    _t("ac_build", "iYokai AC: build del programma fatte per un torneo e un giocatore (impronte dei file, chiave pubblica della build, "
                   "impronta del segreto; il segreto non resta sul server)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 120),
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)"),
    _t("ac_sessioni", "iYokai AC: chiave pubblica del torneo nata nel servizio del giocatore (vale solo per quel torneo, si toglie alla pulizia)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 120),
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)"),
    _t("ac_tpm_attivazioni", "iYokai AC: chiave di attestazione (AIK) effimera del TPM della sessione da legare all'EK (nome della AIK, impronta dell'EK, impronta del segreto monouso, scadenza, quando è stata attivata)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 120),
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)",
       nota="Del segreto solo lo SHA-256; dell'EK solo lo SHA-256 del blob pubblico. Si toglie alla pulizia e con la sessione nuova."),
    _t("ac_pulizie", "iYokai AC: rapporto finale della pulizia (copie dei file dell'AC trovate sui dischi, quanti file tolti)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 90),
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)",
       nota="I percorsi hanno il nome dell'utente di Windows nascosto (\\Users\\*\\)."),
    _t("ac_driver_varianti", "iYokai AC: riserva globale delle varianti del driver attestate (impronta, lotto, attiva o ritirata)",
       server="conserva", nota="Nessun dato di persone né di server."),
    _t("ac_richieste_build", "iYokai AC: build chieste per un torneo e un giocatore, in coda finché il costruttore non le fa",
       colonne_utente=("user_id",), utente="cancella", scadenza=Scadenza("created_at", 30),
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)"),
    _t("ac_domande", "iYokai AC: domande a sorpresa del server al servizio del giocatore (sfida casuale, esito e millisecondi di risposta)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 30),
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)"),
    _t("ac_manomissioni", "iYokai AC: tentata manomissione dell'anticheat in un torneo (causa e impronte coinvolte)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 120),
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)"),
    _t("ac_profili_scheda", "iYokai AC: profili di riferimento per modello di scheda madre e versione del BIOS (impronte delle tavole ACPI e registri, nessun dato di persone)",
       server="conserva", nota="Si riempie con i rapporti puliti; non contiene ID di utenti né di server."),
    _t("ac_profili_campioni", "iYokai AC: chi ha contribuito a un profilo di scheda (una riga per persona e variante), perché un profilo conti persone e non rapporti",
       colonne_utente=("user_id",), utente="cancella", esporta=True, server="conserva",
       nota="Solo chi e quale variante: nessun contenuto del rapporto."),
    _t("ac_confronti", "iYokai AC: impronte di hardware (DSN, MAC, seriali, forma dei dispositivi di input, firmware) scheda madre, RAM e monitor per trovare cloni e schede modificate tra PC diversi",
       colonne_utente=("user_id",), utente="cancella", esporta=True, server="conserva", scadenza=Scadenza("visto", 90),
       nota="DSN, MAC e seriali solo come HMAC-SHA256 con la chiave segreta del server (AC_CONFRONTI_CHIAVE), mai lo SHA-256 del PC; poi OUI e numeri di forma."),
    _t("ac_hwid", "iYokai AC: impronte degli identificativi del PC di una persona (EK del TPM, seriali e UUID SMBIOS, dischi, MAC, RAM, monitor, modelli dei pezzi, contaore dei dischi, MachineGuid, data di installazione di Windows) per vedere HWID cambiati o falsificati tra una sessione e l'altra",
       colonne_utente=("user_id",), utente="cancella", esporta=True, server="conserva", scadenza=Scadenza("visto", 90),
       nota="Solo HMAC-SHA256 con la chiave segreta del server (AC_CONFRONTI_CHIAVE), mai i valori del PC; più il tipo di TPM e i numeri dei contaore."),
    _t("ac_ban", "iYokai AC: chi è bannato dai tornei con l'anticheat (ID, motivo, date, account collegato) (D232)",
       colonne_utente=("user_id",), colonne_attore=("creato_da", "collegato_a"), utente="conserva", server="conserva", esporta=True,
       escludi_dall_esportazione=("collegato_a",),
       nota="resta anche dopo la cancellazione dei dati: sicurezza dei tornei, come ban_vita (D183); lo toglie il proprietario"),
    _t("ac_ban_pezzi", "iYokai AC: impronte dei PC di chi è bannato dall'anticheat (D232)",
       colonne_utente=("user_id",), utente="conserva", server="conserva", esporta=True, escludi_dall_esportazione=("valore",),
       nota="solo HMAC-SHA256 con la chiave del server; si cancellano quando il ban viene tolto"),
    _t("ac_ban_eventi", "iYokai AC: storico dei ban dell'hardware: ban, PC nuovi, tentativi, sblocchi (D232)",
       colonne_utente=("user_id",), utente="conserva", server="conserva", esporta=True, escludi_dall_esportazione=("dettaglio",),
       nota="resta per la sicurezza dei tornei; mai l'indirizzo IP"),
    # La riga serve per trovare il post: si segna, e al giro dopo il bot toglie post e riga (core/backup/copia_server.py).
    _t("copie_server", "Copie di un server: il suo post nel forum dell'owner e l'ultima copia mandata (D234)", colonna_server="guild_id",
       server="conserva", dopo_purga_server="UPDATE copie_server SET da_togliere = true WHERE guild_id = $1"),
    _t("ac_whitelist", "iYokai AC: whitelist: chi il ban dell'hardware non ferma, in un server o ovunque, e chi l'ha deciso (D233)",
       colonne_utente=("user_id",), colonne_attore=("deciso_da",), utente="conserva", esporta=True,
       nota="senza questa riga il ban tornerebbe a valere; si cancella con un ban nuovo o quando il bot esce dal server"),
    _t("ac_ban_fidati", "iYokai AC: le persone di fiducia che possono togliere un ban e cambiare la whitelist in tutti i server (D233)",
       colonne_utente=("user_id",), colonne_attore=("aggiunto_da",), utente="conserva", server="conserva", esporta=True,
       nota="le sceglie e le toglie il proprietario del bot"),
    _t("ac_varianti_torneo", "iYokai AC: impronte SHA-256 delle varianti del programma valide per un torneo, con la finestra di validità",
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)", nota="Nessun dato di persone."),
    _t("ac_consensi", "iYokai AC: consensi dati e revocati per ogni torneo (chi, cosa, quando, versione dell'informativa)",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)",
       nota="Si aggiunge soltanto: accettare e revocare sono due righe. Si cancella solo su richiesta della persona."),
    _t("tornei_risultati", "Tornei: il risultato di un match (punteggi, fonte, chi l'ha dichiarato, confermato, contestato o deciso e il motivo)",
       colonne_attore=("dichiarato_da", "confermato_da", "contestato_da", "deciso_da"),
       filtro_server="match_id IN (SELECT m.id FROM tornei_match m JOIN tornei t ON t.id = m.torneo_id WHERE t.guild_id = $1)",
       nota="I punteggi sono dei giocatori del match: chi cancella i dati toglie il suo nome dalle azioni, il risultato resta per la classifica."),
    _t("tornei_match_giocatori", "Tornei: i giocatori attesi in un match",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       filtro_server="match_id IN (SELECT m.id FROM tornei_match m JOIN tornei t ON t.id = m.torneo_id WHERE t.guild_id = $1)"),
    _t("tornei_match", "Tornei: i match (nome, stato, inizio e fine)",
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)"),
    _t("tornei_esclusi", "Tornei con l'AC: chi è uscito da un torneo (anticheat rifiutato o manomesso) e per colpa di chi, se è uscito con la squadra",
       colonne_utente=("user_id",), colonne_attore=("squadra_di",), utente="cancella", esporta=True,
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)", nota="Non è un ban: vale solo per quel torneo (D164, D197)."),
    _t("tornei_ammissioni", "Tornei con l'AC: i ritardatari ammessi a mano dallo staff dopo il giro dei 10 minuti (chi li ha ammessi e quando)",
       colonne_utente=("user_id",), colonne_attore=("staff_id",), utente="cancella", esporta=True,
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)", nota="Lo storico dell'ammissione (D201): la persona può cancellarlo, il torneo no."),
    _t("tornei_piattaforme_storico", "Tornei: le correzioni a mano della piattaforma di un giocatore (da quale a quale, chi e quando)",
       colonne_utente=("user_id",), colonne_attore=("staff_id",), utente="cancella", esporta=True,
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)", nota="Lo storico della correzione (D202): la persona può cancellarlo, il torneo no."),
    _t("tornei_account_tipi", "Tornei: i tipi di account di gioco collegati al profilo Discord (per esempio xbox, steam), letti solo con il permesso OAuth «connections»",
       colonne_utente=("user_id",), utente="cancella", esporta=True, server="conserva",
       nota="solo i tipi, mai nomi, ID o token; lo staff dei tornei li vede come indizio, nessuna decisione automatica (D202); si cancella con «Dimentica»"),
    _t("tornei_sessioni_reg", "Tornei con l'AC: la registrazione cifrata dell'intera sessione di un giocatore (stato, catena, chiave avvolta, scadenza)",
       colonne_utente=("user_id",), utente="conserva", esporta=True, escludi_dall_esportazione=("chiave_avvolta", "ultima_catena"),
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)",
       gestita_da="core/tornei/tornei_sessione_servizio.py pulisci (alla fine della finestra di revisione: pezzi dal disco e riga)",
       nota="Prova per la revisione del torneo: resta fino a `scade_il` anche se la persona chiede la cancellazione, poi si cancella tutto."),
    _t("tornei_sessioni_pezzi", "Tornei con l'AC: i pezzi della registrazione (numero, dimensione, impronte e firma; il video sta cifrato sul disco)",
       filtro_server="sessione_id IN (SELECT s.id FROM tornei_sessioni_reg s JOIN tornei t ON t.id = s.torneo_id WHERE t.guild_id = $1)",
       gestita_da="core/tornei/tornei_sessione_servizio.py pulisci (si cancellano con la sessione)", nota="Nessun dato di persone: solo impronte."),
    _t("tornei_iscritti", "Tornei: chi si è iscritto",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)"),
    _t("tornei_codici", "Tornei: impronta dei codici di ingresso generati dagli admin (il codice in chiaro non si salva)",
       colonne_attore=("creato_da",), filtro_server="torneo_id IN (SELECT id FROM tornei WHERE guild_id = $1)",
       scadenza=Scadenza("scade_il", 1)),
    _t("tornei", "Tornei del server (nome, gioco, regole, stato, partner scelto)",
       colonne_attore=("organizzatore_id",), colonna_server="guild_id"),
    _t("desktop_prefs", "Avvisi di iYokai Desktop: menzioni e parole chiave",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("app_web_iscrizioni", "Dispositivi che ricevono le notifiche dell'app web (indirizzo dato dal browser e chiavi per cifrare)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, escludi_dall_esportazione=("indirizzo", "chiave", "segreto", "sessione"),
       scadenza=Scadenza("vista_il", 90),
       nota="l'indirizzo è di Apple, Google, Mozilla o Microsoft; va via con «Spegni», con «Esci» o dopo 90 giorni senza aprire l'app"),
    _t("desktop_eventi", "Menzioni, risposte e parole chiave mandate a iYokai Desktop (testo breve)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, scadenza=Scadenza("created_at", 90),
       nota="Solo se la persona accende gli avvisi; contiene un testo breve di altre persone; al massimo 500 righe a persona."),
    _t("desktop_azioni", "Azioni dello staff fatte dal bot su richiesta di iYokai Desktop",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("created_at", 90)),
    _t("support_requests", "Richieste di assistenza a iYokai",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       scadenza=Scadenza("created_at", 365, solo_se="stato = 'chiusa'")),
    _t("rank_card_prefs", "Colore e tema della rank card",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("leveling_levelup_log", "Ultimi 25 level-up del server",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       nota="Al massimo 25 righe per server: le più vecchie si cancellano a ogni level-up."),
    _t("rank_card_sfondi", "Immagine di sfondo di rank card e profilo",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       escludi_dall_esportazione=("immagine",),
       nota="L'immagine l'ha caricata l'utente stesso: si esporta solo la data."),
    _t("shop_purchases", "Acquisti nel negozio",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("shop_items", "Articoli del negozio", colonna_server="guild_id"),
    _t("shop_item_lines", "Righe consegnate dagli oggetti «a elenco» del negozio (codici, chiavi)",
       colonne_utente=("buyer_id",), colonna_server="guild_id", utente="anonimizza",
       anonimizza=(("buyer_id", "0"),), esporta=True,
       nota="la riga resta (è già stata consegnata), perde solo il nome di chi l'ha avuta"),
    _t("giveaway_entries", "Iscritti ai giveaway",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       filtro_server="giveaway_id IN (SELECT id FROM giveaways WHERE guild_id = $1)"),
    _t("activity_member_daily", "Messaggi e minuti in vocale per giorno (statistiche di attività)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("day", 90)),
    _t("activity_channel_daily", "Messaggi e minuti in vocale per canale e giorno",
       colonna_server="guild_id", scadenza=Scadenza("day", 90)),
    _t("activity_hour_daily", "Messaggi e minuti in vocale per ora del giorno",
       colonna_server="guild_id", scadenza=Scadenza("day", 90)),
    _t("activity_voice_state_daily", "Minuti in vocale divisi per stato: muto, sordo, AFK (STA-006)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("day", 90)),
    _t("activity_anonymous", "Chi vuole comparire come «utente anonimo» nelle statistiche (STA-028)",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("activity_online_sample", "Membri online stimati, un campione all'ora (STA-008)",
       colonna_server="guild_id", scadenza=Scadenza("ts", 90)),
    _t("activity_settings", "Canali, ruoli e membri esclusi dalle statistiche, chi le può vedere", colonna_server="guild_id",
       nota="l'elenco dei membri esclusi sono ID scelti dall'admin: si toglie con la pulizia del server"),
    _t("activity_roles", "Regole dei ruoli per attività", colonna_server="guild_id"),
    _t("giveaway_message_counts", "Messaggi contati per i giveaway",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       filtro_server="giveaway_id IN (SELECT id FROM giveaways WHERE guild_id = $1)"),
    _t("profile_settings", "Profilo personale (presentazione, badge e sfondo)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("profile_items", "Oggetti del profilo comprati",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("counting_games", "Gioco del conteggio",
       colonne_utente=("last_user_id",), colonna_server="guild_id",
       utente="anonimizza", anonimizza=(("last_user_id", "NULL"),)),
    _t("conteggio_canali", "Canali del gioco del conteggio (modo, record, regole)",
       colonne_utente=("last_user_id",), colonna_server="guild_id",
       utente="anonimizza", anonimizza=(("last_user_id", "NULL"),)),
    _t("conteggio_punteggi", "Numeri giusti e sbagliati di ogni membro nel gioco del conteggio",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("conteggio_blocchi", "Membri che non possono contare per un po' dopo uno sbaglio",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", scadenza=Scadenza("scade_il", 1)),
    _t("conteggio_traguardi", "Traguardi del conteggio (ruolo o messaggio a un numero)", colonna_server="guild_id"),
    _t("fun_punteggi", "Punteggi delle gare di /giochi (dado, spinner e altre)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("fun_mazzi", "Mazzo di carte condiviso del server", colonna_server="guild_id"),
    _t("fun_impostazioni", "Impostazioni del Divertimento (pacchetti delle carte)", colonna_server="guild_id"),
    _t("battitura_testi", "Testi di battitura scritti dal server", colonne_attore=("autore_id",), colonna_server="guild_id"),
    _t("cache_esterna", "Risposte dei servizi esterni salvate per un po' (schede dei giochi)", scadenza=Scadenza("scade", 1)),
    _t("quiz_impostazioni", "Regole del quiz del server", colonna_server="guild_id"),
    _t("quiz_domande_server", "Domande del quiz caricate dal server", colonne_attore=("autore_id",), colonna_server="guild_id"),
    _t("conteggio_avvisi", "Avvisi chiesti dai membri quando il conteggio arriva a un numero",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("giveaway_templates", "Modelli di giveaway", colonna_server="guild_id"),
    _t("giveaway_opzioni", "Opzioni dei giveaway del server (aspetto, messaggi, log, ruoli esclusi)", colonna_server="guild_id"),
    _t("giveaway_immagini", "Immagini degli annunci dei giveaway (copia ricodificata)", colonna_server="guild_id",
       escludi_dall_esportazione=("dati",), nota="L'immagine l'ha caricata l'admin: si esporta solo la data."),
    _t("giveaways", "Giveaway", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("guild_chest_ledger", "Movimenti della cassa del server",
       colonna_server="guild_id", scadenza=Scadenza("created_at", 365)),
    _t("guild_chest", "Cassa del server", colonna_server="guild_id"),
    _t("guild_premium_purchases", "Acquisti premium del server", colonna_server="guild_id",
       server="conserva", nota="registro contabile"),
    _t("guild_premium_status", "Scadenza del premium del server", colonna_server="guild_id",
       server="conserva"),
    _t("monthly_winners_config", "Annuncio dei vincitori del mese", colonna_server="guild_id"),
    _t("economia_sospensioni", "Sospensioni dal gioco decise dallo staff, con la richiesta di revisione (ECO-160)",
       colonne_utente=("user_id",), colonne_attore=("sospeso_da", "deciso_da"), colonna_server="guild_id",
       utente="cancella", esporta=True, scadenza=Scadenza("COALESCE(fino_a, creato_at + interval '3650 days')", 30, solo_se="fino_a IS NOT NULL")),
    _t("economia_autolavoro", "Chi ha acceso il lavoro automatico (ECO-050)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("economia_registro_conf", "Canale del registro dei movimenti di monete (ECO-006)", colonna_server="guild_id"),
    _t("top_settimanale_conf", "Canale della top 10 della settimana (LIV-061)", colonna_server="guild_id"),
    # ---------------------------------------------------------------- clan
    _t("clan_creazioni", "Quando una persona ha creato l'ultima gilda (pausa di 24 ore)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella",
       scadenza=Scadenza("creato_il", 2)),
    _t("clan_treasury_ledger", "Movimenti della tesoreria del clan",
       colonne_utente=("user_id",), utente="anonimizza", anonimizza=(("user_id", "NULL"),), esporta=True,
       filtro_server="clan_id IN (SELECT id FROM clans WHERE guild_id = $1)",
       scadenza=Scadenza("created_at", 365)),
    _t("clan_voice_activity", "Attività vocale nel clan",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       filtro_server="clan_id IN (SELECT id FROM clans WHERE guild_id = $1)"),
    _t("clan_members", "Membri dei clan",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("clan_monthly_xp", "XP mensile dei clan", colonna_server="guild_id"),
    _t("clan_leaderboard_config", "Bacheca dei clan", colonna_server="guild_id"),
    _t("clans", "Clan", colonne_utente=("owner_id",), colonne_attore=("co_owner_id",),
       colonna_server="guild_id", utente="conserva", azzera_attore=False, esporta=True,
       nota="il titolare passa al co-titolare o al membro più anziano, da solo scioglie il clan "
            "(forget_user_service._clan_del_titolare); il co-titolare esce con NULL"),
    # ---------------------------------------------------------------- ticket, suggerimenti, moduli
    _t("ticket_questionario_risposte", "Risposte al questionario dopo il voto di un ticket (TKT-066)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("ticket_log_azioni", "Interruttori del log delle azioni sui ticket (TKT-076)", colonna_server="guild_id"),
    _t("tickets", "Ticket", colonne_utente=("user_id",), colonne_attore=("claimed_by", "closed_by"),
       colonna_server="guild_id", utente="anonimizza", anonimizza=(("user_id", str(UTENTE_CANCELLATO)),),
       esporta=True, escludi_dall_esportazione=("close_reason",)),
    _t("ticket_trascrizioni", "Trascrizioni dei ticket conservate cifrate per lo staff (TKT-072, D111)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella",
       scadenza=Scadenza("scade_il", 0),
       nota="testo e immagini ricodificate, cifrati (AES-256-GCM, chiave nel file .env, mai nel database); la scadenza "
            "è scelta dal server, al massimo 90 giorni; non si esportano (dentro ci sono anche i messaggi dello staff e di "
            "altre persone); la cancellazione su richiesta toglie le trascrizioni dei ticket aperti dall'utente"),
    _t("ticket_trascrizioni_opzioni", "Trascrizioni dei ticket: accesa o spenta, giorni di conservazione e canale dell'archivio, per server",
       colonna_server="guild_id", nota="solo l'interruttore, i giorni e l'id del canale di archivio (TKT-073), senza dati degli utenti"),
    _t("ticket_integrazioni", "Chiave Bloxlink scelta dal server per il profilo Roblox nei ticket (TKT-088, D66)",
       colonne_attore=("aggiornata_da",), colonna_server="guild_id",
       nota="la chiave sta solo cifrata (AES-256-GCM, chiave nel file .env), mai in chiaro; non si esporta; sparisce con i dati del server"),
    _t("ticket_drive", "Collegamento del server a Google Drive per l'archivio dei transcript (TKT-073, #157)",
       colonne_attore=("collegata_da",), colonna_server="guild_id", esporta=False,
       nota="il token di rinnovo sta solo cifrato (AES-256-GCM, chiave nel file .env), mai in chiaro e mai esportato; "
            "«Scollega» lo revoca presso Google e cancella la riga; sparisce con i dati del server"),
    _t("ticket_drive_stati", "Stati monouso del collegamento a Google Drive (10 minuti)",
       colonne_utente=("discord_user_id",), utente="cancella", colonna_server="guild_id", esporta=False,
       scadenza=Scadenza("scade_il", 1), nota="solo impronte, nessun token"),
    _t("modmail_threads", "Conversazioni ModMail (ticket via messaggio privato)",
       colonne_utente=("user_id",), colonne_attore=("closed_by",), colonna_server="guild_id",
       utente="anonimizza", anonimizza=(("user_id", str(UTENTE_CANCELLATO)),), esporta=True,
       escludi_dall_esportazione=("close_reason",)),
    _t("modmail_config", "Categoria del ModMail", colonne_attore=("updated_by",), colonna_server="guild_id"),
    _t("modmail_blocks", "Utenti bloccati dal ModMail", colonne_utente=("user_id",),
       colonne_attore=("blocked_by",), colonna_server="guild_id", utente="conserva",
       nota="misura contro gli abusi come verify_blacklist: l'oblio non toglie il blocco"),
    _t("ticket_standard_replies", "Risposte standard dei ticket (titolo e parole dalla richiesta dell'utente)",
       colonne_utente=("user_id",), colonne_attore=("approved_by",), colonna_server="guild_id",
       utente="cancella", esporta=True, escludi_dall_esportazione=("body", "attachments"),
       nota="gli allegati sono solo nome e URL (i file stanno nel canale dei log del server, mai nel database)"),
    _t("ticket_blacklist", "Utenti e ruoli che non possono aprire ticket", colonne_utente=("target_id",),
       colonne_attore=("added_by",), colonna_server="guild_id", utente="conserva",
       nota="misura contro gli abusi come modmail_blocks: l'oblio non toglie il blocco"),
    _t("ticket_sospensioni", "Apertura dei ticket sospesa", colonne_attore=("set_by",), colonna_server="guild_id"),
    _t("ticket_pause_azzerate", "Pausa tra due ticket azzerata dallo staff", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("azzerata_at", 8), nota="la pausa più lunga è di 7 giorni: dopo non serve più"),
    _t("ticket_reperibili", "Staff reperibile per i ticket", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True),
    _t("ticket_panel_accesso", "Regole di accesso dei pannelli dei ticket",
       filtro_server="panel_id IN (SELECT id FROM ticket_panels WHERE guild_id = $1)"),
    _t("ticket_panel_opzioni", "Opzioni dei pannelli dei ticket",
       filtro_server="panel_id IN (SELECT id FROM ticket_panels WHERE guild_id = $1)"),
    _t("ticket_form_questions", "Domande del modulo dei ticket",
       filtro_server="panel_id IN (SELECT id FROM ticket_panels WHERE guild_id = $1)"),
    _t("ticket_panel_motivi", "Motivi pronti dei pannelli dei ticket",
       filtro_server="panel_id IN (SELECT id FROM ticket_panels WHERE guild_id = $1)"),
    _t("ticket_automazioni_eseguite", "Regole di inattività già eseguite sui ticket",
       filtro_server="ticket_id IN (SELECT id FROM tickets WHERE guild_id = $1)"),
    _t("ticket_automazioni", "Regole di inattività dei pannelli dei ticket",
       filtro_server="panel_id IN (SELECT id FROM ticket_panels WHERE guild_id = $1)"),
    _t("ticket_riserva", "Canali vuoti pronti per i ticket", colonna_server="guild_id"),
    _t("ticket_ruoli_livello", "Livello (addetto o admin) dei ruoli dello staff dei ticket", colonna_server="guild_id"),
    _t("ticket_etichette_assegnate", "Etichette assegnate ai ticket",
       filtro_server="ticket_id IN (SELECT id FROM tickets WHERE guild_id = $1)"),
    _t("ticket_etichette", "Etichette colorate dei ticket", colonna_server="guild_id"),
    _t("ticket_articoli", "Articoli della base di conoscenza dei ticket", colonne_attore=("creato_da",), colonna_server="guild_id"),
    _t("ticket_panels", "Pannelli dei ticket", colonna_server="guild_id"),
    _t("ticket_categories", "Categorie dei ticket", colonna_server="guild_id"),
    _t("ticket_counters", "Contatore dei ticket", colonna_server="guild_id"),
    _t("forms", "Moduli e candidature (definizione)", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("form_responses", "Risposte ai moduli", colonne_utente=("user_id",), colonne_attore=("decided_by",),
       colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("created_at", 180), nota="NF-34: le risposte sono dati personali, 180 giorni"),
    _t("suggestions", "Suggerimenti",
       colonne_utente=("user_id",), colonne_attore=("decided_by",), colonna_server="guild_id",
       utente="anonimizza",
       anonimizza=(("user_id", str(UTENTE_CANCELLATO)), ("suggestion_text", f"'{TESTO_CANCELLATO}'")),
       esporta=True),
    _t("custom_command_requests", "Richieste di comandi personalizzati",
       colonne_utente=("user_id",), colonne_attore=("decided_by",), colonna_server="requester_guild_id",
       utente="anonimizza",
       anonimizza=(("user_id", str(UTENTE_CANCELLATO)), ("username_snapshot", f"'{TESTO_CANCELLATO}'")),
       esporta=True),
    _t("role_menu_options", "Voci dei menu di ruoli",
       filtro_server="menu_id IN (SELECT id FROM role_menus WHERE guild_id = $1)"),
    _t("role_menus", "Menu di ruoli", colonna_server="guild_id"),
    _t("role_menu_option_roles", "Ruoli in più dati da una voce dei menu di ruoli (RUO-083)",
       filtro_server="menu_id IN (SELECT id FROM role_menus WHERE guild_id = $1)"),
    _t("role_menu_images", "Immagine dentro il messaggio di un menu di ruoli (RUO-053): solo la copia ricodificata",
       filtro_server="menu_id IN (SELECT id FROM role_menus WHERE guild_id = $1)"),
    _t("ruoli_personali", "Ruolo personale gestito dal membro (RUO-045)",
       colonne_utente=("user_id",), colonne_attore=("concesso_da",), colonna_server="guild_id",
       utente="cancella", esporta=True),
    _t("greetings_images", "Immagini proprie del benvenuto (RUO-012): solo copie ricodificate",
       colonne_attore=("added_by",), colonna_server="guild_id"),
    _t("sticky_messages", "Messaggi fissi", colonna_server="guild_id"),
    _t("starboard_config", "Impostazioni della bacheca (starboard)", colonna_server="guild_id"),
    _t("starboard_posts", "Messaggi pubblicati nella bacheca", colonne_utente=("author_id",),
       colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("created_at", 365), nota="un anno, poi la riga di servizio si cancella"),
    _t("custom_commands", "Comandi personalizzati (tag) del server", colonne_attore=("created_by",),
       colonna_server="guild_id"),
    _t("autoresponders", "Risposte automatiche del server", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("tag_azioni", "Azioni sicure dei tag: ruolo, messaggio, reazione (UTL-024)", colonna_server="guild_id"),
    _t("azioni_programmate", "Azioni sicure programmate: ruolo, messaggio, sblocco canale (UTL-111)",
       colonne_attore=("user_id",), colonna_server="guild_id", utente="cancella",
       scadenza=Scadenza("quando", 30), nota="il filtro dell'utente tocca chi l'ha messa; la riga sparisce a esecuzione fatta"),
    _t("custom_command_risposte", "Risposte con peso dei tag", colonna_server="guild_id"),
    _t("tag_gruppi", "Gruppi di tag con canale e ruolo", colonna_server="guild_id"),
    _t("tag_alias", "Nomi alternativi dei tag (nessun dato personale)", colonna_server="guild_id"),
    _t("alias_comandi", "Alias a prefisso dei comandi del server (nessun dato personale)", colonne_attore=("creato_da",),
       colonna_server="guild_id"),
    _t("tag_pacchetti", "Pacchetti di tag da condividere con un codice (7 giorni)", colonne_attore=("creato_da",),
       colonna_server="guild_id", scadenza=Scadenza("scade_il", 0)),
    _t("autorisposte_globali", "Risposte automatiche dell'owner, valide in ogni server (nessun dato personale)",
       colonne_attore=("creata_da",), server="conserva"),
    _t("autorisposte_server", "Se il server ha spento le risposte globali dell'owner", colonna_server="guild_id"),
    _t("saved_embeds", "Embed salvati dal costruttore", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("embed_colori", "Colore predefinito degli embed del costruttore (nessun dato personale)", colonna_server="guild_id"),
    _t("counters", "Canali contatore", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("utente_fuso", "Fuso orario personale (menu «Orari nel mio fuso»)", colonne_utente=("user_id",), utente="cancella",
       esporta=True),
    _t("promemoria_iscritti", "Iscritti a un promemoria pubblico (D69)", colonne_utente=("user_id",), colonna_server="guild_id",
       utente="cancella", esporta=True, scadenza=Scadenza("creato_il", 400),
       nota="si cancella quando il promemoria scatta per l'ultima volta o viene annullato; la scadenza copre i casi persi"),
    _t("birthdays", "Compleanni (giorno e mese)", colonne_utente=("user_id",), colonne_attore=("inserito_da",), colonna_server="guild_id",
       utente="cancella", esporta=True, nota="NF-26: niente anno di nascita; si cancella quando il membro esce dal server"),
    _t("citazioni", "Citazioni salvate dal server", colonne_utente=("autore_id", "aggiunta_da"), colonna_server="guild_id",
       utente="cancella", esporta=True, nota="si cancella per chi è citato e per chi l'ha salvata"),
    _t("comandi_uso_server", "Quante volte è stato usato ogni comando, per server e giorno (nessun utente)",
       colonna_server="guild_id", scadenza=Scadenza("giorno", 90)),
    _t("inviti_bonus", "Punti in più o in meno agli inviti di un membro", colonne_utente=("user_id",),
       colonne_attore=("dato_da",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("inviti_esclusi", "Membri e ruoli esclusi dalla classifica degli inviti", colonne_utente=("id",),
       colonna_server="guild_id", utente="cancella",
       nota="la colonna id contiene un utente o un ruolo: per i ruoli non c'è nulla di personale"),
    _t("inviti_etichette", "Nome e ruolo dei codici d'invito", colonna_server="guild_id"),
    _t("invite_joins", "Chi ha invitato chi", colonne_utente=("user_id",), colonne_attore=("inviter_id",),
       colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("left_at", 90),
       nota="NF-27: l'attribuzione può sbagliare con ingressi simultanei; chi è uscito resta 90 giorni; "
            "chi cancella i suoi dati sparisce come invitato e come invitante resta come 0 (le statistiche degli altri non cambiano)"),
    _t("invite_personal_links", "Link d'invito personali (indirizzo sul sito)", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("COALESCE(last_used_at, created_at)", 365),
       nota="r10: lo slug contiene il nome del membro, quindi si cancella con lui e dopo 365 giorni senza uso"),
    _t("bot_valori", "Valori scelti dal bot da solo (ID del canale archivio clip creato da lui)",
       nota="globale: nessun dato di utenti, solo ID di un canale del server del bot; non si esporta"),
    _t("secondo_fattore_stato", "Ultimo codice TOTP usato, errori e blocco dei comandi dell'owner",
       nota="globale: nessun dato di utenti né di server; non si esporta"),
    _t("owner_chiave_soccorso", "Impronta della chiave di soccorso dell'owner (SIC-021)",
       nota="globale: nessun dato di utenti né di server, solo l'impronta di un codice; non si esporta"),
    _t("web_luoghi_cache", "Città cercate con /utility-web meteo (cache obbligatoria di Nominatim, D69)", scadenza=Scadenza("creato_il", 90),
       nota="globale: testo cercato e coordinate, nessun dato di utenti né di server"),
    _t("web_impostazioni", "Impostazioni di /utility-web per server (accorciatore di link)", colonna_server="guild_id"),
    _t("messaggi_auto", "Automatismi sui messaggi del server: citazioni, correzione link, pubblicazione annunci (D69)",
       colonna_server="guild_id"),
    _t("embed_bottoni", "Bottoni (link o mostra tag) degli embed salvati (D69)", colonna_server="guild_id"),
    _t("suggestions_config", "Opzioni dei suggerimenti per server (D69)", colonna_server="guild_id"),
    _t("sondaggi", "Sondaggi a bottoni del bot: domanda e impostazioni (D69)", colonne_utente=("autore_id",), colonna_server="guild_id",
       utente="cancella", esporta=True, scadenza=Scadenza("chiuso_il", 180),
       nota="si cancellano a cascata opzioni e voti; i sondaggi chiusi restano 180 giorni"),
    _t("sondaggi_opzioni", "Opzioni e totali dei sondaggi a bottoni (nessun utente)"),
    _t("sondaggi_voti", "Voti dei sondaggi a bottoni ancora aperti (alla chiusura si svuotano, anche gli anonimi)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       nota="nei sondaggi anonimi il voto resta solo per evitare i doppi e non si mostra a nessuno"),
    _t("sondaggi_nativi", "Sondaggi nativi di Discord programmati o con chiusura a N voti (D69)", colonne_utente=("autore_id",),
       colonna_server="guild_id", utente="cancella", esporta=True, scadenza=Scadenza("creato_il", 60),
       nota="la riga sparisce a fine sondaggio; contiene il numero dei voti, nessun votante"),
    _t("eventi", "Eventi del server con iscrizioni (D69)", colonne_utente=("autore_id",), colonna_server="guild_id",
       utente="cancella", esporta=True, scadenza=Scadenza("quando", 90),
       nota="si cancellano a cascata gli iscritti; gli eventi finiti restano 90 giorni"),
    _t("eventi_iscritti", "Chi si è iscritto a un evento: sì, forse o in attesa (D69)", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True),
    _t("tag_dati", "Dati per server degli script dei tag (chiave e valore, max 1.000 chiavi, 1 KB l'una)", colonna_server="guild_id",
       nota="nessun dato personale: lo scrive il testo del tag"),
    _t("tag_errori", "Ultimi 10 errori degli script, per tag (chiave dell'errore e dettaglio breve)", colonna_server="guild_id"),
    _t("tag_inneschi", "Inneschi dei tag: reazione, intervallo, orario, bottone, ruolo (max 25 per server)", colonne_attore=("creato_da",),
       colonna_server="guild_id", nota="nessun dato personale oltre a chi l'ha creato"),
    _t("comandi_server", "Comandi del server che rispondono con un tag (max 25 per server)", colonne_attore=("creato_da",), colonna_server="guild_id",
       nota="nessun dato personale oltre a chi l'ha creato"),
    _t("menu_server", "Voci del menu col tasto destro del server che rispondono con un tag (max 5 per tipo)", colonne_attore=("creato_da",),
       colonna_server="guild_id", nota="nessun dato personale oltre a chi l'ha creato"),
    _t("slash_server_stato", "Stato della sync dei comandi del server con Discord (ultima sync, impronta, creazioni del giorno)", colonna_server="guild_id"),
    _t("sondaggi_pesi", "Pesi dei voti per ruolo nei sondaggi (max 25 per server)", colonna_server="guild_id"),
    _t("gif_privacy", "Chi non vuole ricevere le GIF di azione (blocca tutti)",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("gif_preferenze", "Preferenze delle GIF: genere dei personaggi, preferiti, anime o no (FUN-138)",
       colonne_utente=("user_id",), utente="cancella", esporta=True),
    _t("gif_blocchi", "Utenti bloccati dalle GIF di azione di una persona",
       colonne_utente=("user_id", "bloccato_id"), utente="cancella",
       nota="si cancella da entrambe le parti; non si esporta (la copia mostrerebbe chi ti ha bloccato)"),
    _t("immagini_segnalazioni", "Segnalazioni dei post di Lemmy mostrati da /immagini post (B10)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("suoni_condivisione", "Scelte del server sulla condivisione dei suoni della soundboard (FUN-075, D129)", colonna_server="guild_id",
       nota="solo due sì/no del server, nessun dato personale"),
    _t("suoni_ruoli", "Ruoli consentiti o vietati per ogni suono della soundboard (B11)", colonna_server="guild_id",
       nota="la colonna ruolo_id contiene solo ruoli del server, nessun dato personale"),
    _t("smash_voti", "Voti settimanali di «Smash or pass» (B11)", colonne_utente=("user_id",), colonna_server="guild_id",
       utente="cancella", esporta=True, scadenza=Scadenza("creato_il", 120)),
    _t("telefono_server", "Canale del telefono tra server e webhook della chiamata in corso (B12)", colonna_server="guild_id"),
    _t("telefono_blocchi", "Utenti e server bloccati dal telefono di un server (B12)",
       colonne_utente=("bersaglio_id",), colonna_server="guild_id", utente="cancella",
       nota="la colonna tipo dice se il bersaglio è un utente o un server; non si esporta"),
    _t("telefono_registro", "Chiamate del telefono tra server: solo i due server, l'ora e la durata (B12)",
       filtro_server="guild_a = $1 OR guild_b = $1", scadenza=Scadenza("iniziata_il", 14)),
    _t("odio_parole", "Libreria mondiale delle parole d'odio e delle loro varianti (D35)",
       nota="globale: nessun dato di utenti né di server, solo parole; la scelta dello stato è del proprietario del bot"),
    _t("odio_segnalazioni", "Quali server hanno segnalato una variante (D35)", colonna_server="guild_id",
       colonne_attore=("owner_id",), utente="anonimizza", anonimizza=(("owner_id", "0"),),
       nota="ID del server e del suo proprietario: servono a contare proprietari diversi (soglia 3); "
            "con la cancellazione il proprietario diventa 0, e la soglia diventa solo più difficile"),
    _t("quarantena_file", "File di immagini in quarantena (D61, D62): impronta, nome casuale, scadenza",
       colonna_server="guild_id", scadenza=Scadenza("scade_il", 0),
       nota="nessun dato dell'autore; il file vero sta su disco e lo cancella core/immagini/immagini_quarantena.py alla scadenza (72 ore al massimo)"),
    _t("immagini_trappola", "Libreria mondiale delle immagini trappola: impronte SHA-256 e dHash (D62)",
       nota="globale: solo impronte, nessun file, nessun dato di utenti né di server; lo stato lo decide il proprietario del bot"),
    _t("immagini_trappola_segnalazioni", "Quali server hanno segnalato un'immagine trappola (D62)", colonna_server="guild_id",
       colonne_attore=("owner_id",), utente="anonimizza", anonimizza=(("owner_id", "0"),),
       nota="ID del server e del suo proprietario: servono a contare proprietari diversi (soglia 3); "
            "con la cancellazione il proprietario diventa 0 e non conta piu' per la soglia"),
    _t("rete_impostazioni", "Rete di protezione tra server: ricezione avvisi, canale, durata del timeout, adesione alla rete dei ban (VER-025)",
       colonna_server="guild_id", nota="nessun dato di utenti"),
    _t("rete_segnalazioni", "Segnalazioni della rete di protezione: utente, categoria grave, gravità, server d'origine (VER-025)",
       colonne_utente=("user_id",), colonna_server="guild_origine", utente="cancella", esporta=True,
       scadenza=Scadenza("creata_il", 90),
       nota="mai il contenuto dei messaggi; 90 giorni, poi si cancella; l'utente puo' chiederne la cancellazione (D112)"),
    _t("rete_consegne", "Avvisi consegnati a un server: serve solo per il tetto anti-spam (VER-025)",
       colonna_server="guild_id", scadenza=Scadenza("consegnata_il", 30), nota="nessun dato di utenti"),
    _t("rete_server_bloccati", "Server a cui il proprietario del bot ha tolto il diritto di segnalare (VER-025)",
       colonna_server="guild_id", colonne_attore=("bloccato_da",), server="conserva",
       nota="resta anche se il bot esce dal server: il blocco non si aggira rientrando"),
    _t("rete_timeout", "Timeout messi dalla rete per un account compromesso: servono a toglierli (VER-025)",
       colonne_utente=("user_id",), colonne_attore=("annullato_da",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("fino_a", 30)),
    _t("rete_ban_proposte", "Rete facoltativa dei ban: proposte e ban applicati (VER-025)",
       colonne_utente=("user_id",), colonne_attore=("deciso_da",), colonna_server="guild_dest", utente="cancella", esporta=True,
       scadenza=Scadenza("creata_il", 90),
       nota="ogni voce dice chi ha deciso e quando: l'annullamento si fa con `/admin-sicurezza rete ban`"),
    _t("birthday_config", "Impostazioni dei compleanni", colonna_server="guild_id"),
    _t("autorole_rules", "Ruoli automatici all'ingresso", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("autorole_config", "Impostazioni dei ruoli automatici", colonna_server="guild_id"),
    _t("self_roles", "Ruoli che i membri possono prendersi da soli", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("autorole_memory", "Ruoli ricordati di chi è uscito", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("left_at", 30), nota="NF-07: servono solo per 30 giorni dopo l'uscita"),
    _t("greetings_background", "Sfondo dell'immagine di benvenuto", colonna_server="guild_id"),
    _t("greetings_graphics", "Grafica dei messaggi di ban e di addio", colonna_server="guild_id"),
    _t("greetings_config", "Benvenuto, addio e boost", colonna_server="guild_id"),
    _t("voice_temp_channels", "Canali vocali temporanei",
       colonne_utente=("owner_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("voice_temp_config", "Configurazione dei vocali temporanei", colonna_server="guild_id"),
    _t("voice_temp_generatori", "Altri canali generatori dei vocali temporanei", colonna_server="guild_id"),
    # ---------------------------------------------------------------- avvisi e feed
    _t("feed_subscriptions", "Feed RSS", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("twitch_subscriptions", "Avvisi Twitch", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("youtube_subscriptions", "Avvisi YouTube", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("kick_subscriptions", "Avvisi Kick", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("picarto_subscriptions", "Avvisi Picarto", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("alert_options", "Opzioni degli avvisi (ruolo da avvisare, fine diretta, bottone)",
       colonne_utente=("live_member_id",), colonna_server="guild_id", utente="anonimizza",
       anonimizza=(("live_member_id", "NULL"),)),
    _t("twitch_eventi_creati", "Eventi creati dal calendario Twitch", colonna_server="guild_id"),
    _t("voice_roles", "Ruoli dati a chi è in un canale vocale", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("live_role_voci", "Esclusi ed eccezioni del ruolo «in diretta»",
       colonne_utente=("target_id",), colonna_server="guild_id", utente="cancella",
       nota="i ruoli esclusi hanno un id di ruolo, che non coincide mai con quello di un utente"),
    _t("live_role_regole", "Regole del ruolo «in diretta»", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("live_role_settings", "Ruolo «in diretta»", colonna_server="guild_id"),
    _t("custom_webhooks", "Webhook personalizzati", colonne_attore=("created_by",), colonna_server="guild_id"),
    # ---------------------------------------------------------------- backup e ripristino
    _t("backup_user_snapshots", "Nome e avatar degli utenti nel backup",
       colonne_utente=("user_id",), colonna_server="main_guild_id", utente="cancella", esporta=True),
    _t("backup_jobs", "Lavori di backup", colonna_server="main_guild_id"),
    _t("backup_mirror_webhooks", "Webhook dello specchio di backup", colonna_server="main_guild_id"),
    _t("backup_mirror_messaggi", "Messaggi copiati dallo specchio: id originale e id della copia (solo id)",
       colonna_server="main_guild_id", scadenza=Scadenza("created_at", 30),
       nota="serve per portare cancellazioni e modifiche alla copia; dopo 30 giorni non si propagano più"),
    _t("backup_pairs", "Coppie server principale e di backup", colonna_server="main_guild_id"),
    _t("backup_pair_history", "Coppie di backup già promosse (per il ripristino degli utenti)",
       colonna_server="old_main_guild_id"),
    _t("backup_link_codes", "Codici di collegamento del server di backup (solo l'impronta)",
       colonne_attore=("created_by",), colonna_server="main_guild_id",
       scadenza=Scadenza("created_at", 30), nota="il codice vale 24 ore; dopo 30 giorni la riga va via"),
    _t("backup_raccolta_voti", "Voti ai modelli della raccolta pubblica (BKP-022, uno per persona)",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       filtro_server="modello_id IN (SELECT id FROM backup_raccolta WHERE guild_id = $1)",
       nota="il voto va via con la persona o con il modello"),
    _t("backup_raccolta", "Modelli di server proposti alla raccolta pubblica (BKP-022/023, D127)",
       colonne_attore=("proposto_da", "deciso_da"), colonna_server="guild_id",
       nota="la struttura è ricostruita senza ID, membri, messaggi né dati personali; il modello va via con il server proponente"),
    _t("backup_strutture", "Copie datate della struttura, chat salvate e modelli con codice (M 12.17, NF-39, BKP-026)",
       colonne_attore=("created_by",), colonna_server="guild_id", utente="anonimizza", anonimizza_json=_ANONIMIZZA_COPIE,
       scadenza=Scadenza("(SELECT max(u.creato_il) FROM backup_strutture u WHERE u.guild_id = backup_strutture.guild_id)",
                         GIORNI_COPIE_BACKUP),
       nota="i dati possono contenere ID di utenti (ban e membri, se scelti) e, nelle chat salvate, nome, avatar e testo "
            "dei messaggi. Chi chiede la cancellazione: i suoi messaggi diventano «[cancellato]» (senza nome, avatar e allegati), "
            "la sua riga tra i membri va via, nel ban restano solo l'ID (serve al server) senza nome né motivo; "
            "le copie fatte prima di D169 non hanno l'ID dell'autore nei messaggi e non si possono riconoscere. "
            "Le copie di un server che non ne fa di nuove da 90 giorni (variabile BACKUP_COPIE_GIORNI) vanno via; "
            "vanno via anche con il server o con la copia; i modelli si pubblicano senza ban e membri, mai le chat"),
    _t("backup_automatici", "Copie automatiche della struttura: ogni quante ore e quante tenerne (BKP-008)",
       colonne_attore=("created_by",), colonna_server="guild_id",
       nota="le copie fatte stanno in backup_strutture; qui solo l'impostazione"),
    _t("backup_sincronia_canali", "Canali in sincronia di messaggi, con l'indirizzo del webhook (BKP-028)",
       colonne_attore=("created_by",), colonna_server="guild_da",
       dopo_purga_server="DELETE FROM backup_sincronia_canali WHERE guild_a = $1",
       nota="la riga appartiene a entrambi i server; l'indirizzo del webhook è un segreto: mai in log né messaggi"),
    _t("backup_caricamenti", "Stato dei caricamenti di un backup (BKP-009/010)",
       colonne_attore=("created_by",), colonna_server="guild_id",
       scadenza=Scadenza("creato_il", 30), nota="serve solo a seguire e annullare il caricamento"),
    _t("backup_registro", "Chi ha usato backup, modelli e sincronie (BKP-019)",
       colonne_attore=("user_id",), colonna_server="guild_id",
       scadenza=Scadenza("creato_il", 365), nota="tenuto 365 giorni"),
    _t("backup_sincronie", "Server in sincronia di ban e ruoli (NF-39)",
       colonne_attore=("created_by",), colonna_server="guild_a",
       dopo_purga_server="DELETE FROM backup_sincronie WHERE guild_b = $1",
       nota="la riga appartiene a entrambi i server: va via con l'uno o con l'altro"),
    _t("restore_contacts", "Chi è già stato contattato da un ripristino (niente DM ripetuti)",
       colonne_utente=("user_id",), colonna_server="target_guild_id", utente="cancella",
       scadenza=Scadenza("contacted_at", 30), nota="serve solo per non rimandare i DM entro 7 giorni"),
    _t("restore_consensi", "Chi ha accettato un DM se il server va ripristinato (M 12.12)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       nota="cancellare la riga ritira il consenso"),
    _t("command_permission_tokens", "Token OAuth2 dell'admin per scrivere i permessi dei comandi",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       escludi_dall_esportazione=("encrypted_access_token", "encrypted_refresh_token"),
       nota="cancellare il token revoca il consenso"),
    _t("restore_nonce", "Link del ripristino già usati (solo codici casuali, niente dati personali)",
       scadenza=Scadenza("scade_il", 1), nota="il link vale 7 giorni: la riga resta fino a un giorno dopo la sua scadenza"),
    _t("pannello_limiti", "Colpi dei limiti che reggono al riavvio (marchio, sincronia, copia dei dati, accessi, verifica, codici di accoppiamento)",
       colonne_utente=("soggetto",), filtro_server="ambito = 'server' AND soggetto = $1", utente="cancella",
       scadenza=Scadenza("colpito_il", 1), nota="soggetto è un utente, un server o l'impronta di una rete a seconda di ambito"),
    _t("restore_oauth_tokens", "Token OAuth (guilds.join) per il ripristino degli utenti: cifrati, tolti 90 giorni dopo l'uscita spontanea dal server",
       colonne_utente=("user_id",), colonna_server="source_guild_id", utente="cancella", esporta=True,
       escludi_dall_esportazione=("encrypted_access_token", "encrypted_refresh_token"),
       scadenza=Scadenza("left_at", 90, "status = 'active' AND left_at IS NOT NULL"),
       nota="cancellare il token revoca il consenso; il segno di ban sta a parte in restore_ban_server (D169), "
            "chi è uscito da solo perde il token dopo 90 giorni (SPEC §11.11)"),
    _t("restore_ban_server", "Chi è bannato dal server principale: non rientra con il ripristino (D169)",
       colonne_utente=("user_id",), colonna_server="source_guild_id", utente="conserva",
       nota="resta anche dopo la richiesta di cancellazione: è un interesse legittimo del server (sicurezza); "
            "cade con lo sban o con la cancellazione del server"),
    # ---------------------------------------------------------------- coda e configurazione
    _t("scheduled_actions", "Azioni differite (tempban, promemoria, messaggi)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella",
       conserva_utente_se="action_type = 'moderation_tempban_expire' AND NOT (executed OR failed_reason IS NOT NULL)",
       conserva_server_se="action_type = 'moderation_tempban_expire' AND NOT (executed OR failed_reason IS NOT NULL)",
       esporta=True,
       scadenza=Scadenza("COALESCE(executed_at, created_at)", 30, "executed OR failed_reason IS NOT NULL"),
       nota="resta solo lo sban programmato (tempban): promemoria e messaggi programmati hanno testo libero e vanno via; "
            "nelle righe 'channel_unlock' (lock a tempo, MOD-090) user_id contiene l'ID del CANALE, non di una persona"),
    _t("guild_config", "Configurazione del server", colonna_server="guild_id"),
    _t("richieste_azzeramento", "Richiesta di azzerare i dati del bot per un server, con 30 giorni di ritardo (UTL-228)",
       colonne_attore=("richiesto_da",), colonna_server="guild_id", azzera_attore=False),
    _t("config_orfani", "Canali e ruoli della configurazione che non esistono più, con la data da cui mancano (UTL-226)", colonna_server="guild_id"),
    _t("guild_presence", "Quando il bot è entrato e uscito da ogni server", server="conserva",
       nota="serve a contare i 90 giorni"),
    _t("data_deletion_requests", "Richieste di cancellazione e loro esito",
       colonne_utente=("user_id",), utente="conserva", server="conserva", esporta=True,
       scadenza=Scadenza("richiesta_il", 730, "stato <> 'in_attesa'"),
       nota="prova di ciò che è stato fatto, 24 mesi"),
    # ---------------------------------------------------------------- globali: proprietario e bot
    _t("user_blacklist", "Utenti bloccati dal proprietario",
       colonne_utente=("user_id",), colonne_attore=("added_by",), utente="conserva", server="conserva",
       esporta=True),
    _t("guild_blacklist", "Server bloccati dal proprietario", colonne_attore=("added_by",),
       server="conserva"),
    _t("premium_whitelist", "Server in whitelist premium", colonne_attore=("added_by",), server="conserva"),
    _t("premium_module_flags", "Moduli resi premium", colonne_attore=("updated_by",), server="conserva"),
    _t("premium_toggle_history", "Storico dei cambi premium", colonne_attore=("changed_by",), server="conserva"),
    _t("module_subscriptions", "Abbonamenti per modulo", colonne_attore=("granted_by",), colonna_server="guild_id",
       server="conserva", nota="registro contabile"),
    _t("premium_entitlements", "Abbonamenti Discord (app premium)", colonne_utente=("user_id",), colonna_server="guild_id",
       utente="conserva", server="conserva", esporta=True, nota="registro contabile"),
    _t("premium_posti_utente", "Posti premium di una persona (CFG-034)", colonne_utente=("user_id",),
       colonne_attore=("concesso_da",), utente="conserva", server="conserva", esporta=True,
       nota="registro contabile"),
    _t("premium_posti_server", "Server a cui una persona ha assegnato un posto premium", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="conserva", server="cancella", esporta=True,
       nota="il posto torna libero quando il server viene cancellato"),
    _t("piani_concessioni", "Livelli concessi a una persona o a un server (D59)", colonne_utente=("soggetto_id",),
       colonne_attore=("concesso_da",), utente="conserva", server="conserva", esporta=True,
       filtro_server="soggetto = 'server' AND soggetto_id = $1", nota="registro contabile; soggetto_id è un utente o un server"),
    _t("everyone_invii", "Invii programmati con @everyone, per server e giorno (UTL-110)", colonna_server="guild_id",
       server="cancella"),
    _t("patreon_collegamenti", "Account Patreon collegato a quello Discord (token cifrati, CFG-036)",
       colonne_utente=("discord_user_id",), utente="cancella", esporta=False,
       nota="mai esportati: contengono solo token cifrati; si cancellano con la persona"),
    _t("patreon_membri", "Stato dei sostenitori Patreon ricevuto dal webhook",
       nota="chiavi di Patreon, non di Discord: nessun dato personale oltre l'ID Patreon"),
    _t("patreon_eventi", "Eventi Patreon già visti (impronta del corpo, idempotenza e niente replay)", scadenza=Scadenza("ricevuto_il", 400),
       nota="solo impronte, nessun dato personale: si tengono a lungo perché un evento vecchio rimandato non conti di nuovo"),
    _t("patreon_stati", "Stati OAuth monouso di Patreon", colonne_utente=("discord_user_id",), utente="cancella",
       scadenza=Scadenza("scade_il", 1)),
    _t("patreon_spostamenti", "Collegamenti Patreon in attesa di conferma (token cifrati, 10 minuti)",
       colonne_utente=("discord_user_id",), utente="cancella", esporta=False, scadenza=Scadenza("scade_il", 1),
       nota="mai esportati: contengono solo token cifrati"),
    _t("patreon_livelli", "Livelli Patreon associati ai livelli del bot"),
    _t("piani_limiti", "Limiti numerici per livello scelti dall'owner"),
    _t("piani_prezzi", "Prezzi dei piani scelti dall'owner"),
    _t("piani_sconti", "Sconti scelti dall'owner"),
    _t("ai_chiavi_proprie", "Chiavi API proprie per i servizi AI (cifrate, AI-003)", colonne_utente=("ambito_id",),
       colonne_attore=("messa_da",), utente="cancella", server="cancella", esporta=False, filtro_server="ambito = 'server' AND ambito_id = $1",
       nota="mai esportate: solo i nomi dei servizi; cifrate; ambito_id è un utente o un server"),
    _t("premium_codes", "Codici premium", colonne_utente=("redeemed_by",), colonne_attore=("created_by",),
       colonna_server="redeemed_guild_id", utente="conserva", server="conserva", nota="registro contabile"),
    _t("log_webhooks", "Webhook dei canali di log (token cifrato)", colonna_server="guild_id"),
    _t("whitelabel_bots", "Bot con marchio proprio (token cifrato)", colonne_attore=("created_by",), colonna_server="guild_id"),
    _t("main_radio_state", "Stato della radio principale", server="conserva"),
    _t("main_radio_tracks", "Tracce della radio principale", colonne_attore=("added_by",), server="conserva"),
    _t("music_sessions", "Worker musicale assegnato a un server", colonna_server="guild_id"),
    _t("music_request_channels", "Canale delle richieste musicali (NF-19)", colonne_attore=("set_by",),
       colonna_server="guild_id"),
    _t("music_playlists", "Playlist musicali salvate da un utente (NF-19)", colonne_utente=("user_id",),
       utente="cancella", esporta=True, server="conserva", nota="dell'utente, valide in ogni server"),
    _t("music_guild_playlists", "Playlist musicali del server (catalogo MUS-081)", colonne_attore=("created_by",),
       colonna_server="guild_id"),
    _t("music_playlist_collabs", "Chi può modificare una playlist musicale di un altro (catalogo MUS-086)",
       colonne_utente=("owner_id", "user_id"), utente="cancella", esporta=True, server="conserva",
       nota="legata alla playlist dell'utente, valida in ogni server"),
    _t("music_saved_queues", "Coda musicale salvata per ritrovarla dopo un riavvio (catalogo MUS-042)",
       colonna_server="guild_id"),
    _t("music_sources_override", "Fonti musicali accese o spente dall'owner (catalogo MUS-011)",
       colonne_attore=("changed_by",), server="conserva", nota="impostazione globale del bot, non di un server"),
    _t("music_global_banned_words", "Parole vietate nei titoli in tutto il bot (catalogo MUS-063)",
       colonne_attore=("added_by",), server="conserva", nota="impostazione globale del bot, non di un server"),
    _t("music_genere_playlist", "Playlist per genere scelte dall'owner (catalogo MUS-014)",
       colonne_attore=("aggiunta_da",), server="conserva", nota="impostazione globale del bot, non di un server"),
    _t("music_cartella_brani", "Brani della cartella locale dell'owner: percorso relativo e titolo (catalogo MUS-018)",
       server="conserva", nota="impostazione globale del bot, non di un server"),
    _t("music_owner_impostazioni", "Impostazioni globali dell'owner per la musica (catalogo MUS-018, MUS-015)",
       colonne_attore=("cambiata_da",), server="conserva", nota="impostazione globale del bot, non di un server"),
    _t("livelli_funzione", "Livello di abbonamento di ogni funzione (D57)", server="conserva",
       nota="impostazione globale del bot, non di un server"),
    _t("command_sync_state", "Impronta dell'ultima sincronizzazione dei comandi", server="conserva"),
    # ---------------------------------------------------------------- motore AI (NF-24, D19)
    _t("ai_config", "Scelte AI del server (consenso, quote, lore, privacy)", colonne_attore=("consenso_da",),
       colonna_server="guild_id"),
    _t("ai_prove", "Inizio della prova gratuita dell'AI per server", colonna_server="guild_id", server="conserva",
       nota="solo la data: la prova non riparte se il bot viene tolto e rimesso"),
    _t("ai_globale", "Interruttori dell'AI decisi dall'owner (manutenzione)", colonne_attore=("aggiornato_da",),
       server="conserva", nota="impostazione globale del bot, non di un server"),
    _t("ai_uso", "Conti dell'uso dell'AI (solo numeri, mai il testo)", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="anonimizza", anonimizza=(("user_id", "0"),), esporta=True,
       scadenza=Scadenza("creato_il", 400), nota="i numeri restano per i conti del server, senza la persona"),
    _t("ai_cache", "Risposte AI salvate (guild_id 0: libreria comune senza messaggi di utenti)",
       colonna_server="guild_id", scadenza=Scadenza("creato_il", 90, solo_se="guild_id <> 0"),
       nota="le risposte nate dai messaggi di un server restano lì e scadono"),
    _t("ai_conoscenza", "Base di conoscenza caricata dall'admin", colonne_attore=("creato_da",), colonna_server="guild_id"),
    _t("ai_personaggi", "Personaggi AI creati dagli utenti", colonne_utente=("autore_id",), colonna_server="guild_id",
       utente="cancella", esporta=True),
    _t("ai_traduzione_canali", "Canali con traduzione automatica", colonna_server="guild_id"),
    _t("ai_crediti", "Immagini AI comprate con le monete del server", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True),
    # figlie prima delle madri: colpi del boss, giocatori del dungeon, storie
    _t("ai_boss_colpi", "Danno e azioni di una persona contro il World Boss", colonne_utente=("user_id",),
       filtro_server="evento_id IN (SELECT id FROM ai_boss_eventi WHERE guild_id = $1)",
       filtro_esportazione="user_id = $1", utente="cancella", esporta=True),
    _t("ai_boss_eventi", "Eventi del World Boss (stato, vita, messaggio)", colonna_server="guild_id",
       scadenza=Scadenza("creato_il", 90, solo_se="stato <> 'attivo'")),
    _t("ai_boss_config", "Scelte del World Boss del server (canale, giorni, ora, premi)", colonna_server="guild_id"),
    _t("ai_boss_rete_totali", "Totali per server del boss di rete (mai persone)", colonna_server="guild_id"),
    _t("ai_boss_rete", "Boss di rete pubblicati dall'owner", colonne_attore=("creato_da",), server="conserva",
       nota="impostazione globale del bot, non di un server"),
    _t("ai_mostri", "Mostri scritti dall'AI da zero, riusati in ogni server con lo stesso tema", filtro_server=_LIBRERIA_DEL_SERVER,
       nota="libreria comune: resta; quella fatta con la lore di un server (tema che finisce con #<server>) va via con il server"),
    _t("ai_storie_nodi", "Stanze delle storie di dungeon della libreria comune", server="conserva",
       nota="vanno via con la loro storia (ON DELETE CASCADE): quelle della lore di un server spariscono con ai_storie"),
    _t("ai_storie", "Storie di dungeon scritte dall'AI da zero, riusate in ogni server con lo stesso tema", filtro_server=_LIBRERIA_DEL_SERVER,
       nota="libreria comune: resta; quella fatta con la lore di un server (tema che finisce con #<server>) va via con il server"),
    _t("ai_dungeon_giocatori", "Classe e voto di una persona in un dungeon", colonne_utente=("user_id",),
       filtro_server="partita_id IN (SELECT id FROM ai_dungeon_partite WHERE guild_id = $1)",
       filtro_esportazione="user_id = $1", utente="cancella", esporta=True),
    _t("ai_dungeon_partite", "Partite di dungeon di gruppo", colonna_server="guild_id",
       scadenza=Scadenza("creato_il", 90, solo_se="stato = 'finita'")),
    _t("ai_misteri", "Misteri nascosti dall'admin (il codice è solo un'impronta)", colonne_utente=("risolto_da",),
       colonne_attore=("creato_da",), colonna_server="guild_id", utente="anonimizza", anonimizza=(("risolto_da", "0"),),
       esporta=True),
    _t("ai_spiriti", "Spirito scelto da una persona in un server", colonne_utente=("user_id",), colonna_server="guild_id",
       utente="cancella", esporta=True),
    _t("ai_frammenti", "Frammenti di lore sbloccati da una persona in un server", colonne_utente=("user_id",),
       colonna_server="guild_id", utente="cancella", esporta=True),
    _t("ai_riepiloghi", "Riepilogo del server a orario (canale, ora, frequenza, canali letti, ultimo testo)", colonna_server="guild_id"),
    _t("ai_avvisi_parole", "Parole che una persona vuole seguire (avviso quando se ne parla molto)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("ai_ticket_pannelli", "Pannelli ticket con la prima risposta automatica dell'AI", colonna_server="guild_id"),
    _t("ai_ticket_risposte", "Ticket che hanno già avuto la risposta automatica (una sola)", colonna_server="guild_id"),
    _t("ai_standard_allegati", "File delle risposte standard dei ticket, conservati nel database", colonna_server="guild_id"),
    _t("ai_bozze", "Bozze di codice scritte dall'AI per le richieste di comandi approvate dall'owner",
       scadenza=Scadenza("creato_il", 365), nota="riguarda richieste allo sviluppatore, non dati di un server"),
    _t("ai_voce_config", "Scelte della voce di Yokai nel server (accesa, tono, canali dei saluti)", colonna_server="guild_id"),
    _t("ai_vocali", "Testo dietro ogni vocale di Yokai (per «Trascrivi» e «Nella mia lingua»)", colonna_server="guild_id",
       scadenza=Scadenza("creato_il", 90), nota="il testo scritto dal bot per il vocale; sparisce dopo 90 giorni"),
    _t("ai_voce_traduzioni", "Traduzione del testo di un vocale di Yokai, salvata per lingua", colonna_server="guild_id",
       scadenza=Scadenza("creato_il", 90), nota="sparisce con il vocale e dopo 90 giorni"),
    _t("ai_utenti", "Scelte personali sull'AI: assistente acceso o spento, stile imitabile dagli altri", colonne_utente=("user_id",),
       utente="cancella", esporta=True, server="conserva", nota="scelta della persona, valida in ogni server"),
    _t("ai_traguardi", "Traguardi legati all'AI (es. primo comando scoperto con l'AI)", colonne_utente=("user_id",),
       utente="cancella", esporta=True, server="conserva", nota="della persona, validi in ogni server"),
    _t("web_panel_sessions", "Sessioni di accesso al pannello web (solo l'impronta del cookie)",
       colonne_utente=("user_id",), utente="cancella", server="conserva", scadenza=Scadenza("expires_at", 0),
       nota="nessun token di Discord"),
    _t("web_panel_reti", "Reti da cui si è entrati nel pannello web (solo l'impronta firmata), per avvisare di un accesso nuovo",
       colonne_utente=("user_id",), utente="cancella", server="conserva", scadenza=Scadenza("visto_il", 180)),
    _t("web_panel_avviso_accesso", "Scelta personale dell'avviso in privato per un accesso nuovo al pannello web",
       colonne_utente=("user_id",), utente="cancella", esporta=True, server="conserva"),
    _t("web_panel_ruoli", "Ruoli che possono leggere o scrivere nel pannello web del server (catalogo CFG-002)",
       colonne_attore=("impostato_da",), colonna_server="guild_id"),
    _t("web_panel_pubblico", "Cosa il server rende pubblico dal pannello: statistiche, indirizzo della classifica, impronta della chiave API (catalogo STA-012, LIV-062, STA-061)",
       colonne_attore=("api_creata_da",), colonna_server="guild_id", nota="della chiave si salva solo l'impronta"),
    _t("web_panel_avvisi_pref", "Come ognuno vuole ricevere gli avvisi del pannello web (sito o DM) (catalogo CFG-006)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True),
    _t("web_panel_avvisi", "Avvisi del pannello web mostrati nel sito (catalogo CFG-006)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("creato_il", 30), nota="30 giorni, al massimo 50 per persona e per server"),
    _t("ruoli_collegati_twitch", "Collegamento Twitch per i ruoli collegati di Discord: canale, tipo (affiliato o partner) e token cifrati (catalogo ALR-049)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, server="conserva",
       escludi_dall_esportazione=("twitch_token", "twitch_refresh", "discord_token", "discord_refresh"),
       nota="i token stanno solo cifrati e non escono mai in una copia dei dati; «Scollega» e la richiesta di cancellazione dei dati cancellano la riga"),
    _t("ruoli_collegati_verifica", "Collegamento della verifica per i ruoli collegati di Discord: verifica superata, avatar presente e token cifrato (catalogo VER-027)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, server="conserva",
       escludi_dall_esportazione=("discord_token", "discord_refresh"),
       nota="il token sta solo cifrato e non esce mai in una copia dei dati; «Scollega» e la richiesta di cancellazione dei dati cancellano la riga"),
    _t("ruoli_collegati_connessioni", "Se il profilo Discord ha Twitch o Kick collegati (due sì/no, letti solo con il consenso OAuth «connections»; catalogo ALR-049)",
       colonne_utente=("user_id",), utente="cancella", esporta=True, server="conserva",
       nota="nessun nome né ID dei collegamenti; si cancella con «Dimentica» e con la richiesta di cancellazione dei dati"),
    _t("verify_impronte", "Impronte della verifica web (HMAC con sale, mai l'IP in chiaro)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       escludi_dall_esportazione=("impronta",), scadenza=Scadenza("creato_il", 30),
       nota="servono a riconoscere gli account doppi nello stesso server; 30 giorni"),
    _t("verify_paese", "Paese dell'account di chi si verifica dalla pagina web (solo il codice a 2 lettere e la lingua del client)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("creato_il", 30),
       nota="mai l'IP né la città (D53); serve a mettere in attesa i raid; 30 giorni"),
    _t("verify_vpn", "Esito del controllo VPN/proxy nella verifica web (metodo e data; mai l'IP)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("creato_il", 30),
       nota="mai l'IP (D64); l'eccezione «Lascia passare» vale 30 giorni"),
    _t("verify_blocchi", "Ultimo blocco (verifica o account rubato) per server: motivo, per aprire il ticket in privato",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("creato_il", 1), nota="mai l'IP (D65); un giorno"),
    _t("verify_vpn_storico", "Storico dei falsi positivi VPN/proxy lasciati passare dallo staff (server, metodo, data)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       scadenza=Scadenza("creato_il", 180),
       nota="vale negli altri server solo con 3 approvazioni di server, founder e admin diversi in ore diverse (D67); "
            "gli altri server vedono solo il numero, mai nomi, date o metodi (D143); 180 giorni"),
    _t("account_segnali", "IP e impronta del dispositivo (cifrati) per riconoscere i secondi account dei bannati (D183)",
       colonne_utente=("user_id",), utente="cancella", esporta=True,
       escludi_dall_esportazione=("impronta", "cifrato"),
       conserva_utente_se="EXISTS (SELECT 1 FROM ban_vita b WHERE b.user_id = account_segnali.user_id) "
                          "OR EXISTS (SELECT 1 FROM ac_ban a WHERE a.user_id = account_segnali.user_id AND a.tolto_il IS NULL)",
       scadenza=Scadenza("ultimo_il", 365, solo_se="NOT EXISTS (SELECT 1 FROM ban_vita b WHERE b.user_id = account_segnali.user_id) "
                                  "AND NOT EXISTS (SELECT 1 FROM ac_ban a WHERE a.user_id = account_segnali.user_id AND a.tolto_il IS NULL)"),
       nota="D183: AES-256-GCM, chiave VERIFY_IP_ENCRYPTION_KEY; li vede solo il proprietario del bot; 365 giorni; "
            "per chi e' bannato dalla rete o dall'anticheat restano (servono a riconoscere i secondi account)"),
    _t("codici_caso", "Codice di caso al posto del nome di chi ha chiesto la cancellazione: lo legge solo il proprietario (D185)",
       colonne_utente=("user_id",), utente="conserva", server="conserva",
       nota="il legame codice -> ID resta per le richieste delle autorita'; mai mostrato ai server"),
    _t("ban_vita", "Segno di ban a vita dalla rete iYokai: solo ID, numero, data e motivo (D183)",
       colonne_utente=("user_id",), utente="conserva", server="conserva", esporta=True,
       nota="resta anche dopo la cancellazione dei dati e la scadenza delle copie (D183): sicurezza della rete"),
    _t("verify_ip", "IP della verifica web, cifrati: li vede solo il proprietario del bot (mai gli admin, mai i log)",
       colonne_utente=("user_id",), colonna_server="guild_id", utente="cancella", esporta=True,
       escludi_dall_esportazione=("ip_impronta", "ip_cifrato"), conserva_utente_se="motivo IN ('ban', 'kick')",
       scadenza=Scadenza(
           "LEAST(CASE WHEN motivo IN ('ban', 'sblocco') THEN scade_il ELSE LEAST(COALESCE(scade_il, ultimo_il + interval '365 days'), ultimo_il + interval '365 days') END, "
           "(SELECT p.left_at + interval '30 days' FROM guild_presence p WHERE p.guild_id = verify_ip.guild_id))", 0),
       nota="D67: AES-256-GCM, chiave VERIFY_IP_ENCRYPTION_KEY; 30 giorni dopo l'uscita della persona o del bot dal "
            "server (la cancellazione dei dati arriva prima); dopo un kick 180 giorni; dopo un ban un anno dal "
            "ban (la richiesta di cancellazione di chi è bannato o espulso si gestisce a mano); tetto di 365 giorni"),
    _t("verify_doppi", "Account doppi trovati dalla verifica web, per lo staff",
       colonne_utente=("user_id", "altro_user_id"), colonna_server="guild_id", utente="cancella",
       esporta=True, escludi_dall_esportazione=("user_id", "altro_user_id"), scadenza=Scadenza("trovato_il", 90),
       nota="un avviso allo staff, mai un ban automatico; 90 giorni; la copia non dice chi è l'altro account"),
    # ---------------------------------------------------------------- istanza NSFW (NF-23)
    # Le tabelle del server le cancella l'istanza NSFW 90 giorni dopo la SUA uscita (nsfw_presenza,
    # core/nsfw/nsfw_autopost_worker.py): l'uscita del bot principale non le tocca.
    _t("nsfw_config", "Scelte del server per l'istanza NSFW (attiva, lista permessa)", colonne_attore=("attivato_da",),
       colonna_server="guild_id", server="conserva", nota="D6 sulla presenza del bot NSFW (nsfw_presenza)"),
    _t("nsfw_autopost", "Pubblicazione automatica NSFW per canale", colonne_attore=("creato_da",),
       colonna_server="guild_id", server="conserva", nota="D6 sulla presenza del bot NSFW (nsfw_presenza)"),
    _t("nsfw_registro", "Registro dei contenuti NSFW pubblicati, con l'impronta dell'immagine",
       colonna_server="guild_id", server="conserva", scadenza=Scadenza("inviato_il", 90),
       nota="nessuna persona; 90 giorni; D6 sulla presenza del bot NSFW"),
    _t("nsfw_presenza", "Quando il bot NSFW è uscito da ogni server", colonna_server="guild_id", server="conserva",
       nota="nessuna persona; la riga si toglie con la cancellazione dei dati NSFW del server"),
    _t("nsfw_bloccati", "Contenuti NSFW bloccati in tutti i server (impronta e id della fonte)",
       colonne_attore=("segnalato_da",), colonna_server="guild_id", server="conserva",
       nota="blocco di sicurezza comune: resta anche quando il server se ne va"),
    _t("nsfw_eta", "Data di nascita dichiarata sul sito per usare il bot NSFW (D195), con momento, versione del testo ed esito",
       colonne_utente=("user_id",), utente="cancella", conserva_utente_se="bloccato", esporta=True,
       anonimizza_json=(
           "UPDATE nsfw_eta SET data_nascita = NULL, dichiarata_il = NULL, versione_testo = NULL WHERE user_id = $1 AND bloccato",
       ),
       nota="alla cancellazione resta solo il blocco di chi risulta minorenne (motivo legale): senza data, solo ID, esito e motivo"),
    _t("nsfw_eta_registro", "Registro delle azioni dello staff sulla dichiarazione dell'età NSFW (blocco, sblocco, correzione)",
       colonne_utente=("user_id",), colonne_attore=("staff_id",), utente="cancella", esporta=True,
       conserva_utente_se="EXISTS (SELECT 1 FROM nsfw_eta e WHERE e.user_id = nsfw_eta_registro.user_id AND e.bloccato)",
       nota="resta solo per chi ha ancora il blocco da minorenne"),
    _t("nsfw_eta_verifica", "Esito della verifica dell'età con selfie per il bot NSFW (D204): maggiorenne sì/no, età stimata, fornitore e data. Il selfie non si conserva",
       colonne_utente=("user_id",), utente="cancella", conserva_utente_se="esito = 'minorenne'", esporta=True,
       anonimizza_json=(
           "UPDATE nsfw_eta_verifica SET eta_stimata = NULL, verificata_il = date_trunc('month', verificata_il) WHERE user_id = $1 AND esito = 'minorenne'",
       ),
       nota="alla cancellazione resta solo l'esito «minorenne» (motivo legale), senza età stimata"),
    _t("nsfw_eta_sessioni", "Sessioni di verifica dell'età con selfie, monouso e di un'ora (D204): id della sessione presso il fornitore e impronta dello stato",
       colonne_utente=("user_id",), utente="cancella", esporta=False,
       nota="nessun selfie e nessun dato del documento: solo il collegamento tra la persona e la sessione del fornitore"),
)
# fmt: on

_PER_NOME = {t.nome: t for t in REGISTRO}


def tabella(nome: str) -> TabellaDati:
    return _PER_NOME[nome]


def nomi_dichiarati() -> frozenset[str]:
    return frozenset(_PER_NOME)


def identificatori_validi() -> bool:
    """True se ogni nome di tabella e di colonna nel registro è un semplice identificatore."""
    for t in REGISTRO:
        nomi = [t.nome, *t.colonne_utente, *t.colonne_attore]
        if t.colonna_server:
            nomi.append(t.colonna_server)
        nomi.extend(c for c, _ in t.anonimizza)
        if not all(_IDENTIFICATORE.match(n) for n in nomi):
            return False
    return True


def tabelle_con_utente() -> tuple[TabellaDati, ...]:
    return tuple(t for t in REGISTRO if t.colonne_utente)


def tabelle_esportabili() -> tuple[TabellaDati, ...]:
    return tuple(t for t in REGISTRO if t.esporta and t.colonne_utente)


def tabelle_con_scadenza() -> tuple[TabellaDati, ...]:
    return tuple(t for t in REGISTRO if t.scadenza is not None)
