"""
tests/test_ac_ban.py
====================
Prove d'attacco sul ban dell'hardware e sui pezzi di iYokai AC: il giro completo del modder (TPM nuovo, Windows nuovo, seriali
spoofati), l'account nuovo sul PC vecchio, il pezzo dimenticato, il Desktop che salta il controllo. E i casi onesti che non
devono pagare: disco usato, sala LAN, stessa rete di casa, PC nuovo davvero. PostgreSQL vero, rapporti firmati davvero.
Funzioni coperte: SPEC D.19 (#179, D231, D232, D233)
"""

from __future__ import annotations

import hashlib
import json
from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from core import ac_ban, ac_ban_logic, ac_confronti, ac_hwid, ac_tpm_certificati
from core import ac_build_servizio as B
from core import ac_confronti_logic as CL
from core import ac_hwid_logic as L
from core import iyokai_ac_servizio as S
from core import tornei_flusso_servizio as F
from core.ac_rapporto_logic import leggi_rapporto
from core.iyokai_ac_logic import ErroreAC
from core.repositories.ac_ban_repo import AcBanRepository
from core.repositories.ac_hwid_repo import HwidRepository
from tests.support.ac_firma_finta import PC, PREDEFINITA, prepara_sessione
from tests.test_ac_build import _torneo_ac, escluse, segnali  # noqa: F401
from tests.test_ac_rapporto import _abi2
from tests.test_desktop_api import ME, mondo  # noqa: F401
from tests.test_iyokai_ac import repo  # noqa: F401
from tests.test_iyokai_ac_api import _consenso, _post, ac  # noqa: F401
from tests.test_tornei_flusso_consenso import INIZIO, _torneo, flusso  # noqa: F401

BARO, ALTRO, OWNER = 11, 12, 1
CHIAVE = b"c" * 40


def h(testo: str) -> str:
    return hashlib.sha256(testo.encode()).hexdigest()


def pc(seme: str, marca: str = "Asus", ore: int = 5000, **uguali) -> dict:
    """Un PC: i modelli vengono da `marca`, i seriali da `seme`. `uguali`: pezzo -> seme di un altro PC (il pezzo in comune)."""
    s = lambda pezzo: h(f"{pezzo}|{uguali.get(pezzo, seme)}")   # noqa: E731
    return {
        "hwid": {"letto": True, "sistema_seriale": s("scheda"), "scheda_seriale": s("scheda"), "uuid": s("scheda"), "segnaposto": 0, "telaio": 3,
                 "machine_guid": s("windows"), "installazione": s("windows"),
                 "pezzi": {"cpu_coerente": True, "ram": [{"modello": f"{marca} DDR5", "mb": 16384, "seriale_sha256": s("ram")}] * 1,
                           "monitor": [{"modello": "GSM5B7F", "seriale_sha256": s("monitor"), "valido": True, "sostituito": False}]}},
        "tpm": {"presente": True, "ek_pub": s("tpm")},
        "bios_impronta": {"scheda": {"produttore": marca, "prodotto": f"{marca} Z790"}},
        "identita": {"dischi": [{"modello": f"{marca} SSD", "bus": 17, "seriale_sha256": s("disco"), "ore": ore, "cicli": 300, "scritti": 9000 + ore}],
                     "mac": [{"sha256": s("mac"), "ven": 0x8086, "dev": 0x15F3, "locale": False, "usb": False}]},
    }


@pytest.fixture
def db(clean_db, monkeypatch):
    monkeypatch.setenv(ac_confronti.VARIABILE_CHIAVE, "c" * 40)
    monkeypatch.setattr("core.ac_tpm_logic.certificati.archivio_dei_costruttori", ac_tpm_certificati.Archivio)
    return clean_db


async def _gioca(db, utente: int, dati: dict) -> list[str]:
    return await ac_hwid.segnali(dati, utente, db)


# ------------------------------------------------------------------ il ban segue la persona
@pytest.mark.asyncio
async def test_dieci_pc_nuovi_dieci_pc_bannati(db):
    await _gioca(db, BARO, pc("pc0"))
    assert await ac_ban.banna(BARO, "aimbot nel torneo 7", OWNER, pool=db)
    assert not await ac_ban.banna(BARO, "di nuovo", OWNER, pool=db)
    for n in range(1, 11):
        esito = await ac_ban.controlla(BARO, pc(f"pc{n}", marca=f"Marca{n}"), db)
        assert esito.bloccato and esito.avviso == "hardware_nuovo" and "scheda" in esito.pezzi
    assert (await ac_ban.controlla(BARO, pc("pc10", marca="Marca10"), db)).avviso is None      # lo stesso PC: fermato, senza ripetere l'avviso
    # Un amico (o il suo secondo account) si siede su uno qualunque di quei PC.
    for n in (0, 4, 10):
        esito = await ac_ban.controlla(100 + n, pc(f"pc{n}", marca=f"Marca{n}" if n else "Asus"), db)
        assert esito.bloccato and esito.avviso == ac_ban_logic.COLLEGATO and esito.altri == (BARO,)
        assert await ac_ban.e_bannato(100 + n, db)


