"""
core/tornei/tornei_piattaforme_logic.py
=======================================
La piattaforma del giocatore nei tornei (D202): quali sono, come si controllano, chi usa l'anticheat e quali tipi di account collegati si mostrano
allo staff. Funzioni pure, senza Discord né database.
Funzioni coperte: SPEC D.17 (#179, D202)
"""

from __future__ import annotations

from core import iyokai_ac_logic as logica

PC = "pc"
PIATTAFORME = ("pc", "playstation", "xbox", "switch", "mobile")
PREDEFINITE = (PC,)
MAX_REGOLA_CONTROLLI = 500
ETICHETTE = {"pc": "PC", "playstation": "PlayStation", "xbox": "Xbox", "switch": "Switch", "mobile": "Mobile"}
ETICHETTE_ACCOUNT = {"battlenet": "Battle.net", "epicgames": "Epic Games", "leagueoflegends": "League of Legends", "playstation": "PlayStation",
                     "riotgames": "Riot Games", "steam": "Steam", "xbox": "Xbox"}
# I tipi di connessione Discord che dicono qualcosa sul gioco. Tutto il resto (social, musica, ...) non si salva mai.
TIPI_ACCOUNT_GIOCO = ("battlenet", "epicgames", "leagueoflegends", "playstation", "riotgames", "steam", "xbox")


def usa_anticheat(piattaforma: object) -> bool:
    """L'anticheat vale solo per chi gioca da PC (D202)."""
    return piattaforma == PC


def normalizza(valore: object) -> str | None:
    """Una piattaforma valida in minuscolo, altrimenti None."""
    if not isinstance(valore, str):
        return None
    pulito = valore.strip().lower()
    return pulito if pulito in PIATTAFORME else None


def normalizza_elenco(valori: object) -> list[str]:
    """Le piattaforme ammesse dal torneo, senza doppi e nell'ordine fisso. Un elenco vuoto o con valori sconosciuti dà `ac_piattaforma_non_valida`."""
    if not isinstance(valori, (list, tuple, set)) or not valori:
        raise logica.ErroreAC("ac_piattaforma_non_valida")
    trovate = {normalizza(v) for v in valori}
    if None in trovate:
        raise logica.ErroreAC("ac_piattaforma_non_valida")
    return [p for p in PIATTAFORME if p in trovate]


def scegli(dichiarata: object, ammesse: list[str]) -> str:
    """
    La piattaforma da salvare all'iscrizione. Se la persona non la dice e il torneo ne ammette una sola, è quella; se ne ammette più di una
    deve dirla (`ac_piattaforma_richiesta`). Una piattaforma non ammessa dal torneo dà `ac_piattaforma_non_ammessa`.
    """
    if dichiarata is None:
        if len(ammesse) == 1:
            return ammesse[0]
        raise logica.ErroreAC("ac_piattaforma_richiesta")
    piattaforma = normalizza(dichiarata)
    if piattaforma is None:
        raise logica.ErroreAC("ac_piattaforma_non_valida")
    if piattaforma not in ammesse:
        raise logica.ErroreAC("ac_piattaforma_non_ammessa")
    return piattaforma


def pulisci_regola(testo: object) -> str | None:
    """La regola scritta dei controlli dello staff; vuota = nessuna regola."""
    pulito = logica.pulisci(testo, MAX_REGOLA_CONTROLLI)
    return pulito or None


def tipi_gioco(tipi: object) -> list[str]:
    """Dai tipi delle connessioni del profilo tiene solo quelli di gioco, in ordine, senza doppi. Mai nomi né ID."""
    if not isinstance(tipi, list):
        return []
    trovati = {t.lower() for t in tipi if isinstance(t, str)}
    return [t for t in TIPI_ACCOUNT_GIOCO if t in trovati]
