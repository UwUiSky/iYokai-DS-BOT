"""
tests/test_iyokai_ac.py
=======================
iYokai AC (D164, #108): le regole pure, il ciclo del torneo e del match, il consenso per modulo con scadenza, il verdetto
(mai salvato senza consenso valido e match in corso), la segnalazione ai partner (solo col consenso, solo partner di quel
torneo e configurati nel .env, dati minimi, firma), il codice del torneo, il diritto di cancellare.
"""

import hashlib
import hmac
import json

import pytest

from core import iyokai_ac_logic as L
from core import iyokai_ac_servizio as S
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import TorneiRepository
from core.web_panel_logic import LimiteFrequenza

G, ORG, A, B = 700, 1, 11, 12
AMB = {"AC_PARTNER_ALFA_NOME": "Casa Alfa", "AC_PARTNER_ALFA_URL": "https://alfa.example/ac", "AC_PARTNER_ALFA_SEGRETO": "s3gr3t0",
       "AC_PARTNER_BETA_NOME": "Casa Beta", "AC_PARTNER_BETA_URL": "https://beta.example/ac", "AC_PARTNER_BETA_SEGRETO": "altro", "AC_MODULO_DISPONIBILE": "1"}


@pytest.fixture
def repo(clean_db, monkeypatch):
    r = TorneiRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(S, "repo", r)
    monkeypatch.setattr(S.build, "repo", r)
    monkeypatch.setattr(S.controllo, "repo", r)
    monkeypatch.setattr(S, "_tentativi_codice", LimiteFrequenza(5, 600))
    monkeypatch.setattr(S, "_tentativi_codice_ip", LimiteFrequenza(20, 600))
    return r


async def _torneo(partner="ALFA", privato=False, aperto=True, regole="Regole del server"):
    t = await S.crea_torneo(G, ORG, "Coppa", "Gioco", regole, partner, privato, ambiente=AMB)
    if aperto:
        await S.imposta_stato(t["id"], G, "aperto")
    return await S.repo.torneo(t["id"])


async def _pronto(consenso=True, invio=True, partner="ALFA"):
    """Torneo aperto, due iscritti, un match; A e B hanno (o no) il consenso anti-cheat."""
    t = await _torneo(partner)
    for u in (A, B):
        await S.iscrivi(t["id"], G, u)
        if consenso:
            await S.accetta_consenso(u, t["id"], t["versione_informativa"], False, modulo="tornei", ambiente=AMB)
            await S.accetta_consenso(u, t["id"], t["versione_informativa"], invio, modulo="anticheat", ambiente=AMB)
    m = await S.crea_match(t["id"], G, "Finale", [A, B])
    return t, m


SOSPETTO = {"match": 0, "versione_client": "1.0", "segnali": [{"tipo": "firme", "dettaglio": "cheatengine.exe", "gravita": 3}]}
PULITO = {"match": 0, "segnali": [{"tipo": "overlay", "dettaglio": "discord", "gravita": 1}]}


def _v(base, m):
    return {**base, "match": m["id"]}


# ------------------------------------------------------------------ regole pure
def test_leggi_verdetto_controlla_tipi_tetti_e_pulisce():
    v = L.leggi_verdetto({"match": 5, "segnali": [{"tipo": "firme", "dettaglio": "a`b\u200bc  d", "gravita": 2}]})
    assert v.esito == "sospetto" and v.segnali[0]["dettaglio"] == "a'bc d"
    assert L.leggi_verdetto({"match": 5, "segnali": [{"tipo": "overlay", "gravita": 1}]}).esito == "pulito"
    for storto in (None, [], {"match": "5", "segnali": []}, {"match": 5, "segnali": "x"}, {"match": True, "segnali": []},
                   {"match": 5, "segnali": [{"tipo": "tastiera", "gravita": 1}]}, {"match": 5, "segnali": [{"tipo": "firme", "gravita": 9}]},
                   {"match": 5, "segnali": [{"tipo": "firme", "gravita": 1}] * (L.MAX_SEGNALI + 1)}):
        with pytest.raises(ErroreAC):
            L.leggi_verdetto(storto)


