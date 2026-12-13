"""
tests/test_ac_firma.py
======================
Firma del rapporto di iYokai AC (#179, D164): nonce monouso a tempo, firma ECDSA sul testo grezzo, chiave del PC (fiducia al primo uso).
Un rapporto senza firma valida non entra nel punteggio e lascia il segnale `rapporto_non_firmato` per lo staff.
"""

import json

import pytest

from core import ac_firma_logic as F
from core import iyokai_ac_servizio as S
from core.iyokai_ac_logic import ErroreAC
from tests.support.ac_firma_finta import PC, PcFinto, firmato
from tests.test_ac_rapporto import _abi2
from tests.test_ac_rischio import _in_corso
from tests.test_desktop_api import ME
from tests.test_iyokai_ac import AMB, repo  # noqa: F401
from tests.test_iyokai_ac_api import _consenso, _match_in_corso, _post, ac, mondo  # noqa: F401
from tests.test_iyokai_ac_api import G as G_API


def _risposta(rapporto=None, pc=PC):
    r = rapporto or {**_abi2(), "nonce": "ab" * 32}
    return pc.risposta(r)


# ------------------------------------------------------------------ regole pure
def test_una_risposta_firmata_si_legge():
    ris = F.leggi_risposta(_risposta())
    assert ris.rapporto["nonce"] == "ab" * 32 and ris.chiave == PC.chiave and ris.tpm is True


@pytest.mark.parametrize("guasto,motivo", [
    (lambda t: t.replace("1780000000", "1780000001", 1), "firma"),   # testo cambiato dopo la firma
    (lambda t: t.replace('"nonce":"' + "ab" * 32 + '"', '"nonce": "' + "ab" * 32 + '"'), "firma"),  # anche solo uno spazio: la firma è sul testo grezzo
    (lambda t: t.rstrip("\n"), "formato"),                            # troncata
    (lambda t: t + "x\n", "formato"),                                 # una riga in più
    (lambda t: t.replace("FORNITORE tpm", "FORNITORE altro"), "formato"),
    (lambda t: t.replace("FIRMA ", "FIRMA 00"), "formato"),
    (lambda t: t.replace("è", "è") + "à", "formato"),
])
def test_una_risposta_guasta_si_rifiuta_con_il_motivo(guasto, motivo):
    with pytest.raises(F.ErroreFirma) as e:
        F.leggi_risposta(guasto(_risposta()))
    assert e.value.motivo == motivo


def test_la_chiave_di_un_altro_pc_non_firma_per_questo():
    altro = PcFinto()
    testo = _risposta().replace(f"CHIAVE {PC.chiave}", f"CHIAVE {altro.chiave}")
    with pytest.raises(F.ErroreFirma) as e:
        F.leggi_risposta(testo)
    assert e.value.motivo == "firma"


def test_senza_nonce_valido_si_rifiuta_e_i_tipi_storti_non_passano():
    for r in ({"versione": 1}, {"versione": 1, "nonce": "AB" * 32}, {"versione": 2, "nonce": "ab" * 32}):
        with pytest.raises(F.ErroreFirma) as e:
            F.leggi_risposta(PC.risposta(r))
        assert e.value.motivo == "nonce"
    for storto in (None, 5, b"x", "", "è\n"):
        with pytest.raises(F.ErroreFirma):
            F.leggi_risposta(storto)
    assert len({F.nuovo_nonce() for _ in range(50)}) == 50 and F.nonce_valido(F.nuovo_nonce())


# ------------------------------------------------------------------ nonce
async def test_il_nonce_vale_una_volta_sola_e_solo_per_chi_lo_ha_chiesto(repo):  # noqa: F811
    n = (await S.emetti_nonce(11))["nonce"]
    imp = __import__("hashlib").sha256(n.encode()).hexdigest()
    assert not await repo.consuma_nonce(12, imp)
    assert await repo.consuma_nonce(11, imp)
    assert not await repo.consuma_nonce(11, imp)


async def test_un_nonce_scaduto_non_vale_e_i_nonce_aperti_hanno_un_tetto(repo):  # noqa: F811
    import hashlib

    n = (await S.emetti_nonce(11))["nonce"]
    imp = hashlib.sha256(n.encode()).hexdigest()
    await repo._pool.execute("UPDATE ac_nonce SET scade_il = now() - interval '1 second' WHERE impronta = $1", imp)
    assert not await repo.consuma_nonce(11, imp)
    for _ in range(F.MAX_NONCE_APERTI + 5):
        await S.emetti_nonce(13)
    assert await repo._pool.fetchval("SELECT count(*) FROM ac_nonce WHERE user_id = 13 AND usato_il IS NULL") == F.MAX_NONCE_APERTI


# ------------------------------------------------------------------ rapporto sul server
async def test_un_rapporto_firmato_entra_nel_punteggio(repo):  # noqa: F811
    m = await _in_corso(repo)
    esito = await S.registra_rapporto(11, await firmato(m["id"], _abi2()), AMB)
    assert esito["non_firmato"] is None and esito["rischio"] is not None
    riga = (await repo.verdetti_match(m["id"]))[0]
    assert riga["rischio"] is not None and riga["rapporto"] is not None


