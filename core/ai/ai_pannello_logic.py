"""
core/ai/ai_pannello_logic.py
============================
Dati per le pagine AI del pannello web: righe di «Uso dell'AI» dal registro dei dati e lettura sicura dei campi dei
moduli. Nessun accesso a Discord né alla rete.
Funzioni coperte: SPEC §25.91, §25.93 (AI-R-098, AI-R-100)
"""

from __future__ import annotations

from dataclasses import dataclass

from core.data_registry import REGISTRO
from core.i18n import t


@dataclass(frozen=True)
class RigaUso:
    nome: str
    cosa: str
    quanto: str
    chi: str


def _quanto(voce, lingua: str) -> str:
    if voce.scadenza is not None:
        return t("pw_uso_giorni", lingua, giorni=voce.scadenza.giorni)
    return t("pw_uso_funzione", lingua) if voce.server == "cancella" else t("pw_uso_conservato", lingua)


def _chi(voce, lingua: str) -> str:
    if voce.utente == "cancella":
        return t("pw_uso_persona_cancella", lingua)
    if voce.utente == "anonimizza":
        return t("pw_uso_persona_anonima", lingua)
    return t("pw_uso_server", lingua) if voce.colonna_server else t("pw_uso_non_personale", lingua)


def righe_uso(lingua: str = "it") -> list[RigaUso]:
    """Le tabelle dell'AI (nome che inizia con `ai_`) con cosa tengono, per quanto e di chi sono, nella lingua della pagina."""
    return [RigaUso(v.nome, v.descrizione, _quanto(v, lingua), _chi(v, lingua)) for v in REGISTRO if v.nome.startswith("ai_")]


def numeri(testo: object) -> list[int]:
    """Gli id scritti nei campi del modulo (solo cifre, al massimo 20)."""
    esito: list[int] = []
    for pezzo in (testo if isinstance(testo, list) else [testo]):
        s = str(pezzo)
        if s.isascii() and s.isdigit() and len(s) <= 20:
            esito.append(int(s))
    return esito
