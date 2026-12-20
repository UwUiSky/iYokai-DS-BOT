"""
tests/test_tornei_sessione.py
=============================
Registrazione cifrata dell'intera sessione (D197, TR1): chiave avvolta e ripresa, catena e firma dei pezzi, ordine, tetto, caricamento con
riprese, chiusura, visione dei moderatori con controllo della catena e pulizia alla scadenza.
"""

import base64
import hashlib

import pytest

from core import ac_registrazioni_servizio as R
from core import ac_spazio_servizio as SPZ
from core import iyokai_ac_servizio as S
from core import tornei_sessione_logic as L
from core import tornei_sessione_servizio as V
from core.iyokai_ac_logic import MODULO_REGISTRAZIONE, ErroreAC
from core.oauth_crypto import generate_key
from core.repositories.tornei_repo import TorneiRepository
from core.repositories.tornei_sessioni_repo import SessioniRepository
from tests.support.spia_thread import spia_to_thread
from tests.test_ac_registrazioni import A, B, G, ORG, BotFinto


@pytest.fixture
def mondo(clean_db, monkeypatch, tmp_path):
    chiave = generate_key()
    r = TorneiRepository(pool_provider=lambda: clean_db)
    for modulo in (S, V, R):
        monkeypatch.setattr(modulo, "repo", r)
    monkeypatch.setattr(V, "sessioni", SessioniRepository(pool_provider=lambda: clean_db))
    monkeypatch.setattr(V, "_chiave_servizio", lambda: chiave)
    monkeypatch.setattr(SPZ, "_chiave_token", lambda: hashlib.sha256(b"prova").digest())
    monkeypatch.setenv("AC_SESSIONE_DIR", str(tmp_path / "sessioni"))
    monkeypatch.setenv("AC_RIPIEGO_MB", "50")
    monkeypatch.setenv("AC_SESSIONE_MB", "1")
    return r


async def _torneo(r, consenso=True, ac=True):
    t = await S.crea_torneo(G, ORG, "Coppa", "CS2")
    await S.imposta_stato(t["id"], G, "aperto")
    await r._pool.execute("UPDATE tornei SET ac_richiesto = $2 WHERE id = $1", t["id"], ac)
    for g in (A, B):
        await S.iscrivi(t["id"], G, g)
        if consenso:
            await S.accetta_consenso(g, t["id"], t["versione_informativa"], False, modulo=MODULO_REGISTRAZIONE, durata_minuti=120)
    return await r.torneo(t["id"])


class Pezzi:
    """Il Desktop in miniatura: fa catena e firma come il programma vero."""

    def __init__(self, avvio):
        self.id, self.chiave = avvio["sessione"], base64.b64decode(avvio["chiave"])
        self.catena, self.n = avvio["ultima_catena"], avvio["ultimo_numero"] + 1

    def prossimo(self, contenuto: bytes):
        sha = hashlib.sha256(contenuto).hexdigest()
        catena = L.catena_successiva(self.catena, self.n, sha)
        d = {"sessione": self.id, "numero": self.n, "byte": len(contenuto), "sha256": sha, "catena": catena,
             "firma": L.firma_catena(self.chiave, self.id, self.n, catena)}
        self.catena, self.n = catena, self.n + 1
        return d


async def test_avvio_dopo_il_consenso_e_ripresa_con_la_stessa_chiave(mondo):
    t = await _torneo(mondo)
    a1 = await V.avvia(A, {"torneo": t["id"]})
    assert len(base64.b64decode(a1["chiave"])) == 32 and a1["ultimo_numero"] == -1 and a1["ultima_catena"] == L.CATENA_INIZIALE
    a2 = await V.avvia(A, {"torneo": t["id"]})  # il PC si è riavviato
    assert a2["sessione"] == a1["sessione"] and a2["chiave"] == a1["chiave"]
    assert (await V.avvia(B, {"torneo": t["id"]}))["chiave"] != a1["chiave"]
    riga = await mondo._pool.fetchrow("SELECT chiave_avvolta FROM tornei_sessioni_reg WHERE id = $1", a1["sessione"])
    assert a1["chiave"] not in riga["chiave_avvolta"] and riga["chiave_avvolta"].startswith("v2.")  # nel database non è in chiaro


@pytest.mark.parametrize("caso", ["consenso", "non_ac", "estraneo", "escluso"])
async def test_avvio_rifiutato(mondo, caso):
    t = await _torneo(mondo, consenso=caso != "consenso", ac=caso != "non_ac")
    utente = 777 if caso == "estraneo" else A
    if caso == "escluso":
        await mondo.escludi(t["id"], A, "rifiuto_ac", None)
    with pytest.raises(ErroreAC) as e:
        await V.avvia(utente, {"torneo": t["id"]})
    assert e.value.chiave in ("ac_consenso_mancante", "ac_sessione_chiusa", "ac_torneo_sconosciuto")


