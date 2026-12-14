"""
core/tornei_flusso_logic.py
===========================
Regole pure del flusso di un torneo con l'AC (D197): orari previsti, finestre dei 10 e dei 5 minuti, motivo fisso dell'esclusione.
Niente database e niente Discord: si prova con date finte.
Funzioni coperte: SPEC D.17 (#179, D197)
Dipende da: core/iyokai_ac_logic.py
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from core.iyokai_ac_logic import ErroreAC, orario_da_testo

CONSENSO_MINUTI = 10      # il giocatore accetta l'AC entro 10 minuti dall'inizio
RIAVVIO_MINUTI = 5        # a 5 minuti dall'inizio il Desktop riavvia il PC
ANTICIPO_MINIMO_MINUTI = CONSENSO_MINUTI + 5  # un torneo con l'AC si programma con almeno questo anticipo
MOTIVO_ESCLUSIONE = "rifiuto_ac"  # la chiave: il testo è `ac_esclusione_motivo` nella lingua di chi legge
MOTIVO_MANOMISSIONE = "manomissione_ac"  # testo `ac_esclusione_motivo_manomissione`
MOTIVI = (MOTIVO_ESCLUSIONE, MOTIVO_MANOMISSIONE)
TOGLI = "-"               # un orario scritto «-» si toglie


def _orario(testo: object, attuale, ora: datetime):
    """`None` = invariato, «-» = toglie, altrimenti l'orario scritto (UTC se manca il fuso)."""
    if testo is None:
        return attuale
    if isinstance(testo, str) and testo.strip() == TOGLI:
        return None
    if not isinstance(testo, str) or not testo.strip():
        return attuale
    return orario_da_testo(testo, ora)


def risolvi_orari(inizio: object, fine: object, anticheat: bool | None, attuali: dict | None = None, ora: datetime | None = None) -> dict:
    """
    I valori da salvare: `inizio_previsto`, `fine_prevista`, `ac_richiesto`. Errori: `ac_orario_non_valido`, `ac_orari_incoerenti` (la fine
    non viene dopo l'inizio), `ac_orario_inizio_mancante` (un torneo con l'AC ha bisogno dell'inizio) e `ac_orario_troppo_vicino`
    (con l'AC l'inizio è lontano almeno 15 minuti: servono i 10 del consenso e il tempo di avvisare).
    """
    ora = ora or datetime.now(timezone.utc)
    attuali = attuali or {}
    if anticheat is not None and not isinstance(anticheat, bool):
        raise ErroreAC("ac_regola_non_valida")
    nuovo_inizio = _orario(inizio, attuali.get("inizio_previsto"), ora)
    nuova_fine = _orario(fine, attuali.get("fine_prevista"), ora)
    ac = bool(attuali.get("ac_richiesto")) if anticheat is None else anticheat
    if nuovo_inizio is not None and nuova_fine is not None and nuova_fine <= nuovo_inizio:
        raise ErroreAC("ac_orari_incoerenti")
    if ac:
        if nuovo_inizio is None:
            raise ErroreAC("ac_orario_inizio_mancante")
        cambiato = nuovo_inizio != attuali.get("inizio_previsto") or not attuali.get("ac_richiesto")
        if cambiato and nuovo_inizio < ora + timedelta(minutes=ANTICIPO_MINIMO_MINUTI):
            raise ErroreAC("ac_orario_troppo_vicino", minuti=ANTICIPO_MINIMO_MINUTI)
    return {"inizio_previsto": nuovo_inizio, "fine_prevista": nuova_fine, "ac_richiesto": ac}


def scadenza_consenso(inizio: datetime) -> datetime:
    return inizio - timedelta(minutes=CONSENSO_MINUTI)


def momento_riavvio(inizio: datetime) -> datetime:
    return inizio - timedelta(minutes=RIAVVIO_MINUTI)


MAX_DURATA_TORNEO_MINUTI = 30 * 24 * 60
MARGINE_FINE_MINUTI = 120
FINE_PREDEFINITA_ORE = 12  # senza una fine prevista il torneo si conta lungo mezza giornata dall'inizio


def durata_fino_alla_fine(torneo, durata_minuti: int, ora: datetime | None = None) -> int:
    """
    In un torneo con l'AC il consenso vale fino alla chiusura (D172): la durata arriva alla fine prevista (o a 12 ore dall'inizio) più due
    ore di margine, al massimo 30 giorni. Negli altri tornei resta la durata scelta dalla persona.
    """
    if not torneo["ac_richiesto"] or torneo["inizio_previsto"] is None:
        return durata_minuti
    ora = ora or datetime.now(timezone.utc)
    fine = torneo["fine_prevista"] or torneo["inizio_previsto"] + timedelta(hours=FINE_PREDEFINITA_ORE)
    fino_a_fine = int((fine - ora).total_seconds() // 60) + MARGINE_FINE_MINUTI
    return max(durata_minuti, min(MAX_DURATA_TORNEO_MINUTI, fino_a_fine))


def campi_flusso(torneo, ora: datetime | None = None) -> dict:
    """
    I campi del flusso che `/api/ac/tornei` dà al Desktop: se il torneo richiede l'AC, inizio e fine previsti, l'ora del riavvio forzato
    (T-5) e il limite del consenso (T-10). Date ISO in UTC o None.
    """
    def iso(valore):
        return valore.astimezone(timezone.utc).isoformat() if valore else None

    inizio = torneo["inizio_previsto"]
    return {"ac_richiesto": bool(torneo["ac_richiesto"]), "inizio_previsto": iso(inizio), "fine_prevista": iso(torneo["fine_prevista"]),
            "riavvio_alle": iso(momento_riavvio(inizio)) if inizio and torneo["ac_richiesto"] else None,
            "consenso_entro": iso(scadenza_consenso(inizio)) if inizio and torneo["ac_richiesto"] else None}