async def _non_firmato(repo, m, dati, motivo):  # noqa: F811
    esito = await S.registra_rapporto(11, dati, AMB)
    assert esito["esito"] == "non_firmato" and esito["non_firmato"] == motivo and esito["rischio"] is None
    riga = (await repo.verdetti_match(m["id"]))[0]
    assert riga["rischio"] is None and riga["rapporto"] is None and riga["livello_rischio"] is None  # niente punteggio
    assert json.loads(riga["segnali_rischio"])[0]["nome"] == "rapporto_non_firmato"
    return esito


async def test_senza_firma_il_rapporto_non_conta_e_resta_il_segnale(repo):  # noqa: F811
    m = await _in_corso(repo)
    esito = await _non_firmato(repo, m, {"match": m["id"], "rapporto": _abi2()}, "formato")  # il vecchio invio del JSON già letto
    assert esito["da_avvisare"] is True
    dati = await firmato(m["id"], _abi2())
    dati["risposta"] = dati["risposta"].replace("1780000000", "1780000009", 1)
    esito = await _non_firmato(repo, m, dati, "firma")
    assert esito["da_avvisare"] is False  # lo staff è avvisato solo la prima volta per match


async def test_nonce_riusato_o_inventato_non_conta(repo):  # noqa: F811
    m = await _in_corso(repo)
    dati = await firmato(m["id"], _abi2())
    assert (await S.registra_rapporto(11, dati, AMB))["non_firmato"] is None
    await _non_firmato(repo, m, dati, "nonce")  # la stessa risposta rimandata
    inventato = {"match": m["id"], "risposta": PC.risposta({**_abi2(), "nonce": "cd" * 32})}
    await _non_firmato(repo, m, inventato, "nonce")


async def test_chiave_di_altri_e_troppe_chiavi(repo):  # noqa: F811
    m = await _in_corso(repo)
    assert (await S.registra_rapporto(11, await firmato(m["id"], _abi2()), AMB))["non_firmato"] is None
    assert await repo.registra_chiave_pc(11, PC.chiave, True, F.MAX_CHIAVI_PER_PERSONA) == "ok"  # la stessa, ancora
    assert await repo.registra_chiave_pc(12, PC.chiave, True, F.MAX_CHIAVI_PER_PERSONA) == "di_altri"
    for _ in range(F.MAX_CHIAVI_PER_PERSONA - 1):
        assert await repo.registra_chiave_pc(11, PcFinto().chiave, False, F.MAX_CHIAVI_PER_PERSONA) == "ok"
    sesto = PcFinto()
    await _non_firmato(repo, m, await firmato(m["id"], _abi2(), pc=sesto), "chiave")


async def test_cancellare_i_dati_toglie_chiavi_e_nonce(repo):  # noqa: F811
    await S.emetti_nonce(11)
    await repo.registra_chiave_pc(11, PC.chiave, True, 5)
    await S.cancella_miei_dati(11)
    assert await repo._pool.fetchval("SELECT count(*) FROM ac_nonce WHERE user_id = 11") == 0
    assert await repo._pool.fetchval("SELECT count(*) FROM ac_chiavi_pc WHERE user_id = 11") == 0


# ------------------------------------------------------------------ rotte
async def test_la_rotta_nonce_dà_un_nonce_nuovo_e_vuole_il_token(ac):  # noqa: F811
    assert (await ac.client.get("/api/ac/nonce")).status == 401
    from tests.test_desktop_api import _auth

    r1 = await ac.client.get("/api/ac/nonce", headers=_auth(ac))
    r2 = await ac.client.get("/api/ac/nonce", headers=_auth(ac))
    a, b = await r1.json(), await r2.json()
    assert r1.status == 200 and F.nonce_valido(a["nonce"]) and a["nonce"] != b["nonce"] and a["scade_tra"] == F.NONCE_SCADE_SECONDI


async def test_la_rotta_rapporto_dice_il_motivo_e_lo_staff_riceve_un_solo_avviso(ac, monkeypatch):  # noqa: F811
    from core import avvisi_giocatore

    scritti = []

    async def registra(guild_id, user_id, fonte, dettaglio, *, bot_id, lingua="it"):
        scritti.append(dettaglio)

    monkeypatch.setattr(avvisi_giocatore, "registra", registra)
    await _consenso(ac)
    m = await _match_in_corso(ac)
    await S.inizia_match(m["id"], G_API)
    for _ in range(2):
        r = await _post(ac, "/api/ac/rapporto", {"match": m["id"], "rapporto": _abi2()})
        assert r.status == 200 and await r.json() == {"esito": "non_firmato", "motivo": "formato"}
    assert len(scritti) <= 1  # il bot di prova non ha server: se l'avviso parte, parte una volta sola