@pytest.mark.asyncio
async def test_il_ban_resta_dopo_la_cancellazione_dei_dati_e_non_contiene_seriali(db):
    dati = pc("pc0")
    await _gioca(db, BARO, dati)
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    await db.execute("DELETE FROM ac_hwid WHERE user_id = $1", BARO)
    assert (await ac_ban.controlla(ALTRO, dati, db)).bloccato
    righe = " ".join(r["r"] for r in await db.fetch("SELECT p::text AS r FROM ac_ban_pezzi p"))
    for seriale in ("scheda", "disco", "ram", "monitor", "mac", "windows"):
        assert h(f"{seriale}|pc0") not in righe


@pytest.mark.asyncio
async def test_solo_lo_sblocco_libera_la_persona_i_pezzi_e_gli_account_collegati(db):
    await _gioca(db, BARO, pc("pc0"))
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    assert (await ac_ban.controlla(ALTRO, pc("pc0"), db)).avviso == "collegato"
    assert (await ac_ban.controlla(ALTRO, pc("altro"), db)).bloccato                     # il collegato porta con sé il ban sui suoi PC
    assert (await ac_ban.controlla(13, pc("altro"), db)).altri == (ALTRO,)               # e la catena continua
    assert await ac_ban.sblocca(BARO, OWNER, db) == [BARO, ALTRO, 13]
    assert await db.fetchval("SELECT count(*) FROM ac_ban_pezzi") == 0
    for utente, seme in ((BARO, "pc0"), (ALTRO, "altro"), (13, "altro"), (14, "pc0")):
        assert await ac_ban.controlla(utente, pc(seme), db) == ac_ban.Esito()
    assert await ac_ban.sblocca(BARO, OWNER, db) == []
    assert await ac_ban.banna(BARO, "ha rifatto", OWNER, pool=db)                        # si può bannare di nuovo
    assert [e["azione"] for e in await AcBanRepository(lambda: db).eventi(BARO)] == ["ban", "sblocco", "ban"]


# ------------------------------------------------------------------ account nuovo
@pytest.mark.asyncio
@pytest.mark.parametrize(("comuni", "atteso"), [
    ({"scheda": "pc0"}, "blocco"), ({"tpm": "pc0"}, "blocco"),                            # la scheda madre o il TPM bastano
    ({"disco": "pc0", "ram": "pc0"}, "collegato"),                                        # due pezzi dimenticati: è lo stesso PC
    ({"disco": "pc0"}, "sospetto"), ({"ram": "pc0"}, "sospetto"), ({"monitor": "pc0"}, "sospetto"),   # un pezzo usato, da solo
    ({}, None),                                                                          # PC nuovo davvero, persona nuova
])
async def test_account_nuovo_con_pezzi_di_un_bannato(db, comuni, atteso):
    await _gioca(db, BARO, pc("pc0"))
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    esito = await ac_ban.controlla(ALTRO, pc("nuovo", marca="MSI", **comuni), db)
    assert esito.avviso == atteso and esito.bloccato == (atteso in ("blocco", "collegato"))
    assert await ac_ban.e_bannato(ALTRO, db) == (atteso == "collegato")
    assert (await ac_ban.controlla(ALTRO, pc("nuovo", marca="MSI", **comuni), db)).avviso is None      # lo stesso avviso una volta sola


async def _rete(db, *utenti):
    for u in utenti:
        await db.execute("INSERT INTO account_segnali (user_id, tipo, impronta, cifrato, fonte) VALUES ($1, 'ip', $2, 'x', 'desktop') ON CONFLICT DO NOTHING", u, "a" * 64)


@pytest.mark.asyncio
async def test_la_stessa_rete_pesa_ma_da_sola_non_blocca(db):
    await _gioca(db, BARO, pc("pc0"))
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    await _rete(db, BARO, ALTRO, 13)
    solo_rete = await ac_ban.controlla(ALTRO, pc("nuovo", marca="MSI"), db)              # fratello, coinquilino, operatore mobile
    assert solo_rete.avviso == "sospetto" and solo_rete.rete and not solo_rete.bloccato
    con_monitor = await ac_ban.controlla(13, pc("altro", marca="MSI", monitor="pc0"), db)  # account e PC nuovi, stesso monitor, stessa casa
    assert con_monitor.avviso == "blocco" and con_monitor.bloccato
    eventi = json.dumps([dict(r) for r in await db.fetch("SELECT azione, dettaglio::text FROM ac_ban_eventi")])
    assert "a" * 64 not in eventi                                                        # l'impronta della rete non esce


