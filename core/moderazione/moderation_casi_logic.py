"""
core/moderazione/moderation_casi_logic.py
=========================================
Regole dei casi di moderazione che non hanno bisogno di Discord: durata nuova di un caso,
testo dell'esportazione dei casi di un membro, tipi di caso che possono scadere.
Funzioni coperte: SPEC §5.3 (MOD-012, MOD-043, MOD-048)
"""

from __future__ import annotations

from datetime import datetime

from core.i18n import t

# Tipi di caso che hanno una fine e quindi una durata da cambiare.
TIPI_CON_DURATA = ("tempban", "timeout", "mute_role")
MAX_TIMEOUT_S = 28 * 86400  # limite di Discord per il timeout
# MOD-048: un caso di questi tipi «attivo» vuol dire sanzione in corso (appello, durata, sban):
# non scade mai da solo, anche se l'ha dato l'AutoMod.
TIPI_SENZA_SCADENZA = ("ban", "tempban", "softban", "isolamento", "timeout", "mute_role")


def caso_puo_scadere(tipo: str) -> bool:
    """True se un caso AutoMod di questo tipo può smettere di contare dopo i giorni scelti."""
    return tipo not in TIPI_SENZA_SCADENZA


def errore_durata_caso(tipo: str, attivo: bool, secondi: int, lingua: str = "it") -> str | None:
    """None se si può cambiare la durata, altrimenti il motivo nella `lingua` di chi legge."""
    if tipo not in TIPI_CON_DURATA:
        return t("casi_durata_senza", lingua)
    if not attivo:
        return t("casi_durata_finito", lingua)
    if tipo == "timeout" and secondi > MAX_TIMEOUT_S:
        return t("casi_durata_timeout_max", lingua)
    return None


def _data(valore: datetime | None) -> str:
    return valore.strftime("%d/%m/%Y %H:%M") if valore else "-"


def testo_esportazione(utente_id: int, casi, note) -> str:
    """Testo semplice con tutti i casi e le note di un membro, dal più vecchio."""
    righe = [f"Casi di moderazione dell'utente {utente_id}", f"Casi: {len(casi)} - Note: {len(note)}", ""]
    for c in casi:
        stato = "attivo" if c.active else "finito/revocato"
        durata = f", durata {c.duration_seconds} s" if c.duration_seconds else ""
        righe.append(
            f"Caso #{c.case_number} - {c.action_type} - {_data(c.created_at)} - "
            f"moderatore {c.moderator_id} - {stato}{durata}"
        )
        righe.append(f"  Motivo: {c.reason or 'nessuno'}")
    if note:
        righe += ["", "Note"]
        for n in note:
            righe.append(f"Nota #{n.id} - {_data(n.created_at)} - moderatore {n.moderator_id}")
            righe.append(f"  {n.note}")
    return "\n".join(righe) + "\n"