def test_il_payload_per_il_partner_e_minimo():
    v = L.leggi_verdetto({"match": 5, "segnali": [{"tipo": "firme", "dettaglio": "cheatengine.exe", "gravita": 3},
                                                   {"tipo": "overlay", "dettaglio": "discord", "gravita": 1}]})
    p = L.payload_partner(torneo_id=1, match_id=5, user_id=A, verdetto=v, versione_informativa="v")
    assert set(p) == {"torneo", "match", "giocatore", "esito", "categorie", "segnali", "informativa", "quando"}
    assert p["categorie"] == ["firme"] and p["segnali"] == 1
    assert "cheatengine" not in json.dumps(p) and "discord" not in json.dumps(p)


def test_partner_solo_se_completi_e_https():
    assert set(L.partner_configurati(AMB)) == {"ALFA", "BETA"}
    assert L.partner_configurati({**AMB, "AC_PARTNER_ALFA_URL": "http://alfa.example"}).keys() == {"BETA"}
    assert "ALFA" not in L.partner_configurati({k: v for k, v in AMB.items() if k != "AC_PARTNER_ALFA_SEGRETO"})
    assert "ALFA" not in L.partner_configurati({**AMB, "AC_PARTNER_ALFA_URL": "https://u:p@alfa.example/"})
    assert L.partner_configurati({}) == {}


def test_firma_verificabile_dal_partner():
    corpo, firma = L.corpo_firmato({"a": 1}, "s3gr3t0")
    assert hmac.compare_digest(firma, hmac.new(b"s3gr3t0", corpo, hashlib.sha256).hexdigest())


def test_codice_formato_e_normalizzazione():
    c = L.nuovo_codice()
    assert len(c) == 11 and c[5] == "-" and L.normalizza_codice(c.lower()) == c.replace("-", "")
    assert L.normalizza_codice("ABCDE-0O1I2") is None and L.normalizza_codice(5) is None and L.normalizza_codice("ABC") is None
    assert len({L.nuovo_codice() for _ in range(200)}) == 200


def test_la_versione_cambia_se_cambia_un_documento():
    assert L.versione_documenti({"eula": "a"}) != L.versione_documenti({"eula": "b"}) != L.versione_documenti({})
    assert L.versione_documenti({"eula": "a"}) == L.versione_documenti({"eula": "a"})


def test_chiavi_partner():
    assert L.chiavi_partner_valide("alfa, beta alfa") == ["ALFA", "BETA"] and L.chiavi_partner_valide("") == []
    assert L.chiavi_partner_valide("a!") is None and L.chiavi_partner_valide("a b c d e f") is None


# ------------------------------------------------------------------ torneo e match
async def test_un_partner_non_configurato_si_rifiuta_ma_un_torneo_privato_puo_non_averne(repo):
    with pytest.raises(ErroreAC) as e:
        await S.crea_torneo(G, ORG, "T", "G", partner="NONESISTE", ambiente=AMB)
    assert e.value.chiave == "ac_partner_non_configurato"
    t = await S.crea_torneo(G, ORG, "T", "G", partner=None, privato=True, ambiente=AMB)
    assert t["privato"] is True and list(t["partner"]) == []
    t2 = await S.crea_torneo(G, ORG, "T", "G", partner="alfa beta", ambiente=AMB)
    assert list(t2["partner"]) == ["ALFA", "BETA"]


async def test_stati_del_torneo_e_iscrizione_solo_se_aperto(repo):
    t = await _torneo(aperto=False)
    with pytest.raises(ErroreAC) as e:
        await S.iscrivi(t["id"], G, A)
    assert e.value.chiave == "ac_torneo_non_aperto"
    await S.imposta_stato(t["id"], G, "aperto")
    assert await S.iscrivi(t["id"], G, A) is True and await S.iscrivi(t["id"], G, A) is False
    with pytest.raises(ErroreAC):
        await S.imposta_stato(t["id"], G, "bozza")
    with pytest.raises(ErroreAC):
        await S.torneo_del_server(t["id"], G + 1)  # un altro server non lo vede