@pytest.mark.asyncio
async def test_sala_lan_il_pc_si_ferma_ma_il_ban_non_passa_ai_clienti(db):
    for cliente in (21, 22, 23):
        await _gioca(db, cliente, pc("sala"))
    await _gioca(db, BARO, pc("sala"))
    await ac_ban.banna(BARO, "cheat in sala", OWNER, pool=db)
    esito = await ac_ban.controlla(24, pc("sala"), db)
    assert esito.bloccato and esito.avviso == "blocco" and not await ac_ban.e_bannato(24, db)
    assert await ac_ban.controlla(24, pc("casa di 24"), db) == ac_ban.Esito()


@pytest.mark.asyncio
async def test_seriali_uguali_per_tutti_non_bannano_un_innocente(db):
    for n in range(5):                                                                   # RAM e monitor economici: lo stesso seriale ovunque
        await _gioca(db, 30 + n, pc(f"persona{n}", ram="fabbrica", monitor="fabbrica"))
    await _gioca(db, BARO, pc("pc0", ram="fabbrica", monitor="fabbrica"))
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    assert await ac_ban.controlla(ALTRO, pc("onesto", ram="fabbrica", monitor="fabbrica"), db) == ac_ban.Esito()
    assert (await ac_ban.controlla(13, pc("altro", scheda="pc0", disco="pc0", ram="fabbrica"), db)).avviso == "collegato"


def test_windows_clonato_in_sala_non_ferma_tutta_la_sala():
    assert ac_ban_logic.decidi({"windows"}, True, 0) == ac_ban_logic.SOSPETTO
    assert ac_ban_logic.decidi({"windows", "dischi"}, False, 0) == ac_ban_logic.COLLEGATO


# ------------------------------------------------------------------ D231: il giro completo del modder, senza ban
@pytest.mark.asyncio
async def test_il_modder_cambia_tpm_formatta_e_spoofa_tutto(db):
    assert not {s for s in await _gioca(db, BARO, pc("vero")) if s.startswith("hwid_")}
    segnali_nuovi = await _gioca(db, BARO, pc("spoof1", ore=5001))                        # tutti i seriali nuovi, il contaore va avanti
    assert {"hwid_stessi_modelli_seriali_nuovi", "hwid_disco_stesso_contaore"} <= set(segnali_nuovi)
    assert "tpm_cambiato_piu_volte" not in segnali_nuovi
    assert "tpm_cambiato_piu_volte" in await _gioca(db, BARO, pc("spoof2", ore=5002))     # il terzo TPM della scatola


@pytest.mark.asyncio
async def test_un_pc_nuovo_davvero_una_ram_nuova_e_due_pc_non_sono_il_modder(db):
    sospetti = {"hwid_stessi_modelli_seriali_nuovi", "hwid_disco_stesso_contaore", "tpm_cambiato_piu_volte", "hwid_pezzi_di_un_escluso"}
    await _gioca(db, BARO, pc("casa"))
    assert not sospetti & set(await _gioca(db, BARO, pc("casa", ram="ram nuova")))
    assert not sospetti & set(await _gioca(db, BARO, pc("portatile", marca="Lenovo", ore=200)))
    for _ in range(2):                                                                   # avanti e indietro tra i due PC
        assert not sospetti & set(await _gioca(db, BARO, pc("casa", ram="ram nuova")))
        assert not sospetti & set(await _gioca(db, BARO, pc("portatile", marca="Lenovo", ore=201)))


@pytest.mark.asyncio
async def test_i_pezzi_di_un_escluso_si_vedono_anche_dal_solo_contaore(db):
    await _gioca(db, BARO, pc("pc0"))
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    # Account nuovo, seriali tutti spoofati: resta la vita del disco.
    assert "hwid_pezzi_di_un_escluso" in await _gioca(db, ALTRO, pc("spoof", ore=5001))
    assert "hwid_pc_simile_a_un_escluso" in await _gioca(db, 13, pc("stessi modelli", ore=50))
    assert not {"hwid_pezzi_di_un_escluso", "hwid_pc_simile_a_un_escluso"} & set(await _gioca(db, 14, pc("onesto", marca="MSI", ore=5001)))


def test_contaore_solo_se_la_vita_del_disco_torna():
    def disco(seriale, ore, cicli=300, scritti=9000, modello="m"):
        return [{"modello": modello, "seriale": seriale, "ore": ore, "cicli": cicli, "scritti": scritti}]

    prima = disco("a", 5000)
    assert L.stesso_contaore(prima, disco("b", 5010, 301, 9100), 24)
    assert not L.stesso_contaore(prima, disco("a", 5010, 301, 9100), 24)                 # stesso seriale: niente da dire
    assert not L.stesso_contaore(prima, disco("b", 5100, 301, 9100), 24)                 # più ore di quelle passate
    assert not L.stesso_contaore(prima, disco("b", 4999), 24)                            # la vita non torna indietro
    assert not L.stesso_contaore(prima, disco("b", 5010, 301, 8000), 24)
    assert not L.stesso_contaore(prima, disco("b", 5010, 301, 9100, "altro modello"), 24)
    assert not L.stesso_contaore(disco("a", 10), disco("b", 12), 24)                     # due dischi nuovi si somigliano
    falsi = {"identita": {"dischi": [{"modello": "m", "bus": 17, "seriale_sha256": "a" * 64, "ore": v, "cicli": 1, "scritti": 1}
                                     for v in (True, -1.5, "9", None, 2**64)]}}
    assert L.contatori(falsi, CHIAVE) == []


