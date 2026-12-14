"""
tests/test_ac_confronti.py
==========================
Confronti tra PC di iYokai AC (AC6): cloni 1 a 1, forme diverse dalla maggioranza, OUI insolito, firmware diverso per la
stessa versione del BIOS, mouse PS/2 insolito. Regole pure e lettura/scrittura su PostgreSQL vero (migrazione 1080).
Funzioni coperte: SPEC D.19 (#179, D187 §7.1, D190 §7.5, AC6)
"""

from __future__ import annotations

import pytest

from core import ac_confronti as confronti
from core import ac_confronti_logic as L
from core.repositories.ac_confronti_repo import ConfrontiRepository

SHA = "ab" * 32


def _dati(**extra) -> dict:
    dati = {
        "identita": {
            "dsn": [{"ven": 0x8086, "dev": 0x15B8, "classe": 0x020000, "sha256": SHA, "oui": 0x001B21, "da_mac": False}],
            "mac": [{"ven": 0x8086, "dev": 0x15B8, "sha256": "cd" * 32, "oui": 0x001B21, "locale": False},
                    {"ven": 0x8086, "dev": 0x15B8, "sha256": "ef" * 32, "oui": 0x020000, "locale": True}],
            "dischi": [{"modello": "Disco Prova 1TB", "seriale_sha256": "12" * 32}],
        },
        "input": {"dispositivi": [{"vid": 0x046D, "pid": 0xC08B, "descrittore_letto": True, "impronta": 7,
                                   "impronta_stringhe": 8, "seriale_sha256": "34" * 32}]},
    }
    dati.update(extra)
    return dati


# ------------------------------------------------------------------ regole pure
def test_le_voci_del_rapporto():
    tipi = {(v.tipo, v.valore) for v in L.voci(_dati())}
    assert ("dsn", SHA) in tipi and ("dsn_oui", "001b21") in tipi and ("dsn_mac", "0") in tipi
    assert ("mac", "cd" * 32) in tipi and ("mac", "ef" * 32) not in tipi      # MAC locale: non è del pezzo
    assert ("disco", "12" * 32) in tipi and ("input_seriale", "34" * 32) in tipi
    assert ("input_forma", "7") in tipi and ("input_stringhe", "8") in tipi


def test_bios_e_ps2_servono_scheda_e_versione():
    impronta = {"pcr0_sha256": "56" * 32, "mouse_ps2": True, "scheda": {"produttore": "Prova", "prodotto": "Z1"}}
    senza = L.voci(_dati(bios_impronta=impronta))
    assert not any(v.tipo == "bios" for v in senza) and any(v.tipo == "ps2" for v in senza)
    firmware = {"bios": {"produttore": "Prova", "versione": "1.0", "data": "01/01/2026"}}
    con = L.voci(_dati(bios_impronta=impronta, firmware=firmware))
    bios = [v for v in con if v.tipo == "bios"]
    assert len(bios) == 1 and bios[0].chiave == L.chiave_bios(_dati(bios_impronta=impronta, firmware=firmware))


def test_dati_strani_non_danno_voci():
    dati = {"identita": {"dsn": [{"ven": -1, "dev": 2, "sha256": SHA}], "mac": [{"ven": 1, "dev": 2, "sha256": "x"}]},
            "input": {"dispositivi": [{"vid": 1, "pid": 2, "descrittore_letto": False, "impronta": 3}]}}
    assert L.voci(dati) == []
    assert L.voci({}) == []


def test_clone_solo_se_il_modello_ha_seriali_unici():
    v = [L.Voce("dsn", "8086:15b8", SHA)]
    assert L.segnali(v, {}, {}, {}) == []
    assert L.segnali(v, {("dsn", "8086:15b8", SHA): 1}, {}, {}) == ["identita_dsn_su_altri_pc"]
    tutti_uguali = {("dsn", "8086:15b8"): (40, 3)}
    assert L.segnali(v, {("dsn", "8086:15b8", SHA): 1}, tutti_uguali, {}) == []