async def test_il_match_non_parte_senza_il_consenso_di_tutti(repo):
    t, m = await _pronto(consenso=False)
    with pytest.raises(ErroreAC) as e:
        await S.inizia_match(m["id"], G)
    assert e.value.chiave == "ac_consensi_mancanti" and e.value.valori["n"] == 2
    await S.accetta_consenso(A, t["id"], t["versione_informativa"], False, ambiente=AMB)
    with pytest.raises(ErroreAC) as e:
        await S.inizia_match(m["id"], G)
    assert e.value.valori["n"] == 1 and str(B) in e.value.valori["elenco"]
    await S.accetta_consenso(B, t["id"], t["versione_informativa"], False, ambiente=AMB)
    assert (await S.inizia_match(m["id"], G))["stato"] == "in_corso"
    with pytest.raises(ErroreAC):
        await S.inizia_match(m["id"], G)  # una volta sola
    assert (await S.chiudi_match(m["id"], G))["stato"] == "chiuso" and (await repo.match(m["id"]))["fine"] is not None


async def test_i_giocatori_del_match_devono_essere_iscritti(repo):
    t = await _torneo()
    await S.iscrivi(t["id"], G, A)
    with pytest.raises(ErroreAC) as e:
        await S.crea_match(t["id"], G, "M", [A, B])
    assert e.value.chiave == "ac_giocatore_non_iscritto"
    with pytest.raises(ErroreAC):
        await S.crea_match(t["id"], G, "M", [A])


# ------------------------------------------------------------------ consenso
async def test_consenso_registra_versione_documenti_durata_e_scadenza(repo):
    t = await _torneo()
    await S.iscrivi(t["id"], G, A)
    esito = await S.accetta_consenso(A, t["id"], t["versione_informativa"], True, modulo="anticheat", durata_minuti=60, ambiente=AMB)
    riga = await repo.ultimo_consenso(A, t["id"], "anticheat")
    assert riga["versione"] == t["versione_informativa"] and riga["durata_minuti"] == 60 and riga["azione"] == "accetta"
    assert {"raccolta", "invio_partner", "modulo:anticheat"} <= set(riga["cosa"])
    assert riga["scade_il"] == esito["scade_il"] and 3500 < (riga["scade_il"] - riga["created_at"]).total_seconds() < 3700
    documenti = json.loads(riga["documenti"]) if isinstance(riga["documenti"], str) else riga["documenti"]
    assert set(documenti) == {*L.DOCUMENTI, "eula_modulo"}


async def test_consenso_rifiuta_versione_vecchia_non_iscritti_durata_e_modulo_storti(repo):
    t = await _torneo()
    with pytest.raises(ErroreAC) as e:
        await S.accetta_consenso(A, t["id"], t["versione_informativa"], False, ambiente=AMB)
    assert e.value.chiave == "ac_non_iscritto"
    await S.iscrivi(t["id"], G, A)
    for kw, chiave in (({"versione": "vecchia"}, "ac_informativa_cambiata"), ({"durata_minuti": 5}, "ac_durata_non_valida"),
                       ({"durata_minuti": 9999}, "ac_durata_non_valida"), ({"modulo": "boh"}, "ac_modulo_sconosciuto")):
        argomenti = {"versione": t["versione_informativa"], **kw}
        with pytest.raises(ErroreAC) as e:
            await S.accetta_consenso(A, t["id"], argomenti.pop("versione"), False, ambiente=AMB, **argomenti)
        assert e.value.chiave == chiave
    assert await repo.ultimo_consenso(A, t["id"], "tornei") is None  # niente scritto


async def test_cambiare_un_documento_invalida_il_consenso_dato(repo):
    t, m = await _pronto()
    assert (await S.stato_consenso(A, t))["stato"] == "valido"
    nuovo = await S.imposta_documento(t["id"], G, "privacy", "Nuova informativa")
    assert nuovo["versione_informativa"] != t["versione_informativa"]
    assert (await S.stato_consenso(A, nuovo))["stato"] == "da_dare"
    with pytest.raises(ErroreAC):
        await S.imposta_documento(t["id"], G, "boh", "x")