def test_tpm_nuovo_su_pc_usato_conta_solo_con_un_altro_indizio():
    imp = L.impronte(pc("a"), CHIAVE)
    altro = L.impronte(pc("a", tpm="b"), CHIAVE)
    assert "tpm_nuovo_su_pc_usato" not in L.punti(None, imp, None, "firmware_cpu", {}, 1, 9000)      # TPM azzerato dal BIOS: normale
    assert "tpm_nuovo_su_pc_usato" in L.punti(imp, altro, None, "firmware_cpu", {}, 1, 9000)
    assert "tpm_nuovo_su_pc_usato" not in L.punti(imp, altro, None, "firmware_cpu", {}, 500, 9000)
    assert "tpm_nuovo_su_pc_usato" not in L.punti(imp, altro, None, "firmware_cpu", {}, None, None)


def test_processore_e_monitor_falsi():
    falso = pc("a")
    falso["hwid"]["pezzi"]["cpu_coerente"] = False
    falso["hwid"]["pezzi"]["monitor"][0]["valido"] = False
    assert L.pezzi_incoerenti(falso) == ["hwid_cpu_incoerente", "monitor_edid_non_valido"] and L.pezzi_incoerenti(pc("a")) == []
    assert L.pezzi_incoerenti({"hwid": {"pezzi": {"cpu_coerente": None}}}) == []         # non letto non vuol dire falso


def test_scheda_ram_e_monitor_si_confrontano_tra_account_senza_valori_di_fabbrica():
    tipi = {v.tipo for v in CL.voci(pc("a"))}
    assert {"scheda", "uuid", "ram", "monitor"} <= tipi
    fabbrica = pc("a")
    fabbrica["hwid"]["segnaposto"] = L.BIT_SEGNAPOSTO["scheda_seriale"] | L.BIT_SEGNAPOSTO["uuid"]
    assert not {"scheda", "uuid"} & {v.tipo for v in CL.voci(fabbrica)}
    assert not {p for p in ac_ban_logic.pezzi(L.impronte(fabbrica, CHIAVE)) if p[0] == "scheda"}


def test_il_rapporto_accetta_i_pezzi_e_scarta_il_resto():
    letto = leggi_rapporto({**_abi2(), "hwid": pc("a")["hwid"] | {"seriale_in_chiaro": "SN123"}}).dati["hwid"]
    assert letto["pezzi"]["ram"][0]["mb"] == 16384 and "seriale_in_chiaro" not in letto
    storto = pc("a")["hwid"]
    storto["pezzi"]["ram"] *= 17                                                         # oltre il tetto
    with pytest.raises(ErroreAC):
        leggi_rapporto({**_abi2(), "hwid": storto})


# ------------------------------------------------------------------ dal rapporto firmato all'uscita dal torneo
def _corpo(torneo_id: int, dati: dict, nonce: str, firma=PC) -> dict:
    rapporto = {**_abi2(), **{k: dati[k] for k in ("hwid",)}, "nonce": nonce}
    rapporto["driver"] = {**rapporto.get("driver", {}), "variante": PREDEFINITA}
    return {"torneo": torneo_id, "risposta": firma.risposta(rapporto)}


@pytest.fixture
def ganci(monkeypatch):
    chiamate = []

    async def gancio(torneo_id, user_id, esito):
        chiamate.append((torneo_id, user_id, esito.avviso))

    monkeypatch.setenv(ac_confronti.VARIABILE_CHIAVE, "c" * 40)
    monkeypatch.setattr(ac_ban, "_ganci", [gancio])
    return chiamate