def test_maggioranza_forma_e_dsn_da_mac():
    forma = [L.Voce("input_forma", "046d:c08b", "7")]
    assert L.segnali(forma, {}, {}, {("input_forma", "046d:c08b"): {"9": 9}}) == []                 # troppo poche persone
    assert L.segnali(forma, {}, {}, {("input_forma", "046d:c08b"): {"9": 18, "7": 2}}) == ["input_descrittore_diverso_dal_modello"]
    assert L.segnali(forma, {}, {}, {("input_forma", "046d:c08b"): {"9": 12, "7": 8}}) == []       # nessuna maggioranza
    dsn = [L.Voce("dsn_mac", "8086:15b8", "0")]
    assert L.segnali(dsn, {}, {}, {("dsn_mac", "8086:15b8"): {"1": 20}}) == ["identita_dsn_non_da_mac"]
    assert L.segnali([L.Voce("dsn_mac", "8086:15b8", "1")], {}, {}, {("dsn_mac", "8086:15b8"): {"0": 20}}) == []


def test_ps2_conta_solo_se_presente():
    chiave = ("ps2", "k")
    assert L.segnali([L.Voce("ps2", "k", "1")], {}, {}, {chiave: {"0": 20}}) == ["mouse_ps2_insolito_per_la_scheda"]
    assert L.segnali([L.Voce("ps2", "k", "0")], {}, {}, {chiave: {"1": 20}}) == []


def test_oui_insolito():
    v = [L.Voce("mac_oui", "8086:15b8", "aabbcc")]
    assert L.segnali(v, {}, {}, {("mac_oui", "8086:15b8"): {"001b21": 30}}) == ["identita_oui_insolito"]
    assert L.segnali(v, {}, {}, {("mac_oui", "8086:15b8"): {"001b21": 10}}) == []
    assert L.segnali(v, {}, {}, {("mac_oui", "8086:15b8"): {"001b21": 20, "aabbcc": 5}}) == []


def test_da_imparare():
    elenco = [L.Voce("dsn", "a", "b"), L.Voce("input_forma", "a", "b")]
    assert L.da_imparare(elenco, pulito=False) == elenco[:1]
    assert L.da_imparare(elenco, pulito=True) == elenco


def test_ogni_segnale_dei_confronti_pesa():
    from core import ac_rischio_logic as K

    assert sorted(set(L.SEGNALI) - set(K.SEGNALI)) == []
    assert {K.SEGNALI[s][1] for s in L.SEGNALI} == {"confronto"}


# ------------------------------------------------------------------ database vero
@pytest.fixture
def repo(clean_db, monkeypatch):
    r = ConfrontiRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(confronti, "repo", r)
    monkeypatch.setenv(confronti.VARIABILE_CHIAVE, CHIAVE)
    return r


CHIAVE = "chiave-di-prova-dei-confronti-0123456789"
SHA_DEL_PC = {SHA, "cd" * 32, "12" * 32, "34" * 32}


async def test_clone_tra_due_persone(repo):
    assert await confronti.segnali(_dati(), 1) == []
    await confronti.impara(_dati(), 1, pulito=False)
    await confronti.impara(_dati(), 1, pulito=False)                      # due volte: una riga sola
    assert sorted(await confronti.segnali(_dati(), 1)) == []              # con sé stessa non si confronta
    trovati = await confronti.segnali(_dati(), 2)
    assert {"identita_dsn_su_altri_pc", "identita_mac_su_altri_pc", "identita_disco_su_altri_pc",
            "input_seriale_su_altri_pc"} <= set(trovati)
    righe = await repo._pool.fetchval("SELECT count(*) FROM ac_confronti WHERE user_id = 1")
    assert righe == len(L.da_imparare(L.voci(_dati()), pulito=False))
    valori = {r["valore"] for r in await repo._pool.fetch("SELECT valore FROM ac_confronti")}
    assert not valori & SHA_DEL_PC                                        # mai lo SHA-256 mandato dal PC