async def test_il_consenso_e_per_modulo(repo):
    t = await _torneo()
    await S.iscrivi(t["id"], G, A)
    await S.accetta_consenso(A, t["id"], t["versione_informativa"], False, modulo="registrazione", ambiente=AMB)
    assert (await S.stato_consenso(A, t, "registrazione"))["stato"] == "valido"
    assert (await S.stato_consenso(A, t, "anticheat"))["stato"] == "da_dare"
    assert (await S.stato_consenso(A, t))["stato"] == "da_dare"  # di base si parla del modulo tornei


async def test_di_base_il_consenso_e_del_modulo_tornei_e_cosa_si_raccoglie_dipende_dal_modulo(repo):
    t = await _torneo()
    await S.iscrivi(t["id"], G, A)
    await S.accetta_consenso(A, t["id"], t["versione_informativa"], False, ambiente=AMB)
    riga = await repo.ultimo_consenso(A, t["id"], "tornei")
    assert "modulo:tornei" in riga["cosa"] and "raccolta:iscrizione" in riga["cosa"] and "raccolta:processi" not in riga["cosa"]
    assert (await S.stato_consenso(A, t))["stato"] == "valido"
    assert await S.revoca_consenso(A, t["id"]) is True and (await S.stato_consenso(A, t))["stato"] == "da_dare"
    await S.accetta_consenso(A, t["id"], t["versione_informativa"], False, modulo="registrazione", ambiente=AMB)
    assert {"raccolta:video_pc", "raccolta:impronte_pezzi", "raccolta:video_su_richiesta"} <= set((await repo.ultimo_consenso(A, t["id"], "registrazione"))["cosa"])
    await S.accetta_consenso(A, t["id"], t["versione_informativa"], False, modulo="anticheat", ambiente=AMB)
    assert {f"raccolta:{d}" for d in L.DATI_RACCOLTI} <= set((await repo.ultimo_consenso(A, t["id"], "anticheat"))["cosa"])


async def test_il_modulo_anticheat_non_si_accende_finche_non_e_disponibile(repo):
    t = await _torneo()
    await S.iscrivi(t["id"], G, A)
    for ambiente in ({}, {"AC_MODULO_DISPONIBILE": "0"}, {"AC_MODULO_DISPONIBILE": "si"}):
        with pytest.raises(ErroreAC) as e:
            await S.accetta_consenso(A, t["id"], t["versione_informativa"], False, modulo="anticheat", ambiente=ambiente)
        assert e.value.chiave == "ac_modulo_non_disponibile"
    assert await repo.ultimo_consenso(A, t["id"], "anticheat") is None
    await S.accetta_consenso(A, t["id"], t["versione_informativa"], False, modulo="tornei", ambiente={})  # gli altri moduli sì
    await S.accetta_consenso(A, t["id"], t["versione_informativa"], False, modulo="anticheat", ambiente={"AC_MODULO_DISPONIBILE": "1"})


def test_la_dichiarazione_elenca_i_dati_del_modulo():
    assert L.DATI_PER_MODULO["tornei"] == ("iscrizione", "punteggi", "screenshot_punteggio")
    assert L.DATI_PER_MODULO["registrazione"] == ("video_pc", "impronte_pezzi", "video_su_richiesta")
    assert L.DATI_PER_MODULO["anticheat"] == L.DATI_RACCOLTI + ("hardware", "ban") and set(L.DATI_PER_MODULO) == set(L.MODULI)


# ------------------------------------------------------------------ verdetto
async def test_il_verdetto_si_salva_solo_con_match_in_corso_e_consenso(repo):
    t, m = await _pronto()
    with pytest.raises(ErroreAC) as e:  # match non ancora iniziato
        await S.registra_verdetto(A, _v(PULITO, m), AMB)
    assert e.value.chiave == "ac_match_non_attivo"
    await S.inizia_match(m["id"], G)
    esito = await S.registra_verdetto(A, _v(PULITO, m), AMB)
    assert esito["esito"] == "pulito" and esito["segnalazioni"] == []
    with pytest.raises(ErroreAC) as e:  # uno che non è nel match
        await S.registra_verdetto(99, _v(PULITO, m), AMB)
    assert e.value.chiave == "ac_match_non_attivo"
    await S.chiudi_match(m["id"], G)
    with pytest.raises(ErroreAC):
        await S.registra_verdetto(A, _v(PULITO, m), AMB)
    assert len(await repo.verdetti_match(m["id"])) == 1


