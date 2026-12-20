"""
tests/test_ac_spazio.py
=======================
Lo spazio S3 del server che ospita (D167): indirizzo scelto da un admin (SSRF), credenziali cifrate e mai rimandate, URL firmati solo con una
richiesta aperta, controllo DIRETTO dell'oggetto caricato (peso e impronta), ripiego con quota, visione dei moderatori e cancellazione a fine
revisione. Lo spazio è un finto in memoria che controlla davvero ogni firma SigV4.
"""

import hashlib
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlsplit

import pytest

from core import ac_dettagli_servizio as DT
from core import ac_registrazioni_servizio as R
from core import ac_spazio as Z
from core import ac_spazio_servizio as SV
from core import iyokai_ac_servizio as S
from core import s3_firma as F
from core import safe_http
from core.iyokai_ac_logic import ErroreAC
from core.oauth_crypto import generate_key
from core import tornei_punteggi_servizio as T
from core.repositories.tornei_repo import TorneiRepository
from tests.test_ac_registrazioni import A, B, ESTRANEO, G, ORG, BotFinto, _match
from tests.support.spia_thread import spia_to_thread

CHIAVE, SEGRETO = "AKIATESTTESTTEST", "segretissimo-di-prova-0123456789"
HOST, BUCKET = "s3.esempio.org", "registrazioni"


def h(x: bytes) -> str:
    return hashlib.sha256(x).hexdigest()