@pytest.mark.asyncio
async def test_il_pc_si_controlla_prima_dei_match_con_un_rapporto_firmato(repo, ganci, escluse):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], BARO)
    corpo = _corpo(t["id"], pc("pc0"), (await S.emetti_nonce(BARO))["nonce"])
    assert await S.controlla_pc(BARO, corpo) == {"pc": "ammesso"} and ganci == []
    assert (await repo.sessione_ac(t["id"], BARO))["pc_controllato_il"] is not None
    with pytest.raises(ErroreAC) as e:                                                   # rapporto ripetuto: il nonce è bruciato
        await S.controlla_pc(BARO, corpo)
    assert e.value.chiave == "ac_rapporto_non_valido"
    await ac_ban.banna(BARO, "cheat", OWNER, pool=repo._pool)
    with pytest.raises(ErroreAC) as e:
        await S.controlla_pc(BARO, _corpo(t["id"], pc("pc nuovo"), (await S.emetti_nonce(BARO))["nonce"]))
    assert e.value.chiave == "ac_hardware_bannato" and ganci == [(t["id"], BARO, "hardware_nuovo")]
    # Seriali cambiati nel rapporto dopo la firma: manomissione, non un PC pulito.
    alterato = _corpo(t["id"], pc("pc nuovo"), (await S.emetti_nonce(BARO))["nonce"])
    alterato["risposta"] = alterato["risposta"].replace(h("scheda|pc nuovo"), h("pulito"))
    with pytest.raises(ErroreAC):
        await S.controlla_pc(BARO, alterato)
    assert [m.causa for m in escluse] == ["firma_non_valida"]
    for storto in (None, [], {}, {"torneo": True}, {"torneo": t["id"]}, {"torneo": t["id"], "risposta": 5}):
        with pytest.raises(ErroreAC):
            await S.controlla_pc(BARO, storto)


@pytest.mark.asyncio
async def test_chi_salta_il_controllo_del_pc_non_passa_inosservato(repo, segnali, monkeypatch):  # noqa: F811
    monkeypatch.setattr("core.ac_controllo._ricordati", {})
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], BARO)
    await B.domanda(BARO, t["id"])
    assert segnali == []                                                                 # sessione appena nata: c'è tempo
    await repo._pool.execute("UPDATE ac_sessioni SET created_at = now() - interval '11 minutes'")
    await B.domanda(BARO, t["id"])
    assert [tipo for tipo, _ in segnali] == ["pc_non_controllato"]


@pytest.mark.asyncio
async def test_il_giro_toglie_il_bannato_anche_da_console_o_ammesso_a_mano(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=(21, 22))
    await flusso._pool.execute("UPDATE tornei_iscritti SET piattaforma = 'xbox' WHERE user_id = 21")
    await flusso._pool.execute("INSERT INTO tornei_ammissioni (torneo_id, user_id, staff_id) VALUES ($1, 21, 5)", t["id"])
    await ac_ban.banna(21, "cheat", OWNER, pool=flusso._pool)
    esiti = await F.giro_consenso(INIZIO - timedelta(minutes=10))
    assert [(e["motivo"], [x["user_id"] for x in e["esclusi"]]) for e in esiti][0] == ("ban_ac", [21])
    assert 21 not in await flusso.iscritti(t["id"])
    bot = MagicMock()
    bot.fetch_user.return_value = utente = AsyncMock()
    bot.fetch_user = AsyncMock(return_value=utente)
    await F.notifica_esclusioni(bot, esiti[:1])
    testo = utente.send.await_args.args[0]
    assert "bannato" in testo and "account" not in testo.lower()                         # non si dice come lo si riconosce
    await ac_ban.sblocca(21, OWNER, flusso._pool)
    assert not await flusso.e_escluso(t["id"], 21)                                       # sbloccato: può rientrare


@pytest.mark.asyncio
async def test_da_console_un_bannato_non_si_iscrive(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=())
    await S.imposta_piattaforme(t["id"], t["guild_id"], ["pc", "xbox"])
    await ac_ban.banna(21, "cheat", OWNER, pool=flusso._pool)
    with pytest.raises(ErroreAC) as e:
        await S.iscrivi(t["id"], t["guild_id"], 21, piattaforma="xbox", ora=INIZIO - timedelta(hours=5))
    assert e.value.chiave == "ac_hardware_bannato"
    assert await S.iscrivi(t["id"], t["guild_id"], 21, piattaforma="pc", ora=INIZIO - timedelta(hours=5))   # lo ferma il controllo del PC


# ------------------------------------------------------------------ avvisi e comando
@pytest.mark.asyncio
async def test_l_avviso_al_proprietario_e_l_uscita_dal_torneo(repo, monkeypatch):  # noqa: F811
    from core import iyokai_ac_api as API

    monkeypatch.setattr(F, "repo", repo)
    t, _ = await _torneo_ac(repo)
    avvisi = AsyncMock()
    notifica = AsyncMock()
    monkeypatch.setattr(API, "_bot_tornei", MagicMock())
    monkeypatch.setattr(API.servizio, "avvisa_sospetto", avvisi)
    monkeypatch.setattr(F, "notifica_esclusioni", notifica)
    await API._al_ban(t["id"], BARO, ac_ban.Esito(True, "collegato", (99,), ("scheda", "ram"), True))
    testo = avvisi.await_args.args[1]
    assert "`99`" in testo and "scheda madre" in testo and "IP" in testo and "ac_ban" not in testo and "{" not in testo
    assert await repo.e_escluso(t["id"], BARO) and notifica.await_count == 1
    await API._al_ban(t["id"], ALTRO, ac_ban.Esito(False, "sospetto", (99,), (), True))
    assert not await repo.e_escluso(t["id"], ALTRO)