async def test_senza_consenso_valido_nulla_si_salva(repo, clean_db):
    t, m = await _pronto()
    await S.inizia_match(m["id"], G)
    await S.revoca_consenso(A, t["id"], "anticheat")  # revocato
    with pytest.raises(ErroreAC) as e:
        await S.registra_verdetto(A, _v(SOSPETTO, m), AMB)
    assert e.value.chiave == "ac_consenso_mancante"
    await clean_db.execute("UPDATE ac_consensi SET scade_il = now() - interval '1 minute' WHERE user_id = $1 AND azione = 'accetta'", B)
    with pytest.raises(ErroreAC) as e:  # scaduto: il modulo si è spento da solo
        await S.registra_verdetto(B, _v(SOSPETTO, m), AMB)
    assert e.value.chiave == "ac_consenso_mancante"
    assert await clean_db.fetchval("SELECT count(*) FROM ac_verdetti") == 0
    assert await clean_db.fetchval("SELECT count(*) FROM ac_segnalazioni") == 0


async def test_il_match_parte_col_consenso_tornei_non_serve_l_anticheat(repo):
    t = await _torneo()
    for u in (A, B):
        await S.iscrivi(t["id"], G, u)
        await S.accetta_consenso(u, t["id"], t["versione_informativa"], False, ambiente={})
    m = await S.crea_match(t["id"], G, "M", [A, B])
    assert (await S.inizia_match(m["id"], G))["stato"] == "in_corso"
    with pytest.raises(ErroreAC) as e:  # ma il verdetto vuole il consenso anticheat
        await S.registra_verdetto(A, _v(PULITO, m), AMB)
    assert e.value.chiave == "ac_consenso_mancante"


async def test_un_consenso_per_un_altro_modulo_non_fa_partire_il_match(repo):
    t = await _torneo()
    for u in (A, B):
        await S.iscrivi(t["id"], G, u)
        await S.accetta_consenso(u, t["id"], t["versione_informativa"], False, modulo="registrazione", ambiente=AMB)
    m = await S.crea_match(t["id"], G, "M", [A, B])
    with pytest.raises(ErroreAC) as e:
        await S.inizia_match(m["id"], G)
    assert e.value.chiave == "ac_consensi_mancanti"


# ------------------------------------------------------------------ partner
async def test_la_segnalazione_parte_in_coda_solo_col_consenso_all_invio(repo):
    t, m = await _pronto(invio=False)
    await S.inizia_match(m["id"], G)
    esito = await S.registra_verdetto(A, _v(SOSPETTO, m), AMB)
    assert esito["esito"] == "sospetto" and esito["segnalazioni"] == []  # verdetto sì, partner no
    assert await repo.segnalazioni_persona(A) == []


async def test_la_segnalazione_va_solo_ai_partner_di_quel_torneo_e_solo_se_sospetto(repo):
    t, m = await _pronto(partner="ALFA")
    await S.inizia_match(m["id"], G)
    assert (await S.registra_verdetto(A, _v(PULITO, m), AMB))["segnalazioni"] == []  # pulito: niente al partner
    esito = await S.registra_verdetto(A, _v(SOSPETTO, m), AMB)
    assert [r["partner"] for r in esito["segnalazioni"]] == ["ALFA"] and esito["segnalazioni"][0]["stato"] == "in_coda"
    payload = esito["segnalazioni"][0]["payload"]
    payload = json.loads(payload) if isinstance(payload, str) else payload
    assert payload["categorie"] == ["firme"] and "cheatengine" not in json.dumps(payload)


async def test_torneo_privato_senza_partner_non_invia_mai(repo):
    t, m = await _pronto(partner=None)
    await S.inizia_match(m["id"], G)
    esito = await S.registra_verdetto(A, _v(SOSPETTO, m), AMB)
    assert esito["esito"] == "sospetto" and esito["segnalazioni"] == []


