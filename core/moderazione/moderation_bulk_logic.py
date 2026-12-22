"""
core/moderazione/moderation_bulk_logic.py
=========================================
Azioni di moderazione su più utenti insieme: lettura dell'elenco (ID o
menzioni), riepilogo dell'esito e tetto di usi all'ora per ban e kick in
massa e per `/admin-ruoli massa` (il bot agisce al posto dello staff: l'anti-nuke
non lo conta).
Senza Discord. Il tetto vive in memoria: un riavvio lo azzera.
Funzioni coperte: SPEC §5.1 (MOD-002…006)
"""

from __future__ import annotations

import re

from core.bounded_cache import BoundedCache
from core.i18n import t

# Utenti al massimo in un comando: ognuno costa una o due chiamate a Discord.
MAX_UTENTI_MASSA = 50
# Testo dell'opzione con gli utenti: 50 menzioni da 22 caratteri più separatori.
MAX_TESTO_UTENTI = 1500

# Ban e kick in massa: usi per moderatore e per azione nell'ultima ora.
MAX_USI_ORA = 2
FINESTRA_USI_SECONDI = 3600
_usi: BoundedCache[tuple[int, int, str], list[float]] = BoundedCache(max_size=5000)

_ID = re.compile(r"(?<!\d)(\d{15,20})(?!\d)")


def leggi_utenti(testo: str) -> tuple[list[int], bool]:
    """
    Gli ID utente nel testo (menzioni o numeri, separati come si vuole),
    senza doppioni e nell'ordine scritto. Il secondo valore è True se
    l'elenco superava MAX_UTENTI_MASSA ed è stato tagliato.
    """
    visti: list[int] = []
    for grezzo in _ID.findall(testo or ""):
        uid = int(grezzo)
        if uid not in visti:
            visti.append(uid)
    return visti[:MAX_UTENTI_MASSA], len(visti) > MAX_UTENTI_MASSA


def riepilogo(fatti: list[str], saltati: list[str], limite: int = 3900, lingua: str = "it") -> str:
    """Testo del riepilogo: chi è stato toccato e chi è stato saltato, con il motivo."""
    righe = [t("modmassa_fatti", lingua, n=len(fatti))] + [f"• {r}" for r in fatti]
    if saltati:
        righe += [t("modmassa_saltati", lingua, n=len(saltati))] + [f"• {r}" for r in saltati]
    testo = "\n".join(righe)
    return testo if len(testo) <= limite else testo[: limite - 1] + "…"


def prenota_uso(guild_id: int, user_id: int, azione: str, adesso: float) -> bool:
    """
    Segna un uso se c'è posto (MAX_USI_ORA nella finestra); False se il tetto è raggiunto.
    Con `user_id` 0 il tetto vale per tutto il server (`/admin-ruoli massa`).
    """
    chiave = (guild_id, user_id, azione)
    usi = [t for t in (_usi.get(chiave) or []) if adesso - t < FINESTRA_USI_SECONDI]
    libero = len(usi) < MAX_USI_ORA
    if libero:
        usi.append(adesso)
    _usi.set(chiave, usi)
    return libero


def azzera_usi() -> None:
    """Per i test: svuota il conteggio degli usi."""
    _usi.clear()