@pytest.mark.asyncio
async def test_il_comando_e_solo_del_proprietario(db, monkeypatch):
    from cogs.security import global_ban as G

    import core.database as database_module

    monkeypatch.setattr(database_module.db, "_pool", db)
    monkeypatch.setattr(G, "config_bot", MagicMock(OWNER_ID=OWNER))
    monkeypatch.setattr(G.owner_totp, "richiedi", AsyncMock(return_value=True))
    monkeypatch.setattr(G, "testo_per", AsyncMock(side_effect=lambda inter, chiave, **v: f"{chiave} {v}"))
    cog = G.GlobalBanCog(MagicMock())

    async def lancia(chi, **kw):
        inter = MagicMock()
        inter.user.id = chi
        inter.response.send_message = AsyncMock()
        await cog.ban_ac_cmd.callback(cog, inter, MagicMock(id=BARO, bot=False), **kw)
        assert inter.response.send_message.await_args.kwargs["ephemeral"]
        return inter.response.send_message.await_args.args[0]

    assert "owner_solo_proprietario" in await lancia(999, motivo="cheat vero")
    assert not await ac_ban.e_bannato(BARO, db)
    await _gioca(db, BARO, pc("pc0"))
    assert "acban_non_bannato" in await lancia(OWNER)
    assert "ac_ban_pezzo_scheda" in await lancia(OWNER, motivo="cheat vero") and await ac_ban.e_bannato(BARO, db)
    assert "cheat vero" in (stato := await lancia(OWNER)) and "acban_evento_ban" in stato
    assert "acban_fidati" in await lancia(OWNER, fiducia=True) and await db.fetchval("SELECT count(*) FROM ac_ban_fidati") == 1
    assert "acban_fidati" in await lancia(OWNER, fiducia=False) and await db.fetchval("SELECT count(*) FROM ac_ban_fidati") == 0
    assert "acban_tolto" in await lancia(OWNER, togli=True) and not await ac_ban.e_bannato(BARO, db)


@pytest.mark.asyncio
async def test_senza_chiave_il_ban_della_persona_vale_lo_stesso(db, monkeypatch):
    monkeypatch.delenv(ac_confronti.VARIABILE_CHIAVE)
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    assert (await ac_ban.controlla(BARO, pc("nuovo"), db)).bloccato
    assert await ac_ban.controlla(ALTRO, pc("nuovo"), db) == ac_ban.Esito()


@pytest.mark.asyncio
async def test_le_impronte_si_salvano_con_i_contaore(db):
    await _gioca(db, BARO, pc("pc0", ore=5000))
    await _gioca(db, BARO, pc("pc0", ore=5004))
    storico = await HwidRepository(lambda: db).storico(BARO)
    assert len(storico) == 1 and storico[0]["contatori"][0]["ore"] == 5004               # stessa riga, contaore aggiornato


@pytest.mark.asyncio
async def test_la_rotta_salva_l_ip_cifrato_e_avvisa_senza_mostrarlo(ac, ganci, monkeypatch):  # noqa: F811
    from core import account_segnali, tornei_flusso_servizio

    pool = ac.ac_repo._pool
    monkeypatch.setenv("VERIFY_IP_ENCRYPTION_KEY", "k" * 40)
    monkeypatch.setattr(tornei_flusso_servizio, "repo", ac.ac_repo)
    visti = []

    async def registra(utente, ip, dispositivo, fonte, chiave):
        visti.append((utente, ip, dispositivo, bool(chiave)))
        await _rete(pool, utente)

    monkeypatch.setattr(account_segnali, "registra", registra)
    t = ac.t
    await pool.execute("UPDATE tornei SET ac_richiesto = TRUE WHERE id = $1", t["id"])
    await _consenso(ac)
    await prepara_sessione(t["id"], ME)
    await _rete(pool, 999)
    await ac_ban.banna(999, "cheat", OWNER, pool=pool)
    assert (await ac.client.post("/api/ac/pc", json={})).status == 401
    r = await _post(ac, "/api/ac/pc", _corpo(t["id"], pc("pc0"), (await S.emetti_nonce(ME))["nonce"]))
    assert r.status == 200 and await r.json() == {"pc": "ammesso"}                        # solo la rete in comune: gioca, il proprietario lo sa
    assert visti and visti[0][0] == ME and visti[0][1] and visti[0][3]
    assert ganci == [(t["id"], ME, "sospetto")]
    await ac_ban.banna(ME, "cheat", OWNER, pool=pool)
    r = await _post(ac, "/api/ac/pc", _corpo(t["id"], pc("pc1"), (await S.emetti_nonce(ME))["nonce"]))
    assert r.status == 409 and await r.json() == {"errore": "ac_hardware_bannato"}        # nessun dettaglio in più a chi è bannato