async def test_partner_non_piu_configurato_non_invia_e_si_segna(repo):
    t, m = await _pronto()
    await S.inizia_match(m["id"], G)
    esito = await S.registra_verdetto(A, _v(SOSPETTO, m), ambiente={})  # il .env non ha più il partner
    assert esito["segnalazioni"][0]["stato"] == "non_configurato"
    inviati = []

    async def invia(*a):
        inviati.append(a)

    assert (await S.svuota_coda(invia, {}))["inviate"] == 0 and inviati == []


async def test_coda_invia_firmato_e_una_volta_sola(repo):
    t, m = await _pronto()
    await S.inizia_match(m["id"], G)
    await S.registra_verdetto(A, _v(SOSPETTO, m), AMB)
    inviati = []

    async def invia(partner, corpo, firma):
        inviati.append((partner.url, corpo, firma))

    assert (await S.svuota_coda(invia, AMB))["inviate"] == 1
    url, corpo, firma = inviati[0]
    assert url == "https://alfa.example/ac" and firma == hmac.new(b"s3gr3t0", corpo, hashlib.sha256).hexdigest()
    assert (await S.svuota_coda(invia, AMB))["inviate"] == 0 and len(inviati) == 1
    assert (await repo.segnalazioni_persona(A))[0]["stato"] == "inviata"


async def test_consenso_revocato_prima_dell_invio_annulla_e_svuota_il_payload(repo):
    t, m = await _pronto()
    await S.inizia_match(m["id"], G)
    await S.registra_verdetto(A, _v(SOSPETTO, m), AMB)
    await S.revoca_consenso(A, t["id"], "anticheat")
    inviati = []

    async def invia(*a):
        inviati.append(a)

    assert (await S.svuota_coda(invia, AMB))["annullate"] == 1 and inviati == []
    riga = (await repo.segnalazioni_persona(A))[0]
    assert riga["stato"] == "annullata" and (json.loads(riga["payload"]) if isinstance(riga["payload"], str) else riga["payload"]) == {}


async def test_errore_del_partner_riprova_con_pausa_e_poi_si_ferma(repo, clean_db):
    t, m = await _pronto()
    await S.inizia_match(m["id"], G)
    await S.registra_verdetto(A, _v(SOSPETTO, m), AMB)

    async def rotto(*a):
        raise RuntimeError("giù")

    assert (await S.svuota_coda(rotto, AMB))["errori"] == 1
    riga = (await repo.segnalazioni_persona(A))[0]
    assert riga["stato"] == "in_coda" and riga["tentativi"] == 1 and riga["ultimo_errore"] == "RuntimeError"
    assert (await S.svuota_coda(rotto, AMB))["errori"] == 0  # la pausa non è passata
    for _ in range(L.MAX_TENTATIVI):
        await clean_db.execute("UPDATE ac_segnalazioni SET prossimo_invio = now() - interval '1 second' WHERE stato = 'in_coda'")
        await S.svuota_coda(rotto, AMB)
    assert (await repo.segnalazioni_persona(A))[0]["stato"] == "errore"


# ------------------------------------------------------------------ codice
async def test_il_codice_iscrive_e_da_i_documenti_di_quel_torneo(repo, clean_db):
    t = await _torneo(regole="Regole X")
    codice = await S.crea_codice(t["id"], G, ORG, 2)
    assert await clean_db.fetchval("SELECT count(*) FROM tornei_codici WHERE impronta = $1", codice) == 0  # solo l'impronta
    esito = await S.entra_con_codice(A, codice.lower(), "1.2.3.4")
    assert esito["torneo"]["id"] == t["id"] and esito["dichiarazione"]["documenti"]["regolamento"] == "Regole X"
    assert await repo.e_iscritto(t["id"], A)
    assert esito["dichiarazione"]["moduli"] == list(L.MODULI) and esito["dichiarazione"]["non_rileva"] == list(L.NON_RILEVA)