class S3Finto:
    """Un servizio S3 in memoria: controlla la firma di ogni richiesta e di ogni URL firmato."""

    def __init__(self, valida_checksum=True, restituisce_checksum=True):
        self.oggetti: dict[str, tuple[bytes, str]] = {}
        self.valida_checksum, self.restituisce_checksum = valida_checksum, restituisce_checksum
        self.giu = False
        self.scaricati: list[str] = []

    def _firma_ok(self, metodo, percorso, query, intest, payload) -> bool:
        auth = intest.get("Authorization", "")
        firmate = auth.split("SignedHeaders=")[1].split(",")[0].split(";")
        atteso, _ = F.firma(metodo, percorso, query, {k: intest[k] for k in intest if k.lower() in firmate}, payload, SEGRETO, "auto",
                            datetime.strptime(intest["x-amz-date"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc))
        return auth.endswith("Signature=" + atteso)

    async def __call__(self, url, *, metodo="GET", headers=None, corpo=None, max_bytes=0, calcola_sha256=False, timeout_s=0):
        if self.giu:
            return None
        parti = urlsplit(url)
        assert parti.scheme == "https" and parti.hostname == HOST
        if not self._firma_ok(metodo, parti.path, dict(parse_qsl(parti.query)), headers, hashlib.sha256(corpo or b"").hexdigest()):
            return safe_http.RispostaGrezza(403, {}, "", 0)
        chiave = parti.path
        if metodo == "PUT":
            sha64 = headers.get("x-amz-checksum-sha256")
            if sha64 and self.valida_checksum and Z.sha_da_base64(sha64) != h(corpo):
                return safe_http.RispostaGrezza(400, {}, "", 0)
            self.oggetti[chiave] = (corpo, sha64 or "")
            return safe_http.RispostaGrezza(200, {}, "", 0)
        if chiave not in self.oggetti:
            return safe_http.RispostaGrezza(404, {}, "", 0)
        dati, sha64 = self.oggetti[chiave]
        if metodo == "DELETE":
            del self.oggetti[chiave]
            return safe_http.RispostaGrezza(204, {}, "", 0)
        intest = {"content-length": str(len(dati))}
        if metodo == "HEAD":
            if self.restituisce_checksum and sha64 and headers.get("x-amz-checksum-mode"):
                intest["x-amz-checksum-sha256"] = sha64
            return safe_http.RispostaGrezza(200, intest, "", 0)
        self.scaricati.append(chiave)
        return safe_http.RispostaGrezza(200, intest, h(dati), len(dati))

    def carica(self, url, intestazioni, dati: bytes) -> int:
        """Il giocatore usa l'URL firmato: la firma deve valere per QUESTO corpo e queste intestazioni."""
        parti = urlsplit(url)
        q = dict(parse_qsl(parti.query))
        firmate = q["X-Amz-SignedHeaders"].split(";")
        intest = {"host": HOST, "content-length": str(len(dati)), **{k: v for k, v in intestazioni.items()}}
        sig = q.pop("X-Amz-Signature")
        atteso, _ = F.firma("PUT", parti.path, q, {k: intest[k] for k in firmate}, F.PAYLOAD_NON_FIRMATO, SEGRETO, "auto",
                            datetime.strptime(q["X-Amz-Date"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc))
        if sig != atteso:
            return 403
        sha64 = intestazioni.get("x-amz-checksum-sha256")
        if sha64 and self.valida_checksum and Z.sha_da_base64(sha64) != h(dati):
            return 400
        self.oggetti[parti.path] = (dati, sha64 or "")
        return 200


@pytest.fixture
def repo(clean_db, monkeypatch):
    r = TorneiRepository(pool_provider=lambda: clean_db)
    for modulo in (S, T, R, SV, DT):
        monkeypatch.setattr(modulo, "repo", r)
    monkeypatch.setattr(T, "ascoltatori", [])
    return r


@pytest.fixture
def s3(monkeypatch):
    finto = S3Finto()
    monkeypatch.setattr(safe_http, "safe_richiesta_grezza", finto)

    async def risolve(url):
        return True

    monkeypatch.setattr(safe_http, "url_e_sicuro", risolve)
    chiave = generate_key()
    monkeypatch.setattr(Z, "_chiave_cifratura", lambda: chiave)
    monkeypatch.setattr(SV, "_chiave_token", lambda: hashlib.sha256(b"prova").digest())
    return finto


async def _spazio(repo_, s3_):
    await SV.imposta_spazio(G, ORG, f"https://{HOST}", "auto", BUCKET, CHIAVE, SEGRETO)


async def _richiesta(repo_, pezzi: list[bytes]):
    t, m = await _match(repo_)
    for n, dati in enumerate(pezzi):
        await repo_.salva_impronta(m["id"], A, n, h(dati))
    await repo_.crea_richiesta_registrazione(m["id"], A, ORG, "controllo", 7)
    return t, m


def _chiedi(m, pezzi: list[bytes], numeri=None):
    return {"match": m["id"], "pezzi": [{"numero": n, "byte": len(pezzi[n]), "sha256": h(pezzi[n])} for n in (numeri or range(len(pezzi)))]}


# ---------------------------------------------------------------- indirizzo scelto da un utente
@pytest.mark.parametrize("testo", [
    "http://s3.esempio.org", "127.0.0.1", "https://10.0.0.5", "localhost", "https://localhost", "intranet.local", "db.internal",
    "https://utente:pass@s3.esempio.org", "s3.esempio.org:9000", "https://s3.esempio.org/percorso", "https://s3.esempio.org?x=1",
    "[::1]", "2130706433", "", None, 5, "a" * 300 + ".org",
])
def test_endpoint_pericolosi_rifiutati(testo):
    with pytest.raises(ErroreAC) as e:
        Z.valida_endpoint(testo)
    assert e.value.chiave == "ac_spazio_endpoint"


def test_endpoint_buoni():
    assert Z.valida_endpoint("https://S3.Esempio.org/") == "s3.esempio.org"
    assert Z.valida_endpoint("abc.r2.cloudflarestorage.com:443") == "abc.r2.cloudflarestorage.com"


async def test_la_richiesta_di_rete_rifiuta_indirizzi_privati():
    for url in ("https://127.0.0.1/b/k", "https://169.254.169.254/latest", "http://s3.esempio.org/b/k", "https://s3.esempio.org:9000/b/k"):
        assert await safe_http.safe_richiesta_grezza(url) is None


@pytest.mark.parametrize("campo,valore,chiave", [
    ("regione", "Us East!", "ac_spazio_regione"), ("bucket", "../x", "ac_spazio_bucket"), ("bucket", "ab", "ac_spazio_bucket"),
    ("chiave", "corta", "ac_spazio_credenziali"), ("segreto", "ha spazi dentro il segreto", "ac_spazio_credenziali"),
])
def test_campi_storti(campo, valore, chiave):
    campi = {"endpoint": HOST, "regione": "auto", "bucket": BUCKET, "chiave": CHIAVE, "segreto": SEGRETO, campo: valore}
    with pytest.raises(ErroreAC) as e:
        Z.valida_campi(**campi)
    assert e.value.chiave == chiave


# ---------------------------------------------------------------- credenziali
async def test_credenziali_cifrate_e_mai_rimandate(repo, s3, clean_db, caplog):
    caplog.set_level("DEBUG")
    stato = await SV.imposta_spazio(G, ORG, f"https://{HOST}", "auto", BUCKET, CHIAVE, SEGRETO)
    assert stato["provato_ok"] and stato["vincola"] and s3.oggetti == {}  # l'oggettino di prova è stato cancellato
    riga = await repo.spazio(G)
    assert CHIAVE not in riga["chiave_cifrata"] and SEGRETO not in riga["segreto_cifrato"]
    assert SEGRETO not in repr(await SV.stato_spazio(G)) and CHIAVE not in repr(await SV.stato_spazio(G))
    assert "Spazio(" in repr(Z.da_riga(riga)) and SEGRETO not in repr(Z.da_riga(riga))
    assert SEGRETO not in caplog.text and CHIAVE not in caplog.text


async def test_le_credenziali_sono_legate_al_server(repo, s3):
    await _spazio(repo, s3)
    riga = dict(await repo.spazio(G))
    riga["guild_id"] = G + 1  # copiate in un altro server non si leggono
    with pytest.raises(ErroreAC) as e:
        Z.da_riga(riga)
    assert e.value.chiave == "ac_spazio_illeggibile"


async def test_prova_fallita_non_salva_niente(repo, s3):
    s3.giu = True
    with pytest.raises(ErroreAC) as e:
        await SV.imposta_spazio(G, ORG, HOST, "auto", BUCKET, CHIAVE, SEGRETO)
    assert e.value.chiave == "ac_spazio_prova_fallita" and await repo.spazio(G) is None


async def test_senza_chiave_di_cifratura_non_si_prova_nemmeno(repo, s3, monkeypatch):
    monkeypatch.setattr(Z, "_chiave_cifratura", lambda: (_ for _ in ()).throw(ErroreAC("ac_spazio_senza_cifratura")))
    with pytest.raises(ErroreAC) as e:
        await SV.imposta_spazio(G, ORG, HOST, "auto", BUCKET, CHIAVE, SEGRETO)
    assert e.value.chiave == "ac_spazio_senza_cifratura" and await repo.spazio(G) is None


async def test_servizio_che_ignora_il_checksum_non_vincola(repo, monkeypatch):
    finto = S3Finto(valida_checksum=False)
    monkeypatch.setattr(safe_http, "safe_richiesta_grezza", finto)

    async def ok(url):
        return True

    monkeypatch.setattr(safe_http, "url_e_sicuro", ok)
    chiave = generate_key()
    monkeypatch.setattr(Z, "_chiave_cifratura", lambda: chiave)
    stato = await SV.imposta_spazio(G, ORG, HOST, "auto", BUCKET, CHIAVE, SEGRETO)
    assert stato["provato_ok"] and stato["vincola"] is False


# ---------------------------------------------------------------- URL firmati
async def test_url_firmati_solo_con_richiesta_consenso_e_impronta_nota(repo, s3):
    await _spazio(repo, s3)
    pezzi = [b"uno", b"due"]
    t, m = await _match(repo)
    for n, d in enumerate(pezzi):
        await repo.salva_impronta(m["id"], A, n, h(d))
    with pytest.raises(ErroreAC) as e:  # nessuna richiesta
        await SV.destinazioni(A, _chiedi(m, pezzi))
    assert e.value.chiave == "ac_nessuna_richiesta"
    await repo.crea_richiesta_registrazione(m["id"], A, ORG, "controllo", 7)
    with pytest.raises(ErroreAC) as e:  # un pezzo che in partita non c'era
        await SV.destinazioni(A, {"match": m["id"], "pezzi": [{"numero": 7, "byte": 3, "sha256": h(b"x")}]})
    assert e.value.chiave == "ac_impronta_diversa"
    with pytest.raises(ErroreAC) as e:  # impronta diversa da quella di partita
        await SV.destinazioni(A, {"match": m["id"], "pezzi": [{"numero": 0, "byte": 3, "sha256": h(b"altro")}]})
    assert e.value.chiave == "ac_impronta_diversa"
    with pytest.raises(ErroreAC) as e:  # l'altro giocatore non ha nessuna richiesta
        await SV.destinazioni(B, _chiedi(m, pezzi))
    assert e.value.chiave == "ac_nessuna_richiesta"
    risposta = await SV.destinazioni(A, _chiedi(m, pezzi))
    assert risposta["dove"] == "s3" and [p["numero"] for p in risposta["pezzi"]] == [0, 1]
    uno = risposta["pezzi"][0]
    assert uno["metodo"] == "PUT" and uno["intestazioni"] == {"x-amz-checksum-sha256": Z.base64_sha(h(b"uno"))}
    assert SEGRETO not in repr(risposta) and "X-Amz-Expires=900" in uno["url"] and "content-length" in uno["url"]


async def test_url_firmato_vale_solo_per_quel_peso_e_quell_impronta(repo, s3):
    await _spazio(repo, s3)
    t, m = await _richiesta(repo, [b"contenuto"])
    p = (await SV.destinazioni(A, _chiedi(m, [b"contenuto"])))["pezzi"][0]
    assert s3.carica(p["url"], p["intestazioni"], b"contenuto") == 200
    assert s3.carica(p["url"], p["intestazioni"], b"contenuto piu lungo") == 403  # il peso è nella firma
    assert s3.carica(p["url"], {"x-amz-checksum-sha256": Z.base64_sha(h(b"altro"))}, b"contenuto") == 403  # l'impronta è nella firma


async def test_senza_spazio_ne_ripiego_niente_destinazione(repo, s3):
    t, m = await _richiesta(repo, [b"a"])
    with pytest.raises(ErroreAC) as e:
        await SV.destinazioni(A, _chiedi(m, [b"a"]), ambiente={"AC_RIPIEGO_MB": "0"})
    assert e.value.chiave == "ac_destinazione_assente"


async def test_consenso_revocato_niente_url(repo, s3):
    await _spazio(repo, s3)
    t, m = await _richiesta(repo, [b"a"])
    await S.revoca_consenso(A, t["id"], "registrazione")
    with pytest.raises(ErroreAC) as e:
        await SV.destinazioni(A, _chiedi(m, [b"a"]))
    assert e.value.chiave == "ac_consenso_mancante"


@pytest.mark.parametrize("pezzi", [None, [], "x", [{"numero": 0, "byte": 0, "sha256": "a" * 64}], [{"numero": 0, "byte": 5}],
                                   [{"numero": 0, "byte": True, "sha256": "a" * 64}], [{"numero": 0, "byte": 1, "sha256": "A" * 64}],
                                   [{"numero": 0, "byte": 1, "sha256": "a" * 64}] * 2, [{"numero": 0, "byte": 10 ** 12, "sha256": "a" * 64}]])
async def test_richieste_storte_rifiutate(repo, s3, pezzi):
    t, m = await _richiesta(repo, [b"a"])
    with pytest.raises(ErroreAC):
        await SV.destinazioni(A, {"match": m["id"], "pezzi": pezzi})


# ---------------------------------------------------------------- controllo diretto dell'oggetto
async def _carica(s3, risposta, i, dati):
    p = risposta["pezzi"][i]
    assert s3.carica(p["url"], p["intestazioni"], dati) == 200


async def test_caricamento_vero_si_verifica_sull_oggetto(repo, s3):
    await _spazio(repo, s3)
    pezzi = [b"primo pezzo", b"secondo"]
    t, m = await _richiesta(repo, pezzi)
    r = await SV.destinazioni(A, _chiedi(m, pezzi))
    for i, d in enumerate(pezzi):
        await _carica(s3, r, i, d)
    assert (await R.registra_caricamento(A, {"match": m["id"], "numero": 0, "sha256": h(pezzi[0])}))[1] == "in_corso"
    assert (await R.registra_caricamento(A, {"match": m["id"], "numero": 1, "sha256": h(pezzi[1])}))[1] == "completata"
    assert s3.scaricati == []  # il servizio ha letto l'impronta già verificata (HEAD), non ha scaricato niente
    assert (await repo.oggetto(m["id"], A, 0))["stato"] == "verificato"


async def test_il_client_che_mente_non_passa(repo, s3):
    """Dichiara l'impronta giusta ma sullo spazio c'è altro: oggi lo scrive solo chi controlla l'oggetto."""
    await _spazio(repo, s3)
    t, m = await _richiesta(repo, [b"vero"])
    r = await SV.destinazioni(A, _chiedi(m, [b"vero"]))
    chiave = next(iter(s3.oggetti), None)
    assert chiave is None
    s3.oggetti[urlsplit(r["pezzi"][0]["url"]).path] = (b"video falso", Z.base64_sha(h(b"vero")))  # servizio che mente sul checksum
    richiesta, esito = await R.registra_caricamento(A, {"match": m["id"], "numero": 0, "sha256": h(b"vero")})
    assert esito == "diverso"  # il peso non è quello firmato


async def test_oggetto_con_peso_giusto_ma_contenuto_diverso_senza_checksum(repo, monkeypatch):
    """Spazio che non vincola: il servizio scarica in streaming e calcola lui lo SHA-256."""
    finto = S3Finto(valida_checksum=False, restituisce_checksum=False)
    monkeypatch.setattr(safe_http, "safe_richiesta_grezza", finto)

    async def ok(url):
        return True

    monkeypatch.setattr(safe_http, "url_e_sicuro", ok)
    chiave = generate_key()
    monkeypatch.setattr(Z, "_chiave_cifratura", lambda: chiave)
    await SV.imposta_spazio(G, ORG, HOST, "auto", BUCKET, CHIAVE, SEGRETO)
    t, m = await _richiesta(repo, [b"vero"])
    r = await SV.destinazioni(A, _chiedi(m, [b"vero"]))
    assert "content-length" not in r["pezzi"][0]["url"] and r["pezzi"][0]["intestazioni"] == {}
    finto.carica(r["pezzi"][0]["url"], {}, b"fals")  # stesso peso, altro contenuto
    _, esito = await R.registra_caricamento(A, {"match": m["id"], "numero": 0, "sha256": h(b"vero")})
    assert esito == "diverso" and finto.scaricati  # ha scaricato e calcolato


async def test_oggetto_mai_caricato_o_spazio_giu_non_decide_niente(repo, s3):
    await _spazio(repo, s3)
    t, m = await _richiesta(repo, [b"a"])
    r = await SV.destinazioni(A, _chiedi(m, [b"a"]))
    with pytest.raises(ErroreAC) as e:
        await R.registra_caricamento(A, {"match": m["id"], "numero": 0, "sha256": h(b"a")})
    assert e.value.chiave == "ac_oggetto_non_trovato"
    await _carica(s3, r, 0, b"a")
    s3.giu = True
    with pytest.raises(ErroreAC) as e:
        await R.registra_caricamento(A, {"match": m["id"], "numero": 0, "sha256": h(b"a")})
    assert e.value.chiave == "ac_verifica_non_riuscita"
    assert await repo.caricamenti((await repo.richiesta_registrazione(m["id"], A))["id"]) == {}  # niente salvato, niente segnalato
    s3.giu = False
    assert (await R.registra_caricamento(A, {"match": m["id"], "numero": 0, "sha256": h(b"a")}))[1] == "completata"


async def test_pezzo_verificato_non_si_riscrive(repo, s3):
    await _spazio(repo, s3)
    t, m = await _richiesta(repo, [b"a", b"b"])
    r = await SV.destinazioni(A, _chiedi(m, [b"a", b"b"], [0]))
    await _carica(s3, r, 0, b"a")
    await R.registra_caricamento(A, {"match": m["id"], "numero": 0, "sha256": h(b"a")})
    with pytest.raises(ErroreAC) as e:
        await SV.destinazioni(A, _chiedi(m, [b"a", b"b"], [0]))
    assert e.value.chiave == "ac_pezzo_gia_verificato"


# ---------------------------------------------------------------- ripiego sul nostro server
async def _blocchi(*pezzi):
    for p in pezzi:
        yield p


async def test_ripiego_con_quota_per_torneo_e_scrittura_verificata(repo, s3, tmp_path):
    amb = {"AC_RIPIEGO_MB": "1", "AC_RIPIEGO_DIR": str(tmp_path)}
    t, m = await _richiesta(repo, [b"x" * 600_000, b"y" * 600_000])
    r = await SV.destinazioni(A, _chiedi(m, [b"x" * 600_000, b"y" * 600_000], [0]), ambiente=amb)
    assert r["dove"] == "ripiego"
    with pytest.raises(ErroreAC) as e:  # 1 MB per torneo: il secondo pezzo non ci sta
        await SV.destinazioni(A, _chiedi(m, [b"x" * 600_000, b"y" * 600_000]), ambiente=amb)
    assert e.value.chiave == "ac_quota_ripiego"
    dati = SV.leggi_token(r["pezzi"][0]["url"].rsplit("/", 1)[1])
    riga = await SV.riga_del_token(dati, "put")
    assert riga is not None and await SV.riga_del_token(dati, "get") is None
    assert await SV.scrivi_ripiego(riga, _blocchi(b"x" * 600_000), 600_000, amb) == "ok"
    assert SV.percorso_ripiego(t["id"], m["id"], A, 0, amb).read_bytes() == b"x" * 600_000
    assert (await R.registra_caricamento(A, {"match": m["id"], "numero": 0, "sha256": h(b"x" * 600_000)}))[1] == "in_corso"


async def test_ripiego_rifiuta_peso_e_contenuto_sbagliati(repo, s3, tmp_path):
    amb = {"AC_RIPIEGO_MB": "5", "AC_RIPIEGO_DIR": str(tmp_path)}
    t, m = await _richiesta(repo, [b"vero"])
    await SV.destinazioni(A, _chiedi(m, [b"vero"]), ambiente=amb)
    riga = await repo.oggetto(m["id"], A, 0)
    assert await SV.scrivi_ripiego(riga, _blocchi(b"ver"), 3, amb) == "peso"
    assert await SV.scrivi_ripiego(riga, _blocchi(b"vero!"), 4, amb) == "peso"  # più byte di quelli dichiarati
    assert await SV.scrivi_ripiego(riga, _blocchi(b"fals"), 4, amb) == "impronta"
    assert list(tmp_path.rglob("*")) == [p for p in tmp_path.rglob("*") if p.is_dir()]  # nessun file resta
    with pytest.raises(ErroreAC):
        await R.registra_caricamento(A, {"match": m["id"], "numero": 0, "sha256": h(b"vero")})


async def test_il_ripiego_tocca_il_disco_solo_in_un_thread(repo, s3, tmp_path, monkeypatch):
    """#150: aprire, chiudere, spostare e cancellare il file non fermano il ciclo degli eventi (disco lento = bot fermo)."""
    amb = {"AC_RIPIEGO_MB": "5", "AC_RIPIEGO_DIR": str(tmp_path)}
    t, m = await _richiesta(repo, [b"vero"])
    await SV.destinazioni(A, _chiedi(m, [b"vero"]), ambiente=amb)
    riga = await repo.oggetto(m["id"], A, 0)
    nomi = spia_to_thread(monkeypatch)
    assert await SV.scrivi_ripiego(riga, _blocchi(b"vero"), 4, amb) == "ok"
    assert {"mkdir", "open", "write", "close", "replace", "unlink"} <= set(nomi)
    assert SV.percorso_ripiego(t["id"], m["id"], A, 0, amb).read_bytes() == b"vero"


def test_token_del_ripiego(monkeypatch):
    monkeypatch.setattr(SV, "_chiave_token", lambda: hashlib.sha256(b"k").digest())
    token = SV.crea_token({"a": "put", "m": 1, "u": 2, "n": 3}, ora=1000)
    assert SV.leggi_token(token, ora=1100)["m"] == 1
    assert SV.leggi_token(token, ora=1000 + 901) is None  # scaduto
    corpo, firma = token.split(".")
    assert SV.leggi_token(corpo + "." + "0" * 64, ora=1100) is None and SV.leggi_token(corpo + "x." + firma, ora=1100) is None
    for storto in ("", "a.b.c", None, 5, "x" * 700):
        assert SV.leggi_token(storto) is None


# ---------------------------------------------------------------- moderatori e fine della revisione
async def test_visione_solo_ai_moderatori_con_url_a_tempo(repo, s3):
    await _spazio(repo, s3)
    t, m = await _richiesta(repo, [b"a"])
    r = await SV.destinazioni(A, _chiedi(m, [b"a"]))
    await _carica(s3, r, 0, b"a")
    await R.registra_caricamento(A, {"match": m["id"], "numero": 0, "sha256": h(b"a")})
    for chi in (ESTRANEO, A, B):
        with pytest.raises(ErroreAC) as e:
            await SV.visione(BotFinto(), chi, m["id"], A)
        assert e.value.chiave == "ac_match_sconosciuto"
    voci = await SV.visione(BotFinto(), ORG, m["id"], A)
    assert len(voci) == 1 and "X-Amz-Expires=900" in voci[0]["url"] and "X-Amz-Signature=" in voci[0]["url"] and SEGRETO not in voci[0]["url"]
    assert voci[0]["url"].startswith(f"https://{HOST}/{BUCKET}/ac/")


async def test_cancellazione_solo_a_torneo_chiuso_e_finestra_finita(repo, s3, clean_db):
    await _spazio(repo, s3)
    t, m = await _richiesta(repo, [b"a"])
    r = await SV.destinazioni(A, _chiedi(m, [b"a"]))
    await _carica(s3, r, 0, b"a")
    assert await SV.pulisci_oggetti() == 0 and len(s3.oggetti) == 1  # torneo ancora aperto
    await S.imposta_stato(t["id"], G, "chiuso")
    assert (await repo.torneo(t["id"]))["chiuso_il"] is not None
    assert await SV.pulisci_oggetti() == 0 and len(s3.oggetti) == 1  # finestra di 30 giorni non finita
    await clean_db.execute("UPDATE tornei SET revisione_giorni = 1, chiuso_il = now() - interval '2 days' WHERE id = $1", t["id"])
    assert await SV.pulisci_oggetti() == 1 and s3.oggetti == {} and await repo.oggetto(m["id"], A, 0) is None


async def test_cancellazione_riprova_se_lo_spazio_non_risponde(repo, s3, clean_db):
    await _spazio(repo, s3)
    t, m = await _richiesta(repo, [b"a"])
    r = await SV.destinazioni(A, _chiedi(m, [b"a"]))
    await _carica(s3, r, 0, b"a")
    await S.imposta_stato(t["id"], G, "chiuso")
    await clean_db.execute("UPDATE tornei SET revisione_giorni = 1, chiuso_il = now() - interval '2 days' WHERE id = $1", t["id"])
    s3.giu = True
    assert await SV.pulisci_oggetti() == 0 and await repo.oggetto(m["id"], A, 0) is not None
    s3.giu = False
    assert await SV.pulisci_oggetti() == 1 and s3.oggetti == {}


async def test_lo_spazio_non_si_toglie_con_pezzi_ancora_dentro(repo, s3, clean_db):
    await _spazio(repo, s3)
    t, m = await _richiesta(repo, [b"a"])
    r = await SV.destinazioni(A, _chiedi(m, [b"a"]))
    assert await SV.togli_spazio(G) is True  # solo un posto firmato, niente caricato: si può
    await _spazio(repo, s3)
    r = await SV.destinazioni(A, _chiedi(m, [b"a"]))
    await _carica(s3, r, 0, b"a")
    await repo.segna_oggetto(m["id"], A, 0, "caricato", h(b"a"))
    with pytest.raises(ErroreAC) as e:
        await SV.togli_spazio(G)
    assert e.value.chiave == "ac_spazio_oggetti_presenti" and await repo.spazio(G) is not None
    await S.imposta_stato(t["id"], G, "chiuso")
    await clean_db.execute("UPDATE tornei SET revisione_giorni = 1, chiuso_il = now() - interval '2 days' WHERE id = $1", t["id"])
    assert await SV.pulisci_oggetti() == 1
    assert await SV.togli_spazio(G) is True


def test_scadenza_dell_url_firmato_non_supera_il_tetto():
    from core import s3_firma as F
    from datetime import datetime, timezone
    base = dict(metodo="GET", schema="https", host="s3.esempio.org", percorso="/b/k", chiave="AKIATEST", segreto="s" * 20, regione="auto",
                ora=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert f"X-Amz-Expires={F.SCADENZA_MASSIMA_S}" in F.url_firmato(**base, scadenza_s=10 ** 9)
    assert "X-Amz-Expires=1&" in F.url_firmato(**base, scadenza_s=-5)