# ------------------------------------------------------------------ D233: chi può togliere il ban, e dove
SERVER_A, SERVER_B = 700, 701


@pytest.mark.asyncio
async def test_in_whitelist_in_un_server_resta_bannato_in_tutti_gli_altri(db):
    await _gioca(db, BARO, pc("pc0"))
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    assert await ac_ban.aggiungi_whitelist(SERVER_A, BARO, 50, db)
    qui = await ac_ban.controlla(BARO, pc("pc1"), db, SERVER_A)
    assert not qui.bloccato and qui.riammesso and qui.avviso == "hardware_nuovo"          # gioca, ma il PC nuovo è bannato e registrato
    assert (await ac_ban.controlla(BARO, pc("pc1"), db, SERVER_B)).bloccato
    assert (await ac_ban.controlla(ALTRO, pc("pc1"), db, SERVER_B)).avviso == "collegato"
    assert not await ac_ban.e_bannato(BARO, db, SERVER_A) and await ac_ban.e_bannato(BARO, db, SERVER_B) and await ac_ban.e_bannato(BARO, db)
    r = AcBanRepository(lambda: db)
    assert await r.bannati_tra([BARO], SERVER_A) == set() and await r.bannati_tra([BARO], SERVER_B) == {BARO}
    assert await ac_ban.togli_whitelist(SERVER_A, BARO, 50, db) and not await ac_ban.togli_whitelist(SERVER_A, BARO, 50, db)
    assert (await ac_ban.controlla(BARO, pc("pc1"), db, SERVER_A)).bloccato
    assert await ac_ban.aggiungi_whitelist(SERVER_A, BARO, 50, db) and not await ac_ban.aggiungi_whitelist(SERVER_A, BARO, 50, db)


@pytest.mark.asyncio
async def test_un_ban_nuovo_azzera_la_whitelist(db):
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    await ac_ban.aggiungi_whitelist(SERVER_A, BARO, 50, db)
    await ac_ban.sblocca(BARO, OWNER, db)
    await ac_ban.banna(BARO, "ha rifatto", OWNER, pool=db)
    assert (await ac_ban.controlla(BARO, pc("pc0"), db, SERVER_A)).bloccato


@pytest.mark.asyncio
async def test_il_fratello_sbloccato_non_si_ribanna_da_solo(db):
    await _gioca(db, BARO, pc("casa"))
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    assert (await ac_ban.controlla(ALTRO, pc("casa"), db)).avviso == "collegato"
    assert await ac_ban.sblocca(ALTRO, OWNER, db) == [ALTRO]
    dopo = await ac_ban.controlla(ALTRO, pc("casa"), db)                                  # lo stesso PC del bannato, di nuovo
    assert not dopo.bloccato and dopo.avviso == "sospetto" and not await ac_ban.e_bannato(ALTRO, db)
    assert (await ac_ban.controlla(BARO, pc("casa"), db)).bloccato                        # il bannato resta bannato


@pytest.mark.asyncio
async def test_chi_e_fermato_per_un_pezzo_usato_entra_in_whitelist(db):
    await _gioca(db, BARO, pc("pc0"))
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    usata = pc("nuovo", marca="MSI", scheda="pc0")
    assert (await ac_ban.controlla(ALTRO, usata, db, SERVER_A)).avviso == "blocco"
    assert await ac_ban.aggiungi_whitelist(SERVER_A, ALTRO, 50, db)
    assert not (await ac_ban.controlla(ALTRO, usata, db, SERVER_A)).bloccato and (await ac_ban.controlla(ALTRO, usata, db, SERVER_B)).bloccato
    assert await ac_ban.aggiungi_whitelist(ac_ban.OVUNQUE, ALTRO, OWNER, db)
    assert not (await ac_ban.controlla(ALTRO, usata, db, SERVER_B)).bloccato


@pytest.mark.asyncio
async def test_in_whitelist_passa_il_controllo_del_pc_e_puo_rientrare(repo, ganci, escluse):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], BARO)
    await ac_ban.banna(BARO, "cheat", OWNER, pool=repo._pool)
    await repo.escludi(t["id"], BARO, "ban_ac", None)
    await ac_ban.aggiungi_whitelist(t["guild_id"] + 1, BARO, 50, repo._pool)
    assert await repo.e_escluso(t["id"], BARO)                                           # l'admin di un altro server non conta qui
    await ac_ban.aggiungi_whitelist(t["guild_id"], BARO, 50, repo._pool)
    assert not await repo.e_escluso(t["id"], BARO)
    await ac_ban.ferma_se_bannato(t["id"], BARO, pc("pc0"), repo._pool)
    assert ganci == [(t["id"], BARO, "hardware_nuovo")]