async def test_codice_sbagliato_scaduto_o_di_torneo_chiuso_stessa_risposta_e_limiti(repo, clean_db):
    t = await _torneo()
    codice = await S.crea_codice(t["id"], G, ORG, 1)
    for storto in ("AAAAA-AAAAA", "x", None, 7):
        with pytest.raises(ErroreAC) as e:
            await S.entra_con_codice(A, storto)
        assert e.value.chiave == "ac_codice_non_valido"
    for _ in range(2):  # già 4 errori: il quinto è l'ultimo
        with pytest.raises(ErroreAC):
            await S.entra_con_codice(A, "AAAAA-AAAAA")
    with pytest.raises(ErroreAC) as e:
        await S.entra_con_codice(A, codice)  # persona bloccata anche col codice giusto
    assert e.value.chiave == "ac_troppi_tentativi"
    await clean_db.execute("UPDATE tornei_codici SET scade_il = now() - interval '1 minute'")
    with pytest.raises(ErroreAC) as e:
        await S.entra_con_codice(B, codice)
    assert e.value.chiave == "ac_codice_non_valido"


async def test_limite_per_indirizzo(repo):
    for i in range(20):
        with pytest.raises(ErroreAC):
            await S.entra_con_codice(1000 + i, "AAAAA-AAAAA", "9.9.9.9")
    with pytest.raises(ErroreAC) as e:
        await S.entra_con_codice(5000, "AAAAA-AAAAA", "9.9.9.9")
    assert e.value.chiave == "ac_troppi_tentativi"


# ------------------------------------------------------------------ diritti
async def test_cancella_miei_dati_toglie_verdetti_e_segnalazioni_e_revoca(repo, clean_db):
    t, m = await _pronto()
    await S.inizia_match(m["id"], G)
    await S.registra_verdetto(A, _v(SOSPETTO, m), AMB)
    await S.registra_verdetto(B, _v(PULITO, m), AMB)
    assert await S.cancella_miei_dati(A) == 1
    assert await repo.verdetti_persona(A) == [] and await repo.segnalazioni_persona(A) == []
    assert len(await repo.verdetti_persona(B)) == 1  # gli altri restano
    assert (await S.stato_consenso(A, t))["stato"] == "da_dare"
    for modulo in ("tornei", "anticheat"):
        assert (await repo.ultimo_consenso(A, t["id"], modulo))["azione"] == "revoca"
    assert await clean_db.fetchval("SELECT count(*) FROM ac_consensi WHERE user_id = $1", A) == 4  # la storia resta


async def test_il_registro_dei_dati_conosce_le_tabelle_nuove():
    from core import data_registry as reg

    nomi = {t.nome for t in reg.REGISTRO}
    assert {"tornei", "tornei_iscritti", "tornei_match", "tornei_match_giocatori", "ac_consensi", "ac_verdetti", "ac_segnalazioni"} <= nomi
    scaduti = {t.nome: t.scadenza.giorni for t in reg.REGISTRO if t.scadenza and t.nome.startswith("ac_")}
    assert scaduti == {"ac_verdetti": 90, "ac_segnalazioni": 90, "ac_impronte": 90, "ac_richieste_registrazione": 90, "ac_caricamenti": 90,
                        "ac_nonce": 1, "ac_build": 120, "ac_sessioni": 120, "ac_pulizie": 90,
                        "ac_richieste_build": 30, "ac_manomissioni": 120, "ac_domande": 30, "ac_confronti": 90,
                        "ac_hwid": 90, "ac_tpm_attivazioni": 120}


async def test_la_dichiarazione_porta_i_dati_del_modulo_e_i_moduli_disponibili(repo):
    t = await _torneo()
    d = S.dichiarazione(t, AMB)
    assert d["raccolta"] == list(L.DATI_PER_MODULO["tornei"]) and "processi" not in d["raccolta"]
    assert set(d["raccolta_moduli"]) == set(L.MODULI) and d["moduli_disponibili"] == list(L.MODULI)
    assert S.dichiarazione(t, {}, "anticheat")["raccolta"] == [*L.DATI_RACCOLTI, "hardware", "ban"]
    assert "anticheat" not in S.dichiarazione(t, {})["moduli_disponibili"]