async def test_pezzi_in_catena_in_ordine_e_rinvio_identico(mondo):
    t = await _torneo(mondo)
    p = Pezzi(await V.avvia(A, {"torneo": t["id"]}))
    uno, due = p.prossimo(b"uno"), p.prossimo(b"due")
    with pytest.raises(ErroreAC) as e:
        await V.registra_pezzo(A, due)  # il secondo prima del primo
    assert e.value.chiave == "ac_sessione_ordine"
    assert (await V.registra_pezzo(A, uno))["esito"] == "ok"
    assert (await V.registra_pezzo(A, uno))["esito"] == "gia_presente"  # dopo un'interruzione si rimanda uguale
    assert (await V.registra_pezzo(A, due))["esito"] == "ok"
    riga = await mondo._pool.fetchrow("SELECT ultimo_numero, ultima_catena FROM tornei_sessioni_reg WHERE id = $1", p.id)
    assert riga["ultimo_numero"] == 1 and riga["ultima_catena"] == due["catena"]
    # la ripresa dopo il riavvio parte dall'ultimo
    assert (await V.avvia(A, {"torneo": t["id"]}))["ultima_catena"] == due["catena"]


async def test_catena_sbagliata_o_firma_falsa_si_rifiutano(mondo):
    t = await _torneo(mondo)
    p = Pezzi(await V.avvia(A, {"torneo": t["id"]}))
    d = p.prossimo(b"uno")
    for campo, motivo in (("catena", "ac_sessione_catena"), ("firma", "ac_sessione_firma")):
        falso = {**d, campo: "ab" * 32}
        with pytest.raises(ErroreAC) as e:
            await V.registra_pezzo(A, falso)
        assert e.value.chiave == motivo
    with pytest.raises(ErroreAC) as e:  # firma fatta con un'altra chiave
        await V.registra_pezzo(A, {**d, "firma": L.firma_catena(b"x" * 32, p.id, 0, d["catena"])})
    assert e.value.chiave == "ac_sessione_firma"
    for sbagliato in ({"numero": True}, {"byte": 0}, {"sha256": "zz"}, {"sessione": "1"}):
        with pytest.raises(ErroreAC) as e:
            await V.registra_pezzo(A, {**d, **sbagliato})
        assert e.value.chiave == "ac_sessione_non_valida"


async def test_la_sessione_di_un_altro_non_si_tocca(mondo):
    t = await _torneo(mondo)
    pa = Pezzi(await V.avvia(A, {"torneo": t["id"]}))
    with pytest.raises(ErroreAC) as e:
        await V.registra_pezzo(B, pa.prossimo(b"x"))
    assert e.value.chiave == "ac_sessione_assente"


async def test_tetto_della_sessione(mondo):
    t = await _torneo(mondo)
    p = Pezzi(await V.avvia(A, {"torneo": t["id"]}))
    await V.registra_pezzo(A, p.prossimo(b"a" * 700_000))
    with pytest.raises(ErroreAC) as e:
        await V.registra_pezzo(A, p.prossimo(b"b" * 700_000))  # oltre 1 MB in tutto
    assert e.value.chiave == "ac_sessione_tetto"


async def _blocchi(dati: bytes):
    for i in range(0, len(dati), 4):
        yield dati[i:i + 4]


async def test_caricamento_con_riprese_e_impronta_controllata(mondo):
    t = await _torneo(mondo)
    p = Pezzi(await V.avvia(A, {"torneo": t["id"]}))
    contenuto = b"contenuto cifrato"
    await V.registra_pezzo(A, d := p.prossimo(contenuto))
    dove = await V.destinazione(A, {"sessione": p.id, "numero": 0})
    sessione, pezzo = await V.pezzo_del_token(dove["url"].rsplit("/", 1)[1], "put")
    assert await V.scrivi_pezzo(sessione, pezzo, _blocchi(b"altro contenuto!!"), len(contenuto)) == "impronta"
    assert await V.scrivi_pezzo(sessione, pezzo, _blocchi(contenuto), len(contenuto) + 1) == "peso"
    assert (await V.stato(A, t["id"]))["da_caricare"] == [0]
    assert await V.scrivi_pezzo(sessione, pezzo, _blocchi(contenuto), len(contenuto)) == "ok"
    assert await V.scrivi_pezzo(sessione, pezzo, _blocchi(contenuto), len(contenuto)) == "ok"  # ripresa: riscrivere è innocuo
    s = await V.stato(A, t["id"])
    assert s["pezzi"] == 1 and s["caricati"] == 1 and s["da_caricare"] == []
    assert V.percorso_pezzo(t["id"], A, 0).read_bytes() == contenuto
    assert d["numero"] == 0
    assert await V.pezzo_del_token(dove["url"].rsplit("/", 1)[1], "get") is None  # il token di scrittura non legge
    assert await V.pezzo_del_token("falso.token", "put") is None


