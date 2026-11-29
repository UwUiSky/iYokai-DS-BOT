"""
tests/test_nascoste_lingue.py
=============================
Le frasi «nascoste» di ticket, log e vocali escono nella lingua richiesta (SPEC 21.1, #77): errori che portano la
chiave, esiti dell'apertura, riassunto delle opzioni, transcript, etichette degli interruttori dei log.
Funzioni coperte: SPEC 21.1 (lingue)
"""

import pytest

from core import log_eventi_logic as eventi
from core import message_log_logic as ml
from core import ticket_logic as tl
from core import ticket_opzioni_logic as op
from core import ticket_form_logic as form
from core import i18n
from core.i18n import ErroreTesto, t
from datetime import datetime, timezone


def test_un_errore_con_chiave_si_traduce_e_resta_un_valueerror():
    with pytest.raises(ValueError) as e:
        op.leggi_orari("")
    assert isinstance(e.value, ErroreTesto)
    assert i18n.testo_errore(e.value, "it") == t("ticket_opz_orari_vuoti", "it")
    assert i18n.testo_errore(e.value, "en-US") == t("ticket_opz_orari_vuoti", "en-US") != i18n.testo_errore(e.value, "it")
    assert str(e.value) == "ticket_opz_orari_vuoti"  # mai una frase sbagliata se non si traduce


def test_gli_errori_dei_moduli_portano_la_chiave():
    with pytest.raises(form.ErroreConfigurazione) as e:
        form.voto_valido(99)
    assert e.value.testo("en-US").startswith("The rating")
    assert e.value.testo("it").startswith("Il voto")


def test_il_rifiuto_di_apertura_si_scrive_nella_lingua_giusta():
    s = op.Situazione(in_lista_nera=True)
    esito = op.decidi_apertura(op.Richiedente(1, frozenset()), s, datetime(2026, 11, 23, 10, tzinfo=timezone.utc))
    assert esito.testo("it") == t("ticket_opz_lista_nera", "it")
    assert esito.testo("de") == t("ticket_opz_lista_nera", "de") != esito.testo("it")


def test_il_testo_dell_admin_fuori_orario_non_si_traduce():
    s = op.Situazione(opzioni=op.Opzioni(orari="lun-ven 09:00-18:00", fuori_orario_testo="Siamo chiusi"))
    domenica = datetime(2026, 11, 29, 23, tzinfo=timezone.utc)
    assert op.decidi_apertura(op.Richiedente(1, frozenset()), s, domenica).testo("en-US") == "Siamo chiusi"


def test_il_riassunto_delle_opzioni_in_inglese_non_ha_titoli_italiani():
    campi = op.riassunto(op.Opzioni(), "en-US")
    nomi = [n for n, _ in campi]
    assert nomi == [t(f"ticket_opz_campo_{k}", "en-US") for k in ("limiti", "orari", "canale", "avvisi", "messaggi", "permessi", "presa", "chiusura")]
    assert all("Aperti nel pannello" not in v for _, v in campi)


def test_transcript_e_righe_si_scrivono_in_inglese():
    assert tl.format_transcript_line("12:00", "A", "", None, "en-US").endswith(t("ticket_tr_nessun_testo_riga", "en-US"))
    assert t("ticket_tr_nessun_messaggio", "en-US") in tl.build_transcript_text(["x"], [], "en-US")
    assert "Message Content" in tl.avviso_message_content("en-US")


def test_ogni_interruttore_dei_log_ha_un_nome_in_ogni_lingua():
    for chiave in eventi.INTERRUTTORI:
        for lingua in ("it", "en-US", "ja"):
            nome = eventi.etichetta_interruttore(chiave, lingua)
            assert nome and not nome.startswith("log_int_"), (chiave, lingua)
            assert len(nome) <= 100


def test_il_log_dei_messaggi_in_blocco_parla_la_lingua_del_server():
    assert ml.riepilogo_blocco(5, 5, 9, "en-US") == "**5** messages deleted in <#9>."
    assert ml.riepilogo_blocco(5, 5, 9, "it") == "**5** messaggi cancellati in <#9>."