async def test_senza_chiave_i_cloni_non_si_salvano_ne_confrontano(repo, monkeypatch, caplog):
    monkeypatch.delenv(confronti.VARIABILE_CHIAVE)
    monkeypatch.setattr(confronti, "_avvisato", False)
    await confronti.impara(_dati(), 1, pulito=True)
    await confronti.impara(_dati(), 2, pulito=True)
    tipi = {r["tipo"] for r in await repo._pool.fetch("SELECT tipo FROM ac_confronti")}
    assert tipi and not tipi & set(L.TIPI_UNICI)
    assert not set(await confronti.segnali(_dati(), 3)) & set(L.TIPI_UNICI.values())
    avvisi = [r.getMessage() for r in caplog.records if confronti.VARIABILE_CHIAVE in r.getMessage()]
    assert len(avvisi) == 1 and not any(v in avvisi[0] for v in SHA_DEL_PC)
    monkeypatch.setenv(confronti.VARIABILE_CHIAVE, "corta")                # chiave troppo corta = nessuna chiave
    assert confronti._chiave() is None


def test_proteggi_e_deterministico_e_dipende_dalla_chiave():
    v = [L.Voce("mac", "8086:15b8", "cd" * 32), L.Voce("input_forma", "046d:c08b", "7")]
    a, b = L.proteggi(v, b"k" * 32), L.proteggi(v, b"k" * 32)
    assert a == b and a[0].valore != "cd" * 32 and len(a[0].valore) == 64 and a[1] == v[1]
    assert L.proteggi(v, b"j" * 32)[0].valore != a[0].valore
    assert L.proteggi(v, None) == [v[1]]


async def test_maggioranze_solo_da_rapporti_puliti(repo):
    altra = _dati()
    altra["input"]["dispositivi"][0].update(impronta=9, seriale_sha256=None)
    altra["identita"] = {}
    for persona in range(100, 115):
        await confronti.impara(altra, persona, pulito=True)
    for persona in range(200, 220):
        await confronti.impara({**altra, "input": {"dispositivi": [{**altra["input"]["dispositivi"][0], "impronta": 7}]}},
                               persona, pulito=False)
    trovati = await confronti.segnali(_dati(), 1)
    assert "input_descrittore_diverso_dal_modello" in trovati
    assert "input_stringhe_diverse_dal_modello" not in trovati



def test_emulazione_usb_legacy_per_modello_di_scheda():
    impronta = {"scheda": {"produttore": "Prova", "prodotto": "Z1"}}
    acceso = {"bios_impronta": impronta, "smm": {"registri": {"smi_en": 8, "protezioni": ["smi_usb_legacy"]}}}
    spento = {"bios_impronta": impronta, "smm": {"registri": {"smi_en": 0, "protezioni": []}}}
    ignoto = {"bios_impronta": impronta, "smm": {"registri": {"smi_en": None, "protezioni": []}}}
    chiave = L.chiave_scheda(acceso)
    assert [v for v in L.voci(acceso) if v.tipo == "usb_legacy"] == [L.Voce("usb_legacy", chiave, "1")]
    assert [v.valore for v in L.voci(spento) if v.tipo == "usb_legacy"] == ["0"]
    assert not [v for v in L.voci(ignoto) if v.tipo == "usb_legacy"]
    dist = {("usb_legacy", chiave): {"0": 20}}
    assert L.segnali(L.voci(acceso), {}, {}, dist) == ["emulazione_usb_legacy_insolita_per_la_scheda"]
    assert L.segnali(L.voci(spento), {}, {}, {("usb_legacy", chiave): {"1": 20}}) == []


async def test_la_migrazione_accetta_tutti_i_tipi(repo):
    for persona, tipo in enumerate(sorted(L.TUTTI_I_TIPI)):
        await repo.impara([tipo], ["k"], ["v"], persona)
    assert await repo._pool.fetchval("SELECT count(DISTINCT tipo) FROM ac_confronti") == len(L.TUTTI_I_TIPI)