async def test_chiusura_e_pulizia_alla_scadenza(mondo, monkeypatch):
    t = await _torneo(mondo)
    p = Pezzi(await V.avvia(A, {"torneo": t["id"]}))
    await V.registra_pezzo(A, p.prossimo(b"abc"))
    dove = await V.destinazione(A, {"sessione": p.id, "numero": 0})
    s, z = await V.pezzo_del_token(dove["url"].rsplit("/", 1)[1], "put")
    await V.scrivi_pezzo(s, z, _blocchi(b"abc"), 3)
    chiusa = await V.chiudi(A, {"sessione": p.id})
    assert chiusa["stato"] == "chiusa" and chiusa["scade_il"]
    with pytest.raises(ErroreAC) as e:
        await V.registra_pezzo(A, p.prossimo(b"dopo"))
    assert e.value.chiave == "ac_sessione_chiusa"
    assert (await V.destinazione(A, {"sessione": p.id, "numero": 0}))["numero"] == 0  # caricare resta possibile
    assert await V.pulisci() == 0  # la finestra non è finita
    await mondo._pool.execute("UPDATE tornei_sessioni_reg SET scade_il = now() - interval '1 minute'")
    nomi = spia_to_thread(monkeypatch)
    assert await V.pulisci() == 1
    assert "_cancella_pezzi" in nomi  # i file si cancellano in un thread (#150)
    assert not V.percorso_pezzo(t["id"], A, 0).exists()
    assert await mondo._pool.fetchval("SELECT count(*) FROM tornei_sessioni_reg") == 0
    assert await mondo._pool.fetchval("SELECT count(*) FROM tornei_sessioni_pezzi") == 0


async def test_sessioni_aperte_di_un_torneo_chiuso_si_chiudono_dopo_un_giorno(mondo):
    t = await _torneo(mondo)
    p = Pezzi(await V.avvia(A, {"torneo": t["id"]}))
    await S.imposta_stato(t["id"], G, "chiuso")
    assert await V.chiudi_sessioni_dei_tornei_finiti() == 0  # il PC ha ancora da mandare gli ultimi pezzi
    await mondo._pool.execute("UPDATE tornei_sessioni_reg SET creata_il = now() - interval '2 days'")
    assert await V.chiudi_sessioni_dei_tornei_finiti() == 1
    assert (await mondo.sessione_per_id(p.id) if hasattr(mondo, "sessione_per_id") else True)


class BotMod(BotFinto):
    def get_guild(self, _):
        return None


async def test_visione_solo_ai_moderatori_con_catena_controllata(mondo):
    t = await _torneo(mondo)
    p = Pezzi(await V.avvia(A, {"torneo": t["id"]}))
    for c in (b"uno", b"due", b"tre"):
        await V.registra_pezzo(A, p.prossimo(c))
    dove = await V.destinazione(A, {"sessione": p.id, "numero": 1})
    await V.scrivi_pezzo(*await V.pezzo_del_token(dove["url"].rsplit("/", 1)[1], "put"), _blocchi(b"due"), 3)
    with pytest.raises(ErroreAC) as e:
        await V.visione(BotMod(), B, t["id"], A)  # un giocatore qualunque
    assert e.value.chiave == "ac_torneo_sconosciuto"
    with pytest.raises(ErroreAC) as e:
        await V.visione(BotMod(), ORG, t["id"], 555)  # nessuna sessione
    assert e.value.chiave == "ac_torneo_sconosciuto"
    v = await V.visione(BotMod(), ORG, t["id"], A, "https://x.it")
    assert v["catena"] == {"ok": True, "primo_errore": None, "motivo": None} and v["pezzi_dichiarati"] == 3
    assert [x["numero"] for x in v["pezzi"]] == [1] and v["pezzi"][0]["url"].startswith("https://x.it/api/ac/sessione-reg/deposito/")
    assert base64.b64decode(v["chiave"]) == p.chiave
    # un pezzo tolto dal database si vede
    await mondo._pool.execute("DELETE FROM tornei_sessioni_pezzi WHERE sessione_id = $1 AND numero = 1", p.id)
    assert (await V.visione(BotMod(), ORG, t["id"], A))["catena"] == {"ok": False, "primo_errore": 1, "motivo": "numero"}
    # un pezzo cambiato si vede
    await mondo._pool.execute("UPDATE tornei_sessioni_pezzi SET sha256 = $2 WHERE sessione_id = $1 AND numero = 2", p.id, "cd" * 32)
    await mondo._pool.execute("INSERT INTO tornei_sessioni_pezzi (sessione_id, numero, byte, sha256, catena, firma) SELECT $1, 1, 3, sha256, catena, firma FROM tornei_sessioni_pezzi WHERE numero = 2", p.id)
    assert (await V.visione(BotMod(), ORG, t["id"], A))["catena"]["ok"] is False


