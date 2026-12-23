"""
core/utilita/cartelle.py
========================
Le cartelle di lavoro del bot si creano da sole all'avvio, in un punto solo (AU, D161): `logs/`, `data/` e le sue
sottocartelle, la cache della voce e la cartella della radio locale. Un errore (permessi) non ferma l'avvio: si
scrive un avviso e il modulo che ne ha bisogno dirà il suo.
Funzioni coperte: SPEC D.14 (AU, #108)
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

logger = logging.getLogger("iyokai.cartelle")

# Relative alla radice del bot.
CARTELLE_FISSE = ("logs", "data", "data/automod", "data/voce_cache", "data/rilasci", "data/copie_db")
# Variabili del .env che indicano una cartella di lavoro da creare (se scritte).
VARIABILI_CARTELLA = ("VOCE_CACHE_DIR", "MAIN_RADIO_LOCAL_FOLDER", "MUSICA_CARTELLA_OWNER", "LINK_LISTE_CARTELLA", "VPN_DATI_CARTELLA")


def cartelle_da_creare(radice: Path, ambiente: dict | None = None) -> list[Path]:
    """L'elenco (senza doppioni) delle cartelle: quelle fisse e quelle scelte nel .env."""
    ambiente = os.environ if ambiente is None else ambiente
    trovate: list[Path] = [radice / c for c in CARTELLE_FISSE]
    for nome in VARIABILI_CARTELLA:
        valore = (ambiente.get(nome) or "").strip()
        if valore:
            trovate.append(radice / valore)  # un percorso assoluto sostituisce la radice
    visti: list[Path] = []
    for p in trovate:
        if p not in visti:
            visti.append(p)
    return visti


def crea_cartelle(radice: Path, ambiente: dict | None = None) -> list[Path]:
    """Crea ciò che manca; torna le cartelle che esistono alla fine. Idempotente."""
    pronte: list[Path] = []
    for cartella in cartelle_da_creare(radice, ambiente):
        try:
            cartella.mkdir(parents=True, exist_ok=True)
            pronte.append(cartella)
        except OSError as exc:
            logger.warning("Non riesco a creare la cartella %s: %s", cartella, exc)
    return pronte
