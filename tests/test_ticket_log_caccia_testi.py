"""
tests/test_ticket_log_caccia_testi.py
=====================================
Frasi fisse dei ticket e dei log spostate in locales/ (issue #170, voce 7). Senza database.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import core.ui_base as ui_base
from cogs.logging import logs_query
from core.i18n import t
from tests.support.discord_fakes import fake_interaction

LINGUE = ["de", "en-US", "es-ES", "fr", "it", "ja", "ko", "ru", "uk", "zh-CN"]
CHIAVI = [
    "tickets_passato_a", "tickets_non_puoi_rimuovere_il_bot", "tickets_motivo_chiusura_accettata",
    "tickets_motivo_nessuna_risposta", "tickets_motivo_inattivita", "tickets_ragione_inattivita",
    "tickets_motivo_utente_uscito", "tickets_ragione_utente_uscito", "log_nessuno", "log_query_da",
    "log_query_caso", "log_query_storico_ruolo", "log_query_export_completo", "log_query_export_file",
    "err_imprevisto",
]
RADICE = Path(__file__).resolve().parent.parent / "locales"


@pytest.mark.parametrize("lingua", LINGUE)
def test_le_frasi_nuove_ci_sono_in_tutte_le_lingue(lingua):
    testi = json.loads((RADICE / lingua / "testi.json").read_text(encoding="utf-8"))
    assert [k for k in CHIAVI if not testi.get(k)] == []


def test_le_frasi_in_inglese_non_sono_in_italiano():
    for chiave in CHIAVI:
        if chiave in ("log_query_caso", "log_query_storico_ruolo", "log_nessuno"):
            continue
        assert t(chiave, "en-US") != t(chiave, "it"), chiave


def test_riga_dello_storico_in_inglese():
    voce = SimpleNamespace(
        id=1, event_type="ban", created_at=datetime.now(timezone.utc), actor_id=5, case_number=9, details=None
    )
    riga = logs_query._format_entry(voce, "en-US")
    assert "by <@5>" in riga and "(case #9)" in riga
    assert "da <@" not in riga


async def test_errore_di_un_bottone_usa_la_lingua_dell_utente(monkeypatch):
    monkeypatch.setattr(ui_base, "testo_per", AsyncMock(return_value="An unexpected error occurred."))
    i = fake_interaction()

    await ui_base._rispondi_con_errore(i, RuntimeError("x"))

    assert i.response.send_message.call_args.args[0] == "An unexpected error occurred."
    assert ui_base.testo_per.await_args.args[1] == "err_imprevisto"