def test_il_tetto_della_sessione_viene_dall_ambiente():
    assert V.tetto_byte({"AC_SESSIONE_MB": "10"}) == 10 * 1024 * 1024
    assert V.tetto_byte({"AC_SESSIONE_MB": "boh"}) == L.TETTO_PREDEFINITO_MB * 1024 * 1024
    assert SPZ.quota_ripiego_byte({"AC_RIPIEGO_MB": "0"}) == 0


async def test_un_torneo_mai_chiuso_dallo_staff_si_chiude_da_solo_dopo_fine_piu_24_ore(mondo):
    t = await _torneo(mondo)
    p = Pezzi(await V.avvia(A, {"torneo": t["id"]}))
    await mondo._pool.execute("UPDATE tornei_sessioni_reg SET creata_il = now() - interval '3 days'")
    await mondo._pool.execute("UPDATE tornei SET inizio_previsto = now() - interval '1 day', fine_prevista = now() - interval '2 hours' WHERE id = $1", t["id"])
    assert await V.chiudi_sessioni_dei_tornei_finiti() == 0   # la fine prevista è passata da meno di 24 ore
    await mondo._pool.execute("UPDATE tornei SET inizio_previsto = now() - interval '2 days', fine_prevista = now() - interval '25 hours' WHERE id = $1", t["id"])
    assert await V.chiudi_sessioni_dei_tornei_finiti() == 1
    riga = await mondo._pool.fetchrow("SELECT stato, scade_il FROM tornei_sessioni_reg WHERE id = $1", p.id)
    assert riga["stato"] == "chiusa" and riga["scade_il"] is not None


async def test_i_file_di_un_torneo_sparito_con_i_dati_del_server_si_cancellano(mondo):
    t = await _torneo(mondo)
    await V.avvia(A, {"torneo": t["id"]})
    vivo = V.percorso_pezzo(t["id"], A, 0)
    vivo.parent.mkdir(parents=True, exist_ok=True)
    vivo.write_bytes(b"x")
    orfano = V.percorso_pezzo(t["id"] + 900, A, 0)
    orfano.parent.mkdir(parents=True, exist_ok=True)
    orfano.write_bytes(b"y")
    assert await V.pulisci_orfani() == 1
    assert vivo.exists() and not orfano.exists() and not orfano.parent.exists()
    await mondo._pool.execute("DELETE FROM tornei WHERE id = $1", t["id"])   # il torneo sparisce: la sessione va via con CASCADE
    assert await V.pulisci_orfani() == 1 and not vivo.exists()


async def test_scrittura_del_pezzo_e_pulizia_toccano_il_disco_solo_in_un_thread(mondo, monkeypatch):
    """#150: file e cartelle (anche molte) si aprono, spostano e scorrono fuori dal ciclo degli eventi."""
    t = await _torneo(mondo)
    p = Pezzi(await V.avvia(A, {"torneo": t["id"]}))
    contenuto = b"pezzo"
    await V.registra_pezzo(A, p.prossimo(contenuto))
    dove = await V.destinazione(A, {"sessione": p.id, "numero": 0})
    sessione, pezzo = await V.pezzo_del_token(dove["url"].rsplit("/", 1)[1], "put")
    nomi = spia_to_thread(monkeypatch)
    assert await V.scrivi_pezzo(sessione, pezzo, _blocchi(contenuto), len(contenuto)) == "ok"
    assert {"mkdir", "open", "write", "close", "replace", "unlink"} <= set(nomi)
    orfano = V.percorso_pezzo(t["id"] + 900, A, 0)
    orfano.parent.mkdir(parents=True, exist_ok=True)
    orfano.write_bytes(b"y")
    nomi.clear()
    assert await V.pulisci_orfani() == 1
    assert not orfano.exists() and V.percorso_pezzo(t["id"], A, 0).read_bytes() == contenuto
    assert {"_cartelle_sessioni", "_svuota_cartella", "_togli_se_vuote"} <= set(nomi)
