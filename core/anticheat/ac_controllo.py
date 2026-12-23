"""
core/anticheat/ac_controllo.py
==============================
Cosa fa il server quando l'AC di un giocatore non torna (D197, aggiunta del 13/12/2026), in casi ben distinti:
- `copia_trovata`: la pulizia ha trovato copie dei file dell'AC sui dischi. Solo un avviso allo staff del torneo, che decide.
- segnali (`segnala_staff`): build della persona già sostituita che si ripete, risposte tardive o lente alle domande a sorpresa, rapporto
  che non torna con lo stato vero del torneo (D210), stessa EK in due sessioni aperte, EK o HWID cambiati durante il torneo. Sono guasti possibili (ricambio non finito, rete, PC sospeso) o prove deboli: solo un
  avviso allo staff, MAI un'esclusione. `segnala_staff_una_volta` non ripete lo stesso avviso entro mezz'ora.
- `manomissione` (solo se certa): impronta di un altro torneo o di un altro giocatore, file alterato, firma non valida.
  Accesso bloccato in automatico ed esclusione dal torneo di lui e della sua squadra, motivo fisso «tentata manomissione
  dell'anticheat», avviso allo staff con utente e squadra. È un'esclusione dal torneo, non un ban (D164, D190).
L'esclusione la fa il lato tornei (scheda TR1): registra la sua funzione con `al_manomissione(...)`; qui si decide, si salva la
prova una volta sola per torneo e persona e si chiama l'esclusione solo la prima volta.
Funzioni coperte: SPEC D.19 (#179, D197)
Dipende da: core/repositories/tornei_repo.py
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from core.repositories.tornei_repo import tornei_repo as repo

logger = logging.getLogger("iyokai.ac_controllo")

MOTIVO_FISSO = "tentata manomissione dell'anticheat"
CHIAVE_MOTIVO = "ac_motivo_manomissione"  # chiave dei testi per le lingue
CAUSE = ("altro_torneo", "altro_giocatore", "file_alterato", "firma_non_valida")   # solo manomissioni certe: escludono
# Guasti possibili o prove deboli: solo un avviso allo staff. Il testo è `ac_staff_segnale_<tipo>` nelle lingue.
SEGNALI = ("build_scaduta", "risposte_tardive", "stato_torneo_diverso", "risposta_lenta", "ek_condivisa", "hwid_cambiati_in_torneo", "pc_non_controllato")
RIPETI_DOPO_S = 1800          # lo stesso avviso (torneo, persona, tipo, dettaglio) non si ripete entro mezz'ora
_MAX_RICORDATI = 4096
_ricordati: dict[tuple, float] = {}
ESITO_COPIA, ESITO_MANOMISSIONE = "copia_trovata", "manomissione"

_esclusioni: list = []
_segnali: list = []


@dataclass(frozen=True)
class Manomissione:
    torneo_id: int
    user_id: int
    causa: str
    nuova: bool              # prima prova per torneo e persona: l'esclusione parte adesso
    motivo: str = MOTIVO_FISSO


def al_manomissione(funzione) -> None:
    """Il lato tornei registra qui `async funzione(manomissione: Manomissione)` che esclude giocatore e squadra. Una volta sola."""
    if funzione not in _esclusioni:
        _esclusioni.append(funzione)


async def causa_impronta(torneo_id: int, user_id: int, variante: object) -> str:
    """Perché un'impronta non è quella della build in uso: di un'altra build della persona (vecchia), di un altro torneo, di un altro giocatore, o di nessuno (file alterato)."""
    if not isinstance(variante, str):
        return "file_alterato"
    if await repo.build_per_variante(torneo_id, user_id, variante) is not None:
        return "build_vecchia"
    altra = await repo.build_con_variante(variante)
    if altra is None:
        return "file_alterato"
    return "altro_torneo" if altra["user_id"] == user_id else "altro_giocatore"


async def esito_manomissione(torneo_id: int, user_id: int, causa: str, dettaglio: dict | None = None) -> Manomissione:
    """
    Registra la manomissione (la prima per torneo e persona) e, se è nuova, chiama l'esclusione registrata dal lato tornei.
    Un errore dell'esclusione non perde la prova: resta nel database e nel log, e lo staff la vede.
    """
    if causa not in CAUSE:
        raise ValueError(causa)  # errore di programmazione, mai mostrato agli utenti
    nuova = await repo.registra_manomissione(torneo_id, user_id, causa, dettaglio or {})
    esito = Manomissione(torneo_id, user_id, causa, nuova)
    if nuova:
        for funzione in list(_esclusioni):
            try:
                await funzione(esito)
            except Exception as errore:  # l'esclusione la ritenta lo staff: la prova è salvata
                logger.error("Esclusione per manomissione non riuscita (torneo %s, %s).", torneo_id, type(errore).__name__)
    return esito


def al_segnale(funzione) -> None:
    """Chi ha il bot registra qui `async funzione(torneo_id, user_id, tipo, dati)` che avvisa lo staff del torneo. Una volta sola."""
    if funzione not in _segnali:
        _segnali.append(funzione)


async def segnala_staff(torneo_id: int, user_id: int, tipo: str, dati: dict) -> None:
    """Un segnale per lo staff, MAI un'esclusione: build già sostituita che si ripete, risposte tardive alle domande. Non alza errori."""
    if tipo not in SEGNALI:
        raise ValueError(tipo)  # errore di programmazione, mai mostrato agli utenti
    for funzione in list(_segnali):
        try:
            await funzione(torneo_id, user_id, tipo, dati)
        except Exception as errore:
            logger.warning("Segnale dell'AC allo staff non mandato (torneo %s, %s).", torneo_id, type(errore).__name__)


async def segnala_staff_una_volta(torneo_id: int, user_id: int, tipo: str, dati: dict, chiave: str = "", ora=time.monotonic) -> bool:
    """Come `segnala_staff`, ma lo stesso avviso (stessa `chiave`) entro RIPETI_DOPO_S non riparte. True se è partito."""
    adesso = ora()
    voce = (torneo_id, user_id, tipo, chiave)
    if adesso - _ricordati.get(voce, float("-inf")) < RIPETI_DOPO_S:
        return False
    if len(_ricordati) >= _MAX_RICORDATI:
        for vecchia in [k for k, v in _ricordati.items() if adesso - v >= RIPETI_DOPO_S] or list(_ricordati)[:_MAX_RICORDATI // 2]:
            _ricordati.pop(vecchia, None)
    _ricordati[voce] = adesso
    await segnala_staff(torneo_id, user_id, tipo, dati)
    return True


def esito_copie(copie: list[dict]) -> str | None:
    """`copia_trovata` se la pulizia ha trovato copie: solo un avviso allo staff, nessuna azione automatica."""
    return ESITO_COPIA if copie else None


__all__ = ["CAUSE", "SEGNALI", "al_segnale", "segnala_staff", "ESITO_COPIA", "ESITO_MANOMISSIONE", "MOTIVO_FISSO", "Manomissione", "al_manomissione", "causa_impronta",
           "esito_copie", "esito_manomissione"]