@pytest.mark.asyncio
async def test_la_whitelist_vale_anche_prima_di_essere_fermati(db):
    await _gioca(db, BARO, pc("sala"))
    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    await ac_ban.aggiungi_whitelist(ac_ban.OVUNQUE, ALTRO, OWNER, db)                     # mai visto prima
    esito = await ac_ban.controlla(ALTRO, pc("sala"), db)
    assert not esito.bloccato and esito.avviso == "sospetto" and not await ac_ban.e_bannato(ALTRO, db)
    assert await ac_ban.togli_whitelist(ac_ban.OVUNQUE, ALTRO, OWNER, db)
    assert (await ac_ban.controlla(ALTRO, pc("sala"), db)).avviso == "collegato"          # fuori dalla whitelist i controlli tornano
    await ac_ban.aggiungi_whitelist(ac_ban.OVUNQUE, ALTRO, OWNER, db)
    assert not await ac_ban.e_bannato(ALTRO, db)                                          # e da bannato, entrarci ovunque toglie il ban


@pytest.mark.asyncio
async def test_solo_l_owner_e_i_fidati_sbloccano_ovunque(db, monkeypatch):
    monkeypatch.setattr(ac_ban, "config", MagicMock(OWNER_ID=OWNER))
    r = AcBanRepository(lambda: db)
    assert await ac_ban.puo_decidere_ovunque(OWNER, db) and not await ac_ban.puo_decidere_ovunque(50, db)
    await r.aggiungi_fidato(50, OWNER)
    await r.aggiungi_fidato(50, OWNER)
    assert await r.fidati() == [50] and await ac_ban.puo_decidere_ovunque(50, db)
    await ac_ban.banna(50, "cheat", OWNER, pool=db)                                      # un fidato bannato perde il potere
    assert not await ac_ban.puo_decidere_ovunque(50, db)
    await ac_ban.sblocca(50, OWNER, db)
    await r.togli_fidato(50)
    assert not await ac_ban.puo_decidere_ovunque(50, db)


@pytest.mark.asyncio
async def test_il_comando_degli_admin(db, monkeypatch):
    import discord

    import core.database as database_module
    from cogs.tornei import tornei as T

    monkeypatch.setattr(database_module.db, "_pool", db)
    monkeypatch.setattr(T, "t", lambda chiave, lingua, **v: chiave)
    monkeypatch.setattr(T, "lingua_interazione", AsyncMock(return_value="it"))
    monkeypatch.setattr(T, "lingua_risposta", AsyncMock(return_value="it"))
    monkeypatch.setattr(T.servizio, "avvisa_sospetto", avviso := AsyncMock())
    comando = T.TorneiCog.whitelist_ac

    async def lancia(chi, azione, di_chi=BARO, **kw):
        inter = MagicMock()
        inter.user.id, inter.guild.id, inter.guild.name = chi, SERVER_A, "Server"
        inter.response.defer, inter.followup.send = AsyncMock(), AsyncMock()
        utente = MagicMock(spec=discord.User, bot=False) if di_chi else None
        if utente:
            utente.id = di_chi
        await comando.callback(MagicMock(), inter, azione, utente, **kw)
        assert inter.followup.send.await_args.kwargs["ephemeral"]
        return inter.followup.send.await_args.args[0]

    await ac_ban.banna(BARO, "cheat", OWNER, pool=db)
    assert await lancia(BARO, "aggiungi") == "acwl_non_te" and await lancia(50, "aggiungi", None) == "acwl_manca_utente"
    for azione in ("elenco", "aggiungi", "togli"):
        assert await lancia(50, azione, ovunque=True) == "acwl_solo_fidati"
    assert await ac_ban.e_bannato(BARO, db, SERVER_A) and avviso.await_count == 0
    assert await lancia(50, "aggiungi") == "acwl_aggiungi_server" and avviso.await_args.args[1] == "acwl_avviso_server"
    assert not await ac_ban.e_bannato(BARO, db, SERVER_A) and await ac_ban.e_bannato(BARO, db, SERVER_B)
    assert await lancia(50, "aggiungi") == "acwl_aggiungi_niente" and f"`{BARO}`" in await lancia(50, "elenco", None)
    assert await lancia(50, "togli") == "acwl_togli_server" and await ac_ban.e_bannato(BARO, db, SERVER_A)
    assert await lancia(50, "togli") == "acwl_togli_niente" and (await lancia(50, "elenco", None)).endswith("\n-")
    assert await lancia(50, "aggiungi", 77) == "acwl_aggiungi_server" and avviso.await_count == 1      # non bannato: al proprietario non interessa
    await AcBanRepository(lambda: db).aggiungi_fidato(50, OWNER)
    assert await lancia(50, "aggiungi", ovunque=True) == "acwl_aggiungi_ovunque" and avviso.await_args.args[1] == "acwl_avviso_ovunque"
    assert not await ac_ban.e_bannato(BARO, db) and f"`{BARO}`" in await lancia(50, "elenco", None, ovunque=True)
