"""
tests/test_ticket_archivio_drive.py
===================================
TKT-073 (#157): Google Drive come archivio dei transcript. Spento senza le chiavi di Google; stato monouso legato alla
sessione e al server; token solo cifrato (mai in chiaro nel database, mai nei log); «scollega» revoca e cancella; un rifiuto
di Google spegne l'archivio una volta sola; ogni altro errore non ferma la chiusura del ticket; limiti di file e byte.
Database vero, Google finto (`ClienteGoogle` sostituito).
"""

import json
import logging
from types import SimpleNamespace

import pytest

from core import data_registry, ticket_archivio_drive as drive, ticket_drive_logic as logica
from core.repositories.ticket_drive_repo import ticket_drive_repo as repo

GUILD = 9400
UTENTE = 77
SESSIONE = "a" * 64
CHIAVE = "A" * 43 + "="
SEGRETO_RINNOVO = "1//rinnovo-segretissimo-XYZ"
ACCESSO = "ya29.accesso-segretissimo"


def _cfg(**kw):
    base = dict(GOOGLE_CLIENT_ID="cid.apps", GOOGLE_CLIENT_SECRET="csecret-1234", TICKET_TRASCRIZIONI_KEY="", OAUTH_ENCRYPTION_KEY=CHIAVE,
                WEB_PANEL_PUBLIC_URL="https://pannello.example")
    base.update(kw)
    return SimpleNamespace(**base)


@pytest.fixture
async def pronto(clean_db, monkeypatch):
    monkeypatch.setattr(repo, "_pool_provider", lambda: clean_db)
    monkeypatch.setattr(drive, "config", _cfg())
    return clean_db


class Finto:
    """Google finto: registra le chiamate; si può far fallire ogni passo."""

    def __init__(self, rinnova=None, carica=None, cartella="cartella-1", token=None):
        self.chiamate: list[tuple] = []
        self._rinnova, self._carica, self._cartella = rinnova, carica, cartella
        self.token = token if token is not None else {"access_token": ACCESSO, "refresh_token": SEGRETO_RINNOVO}
        self.revocati: list[str] = []
        self.revoca_fallisce = False

    async def scambia_codice(self, codice):
        self.chiamate.append(("scambia", codice))
        return self.token

    async def rinnova(self, token):
        self.chiamate.append(("rinnova",))
        if self._rinnova:
            raise self._rinnova
        return ACCESSO

    async def crea_cartella(self, accesso):
        self.chiamate.append(("cartella",))
        self._cartella = self._cartella if isinstance(self._cartella, str) else "cartella-2"
        return self._cartella

    async def carica(self, accesso, cartella, nome, contenuto):
        self.chiamate.append(("carica", cartella, nome, len(contenuto)))
        errore = self._carica.pop(0) if isinstance(self._carica, list) and self._carica else (self._carica if not isinstance(self._carica, list) else None)
        if errore:
            raise errore

    async def revoca(self, token):
        self.revocati.append(token)
        if self.revoca_fallisce:
            raise drive.ErroreGoogle(500)


async def _ammesso_si(guild_id, user_id):
    return True


async def _collega(finto=None, guild=GUILD):
    segreto = await drive.crea_stato(guild, UTENTE, SESSIONE)
    return await drive.completa_collegamento(segreto, "codice-ok", SESSIONE, ammesso=_ammesso_si, cliente=finto or Finto())


# ------------------------------------------------------------------ logica pura
def test_il_token_e_legato_al_server_e_non_si_apre_con_altro():
    cifrato = logica.cifra(SEGRETO_RINNOVO, GUILD, CHIAVE)
    assert SEGRETO_RINNOVO not in cifrato
    assert logica.apri(cifrato, GUILD, CHIAVE) == SEGRETO_RINNOVO
    assert logica.apri(cifrato, GUILD + 1, CHIAVE) is None  # AAD di un altro server
    assert logica.apri(cifrato, GUILD, "B" * 43 + "=") is None  # chiave cambiata
    assert logica.apri("non-cifrato", GUILD, CHIAVE) is None


def test_nome_file_sicuro_e_corpo_multipart():
    assert logica.nome_file_sicuro("../../etc/passwd") == "_.._etc_passwd" or "/" not in logica.nome_file_sicuro("../../etc/passwd")
    assert logica.nome_file_sicuro("") == "transcript" and len(logica.nome_file_sicuro("a" * 500)) == 100
    corpo, tipo = logica.corpo_caricamento("ticket-0001.html", "cart", b"<p>ciao</p>")
    confine = tipo.split("boundary=")[1]
    assert corpo.count(f"--{confine}".encode()) == 3 and b"<p>ciao</p>" in corpo
    meta = json.loads(corpo.split(b"\r\n\r\n")[1].split(b"\r\n--")[0])
    assert meta == {"name": "ticket-0001.html", "parents": ["cart"]}


def test_tetti_di_file_e_di_byte():
    tanti = [(f"f{i}.txt", b"x") for i in range(30)]
    assert len(logica.scegli_file(tanti)) == logica.MAX_FILE_PER_TICKET
    enorme = [("grosso.zip", b"0" * (logica.MAX_BYTE_FILE + 1)), ("ok.txt", b"1")]
    assert [n for n, _ in logica.scegli_file(enorme)] == ["ok.txt"]
    tre = [(f"g{i}.zip", b"0" * (logica.MAX_BYTE_FILE - 10)) for i in range(3)]
    assert len(logica.scegli_file(tre)) == 2  # il terzo supera il totale


def test_ambito_minimo_e_indirizzi_fissi_di_google():
    assert logica.AMBITO == "https://www.googleapis.com/auth/drive.file"
    for url in (logica.URL_AUTORIZZA, logica.URL_TOKEN, logica.URL_REVOCA, logica.URL_FILE, logica.URL_CARICA):
        assert url.startswith("https://") and url.split("/")[2].endswith(("google.com", "googleapis.com"))


# ------------------------------------------------------------------ spento / chiavi
async def test_senza_chiavi_e_spento(pronto, monkeypatch):
    monkeypatch.setattr(drive, "config", _cfg(GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET=""))
    assert not drive.acceso()
    s = await drive.stato(GUILD)
    assert (s.disponibile, s.collegato, s.attivo) == (False, False, False)
    with pytest.raises(drive.DriveSpento):
        await drive.crea_stato(GUILD, UTENTE, SESSIONE)
    assert await drive.invia(GUILD, 1, [("a.txt", b"x")], Finto()) == 0


async def test_senza_chiave_di_cifratura_non_si_collega(pronto, monkeypatch):
    monkeypatch.setattr(drive, "config", _cfg(OAUTH_ENCRYPTION_KEY=""))
    assert drive.acceso() and not drive.cifratura_pronta()
    with pytest.raises(drive.CollegamentoFallito):
        await drive.crea_stato(GUILD, UTENTE, SESSIONE)
    assert await pronto.fetchval("SELECT count(*) FROM ticket_drive_stati") == 0


# ------------------------------------------------------------------ OAuth
async def test_url_di_collegamento_ha_ambito_minimo_e_stato(pronto):
    segreto = await drive.crea_stato(GUILD, UTENTE, SESSIONE)
    url = drive.url_collegamento(segreto)
    assert url.startswith(logica.URL_AUTORIZZA + "?")
    assert "scope=https%3A%2F%2Fwww.googleapis.com%2Fauth%2Fdrive.file" in url and "access_type=offline" in url
    assert "csecret-1234" not in url
    righe = await pronto.fetch("SELECT impronta FROM ticket_drive_stati")
    assert len(righe) == 1 and segreto not in righe[0]["impronta"]  # nel database solo l'impronta


async def test_lo_stato_vale_una_volta_e_solo_nella_stessa_sessione(pronto):
    segreto = await drive.crea_stato(GUILD, UTENTE, SESSIONE)
    finto = Finto()
    with pytest.raises(drive.CollegamentoFallito):
        await drive.completa_collegamento(segreto, "c", "b" * 64, ammesso=_ammesso_si, cliente=finto)  # altra sessione: si brucia
    with pytest.raises(drive.CollegamentoFallito):
        await drive.completa_collegamento(segreto, "c", SESSIONE, ammesso=_ammesso_si, cliente=finto)  # già bruciato
    assert finto.chiamate == [] and await repo.leggi(GUILD) is None


async def test_chi_non_e_piu_admin_non_collega(pronto):
    segreto = await drive.crea_stato(GUILD, UTENTE, SESSIONE)
    finto = Finto()

    async def no(guild_id, user_id):
        return False

    with pytest.raises(drive.CollegamentoFallito):
        await drive.completa_collegamento(segreto, "c", SESSIONE, ammesso=no, cliente=finto)
    assert finto.chiamate == [] and await repo.leggi(GUILD) is None  # nemmeno lo scambio del codice


async def test_il_collegamento_salva_solo_il_token_cifrato_e_la_cartella(pronto):
    assert await _collega() == (GUILD, UTENTE)
    riga = await pronto.fetchrow("SELECT * FROM ticket_drive WHERE guild_id=$1", GUILD)
    assert riga["cartella_id"] == "cartella-1" and riga["attiva"] and riga["collegata_da"] == UTENTE
    assert SEGRETO_RINNOVO not in json.dumps(dict(riga), default=str) and ACCESSO not in json.dumps(dict(riga), default=str)
    assert logica.apri(riga["cifrato"], GUILD, CHIAVE) == SEGRETO_RINNOVO
    s = await drive.stato(GUILD)
    assert (s.collegato, s.attivo) == (True, True)


async def test_senza_token_di_rinnovo_non_si_salva_niente(pronto):
    segreto = await drive.crea_stato(GUILD, UTENTE, SESSIONE)
    finto = Finto(token={"access_token": ACCESSO})
    with pytest.raises(drive.CollegamentoFallito) as e:
        await drive.completa_collegamento(segreto, "c", SESSIONE, ammesso=_ammesso_si, cliente=finto)
    assert e.value.guild_id == GUILD and await repo.leggi(GUILD) is None


async def test_google_che_rifiuta_il_codice_non_lascia_niente(pronto):
    class Rifiuta(Finto):
        async def scambia_codice(self, codice):
            raise drive.CollegamentoFallito("token 400")

    segreto = await drive.crea_stato(GUILD, UTENTE, SESSIONE)
    with pytest.raises(drive.CollegamentoFallito) as e:
        await drive.completa_collegamento(segreto, "c", SESSIONE, ammesso=_ammesso_si, cliente=Rifiuta())
    assert e.value.guild_id == GUILD and await repo.leggi(GUILD) is None


async def test_gli_stati_di_una_persona_hanno_un_tetto(pronto):
    for _ in range(12):
        await drive.crea_stato(GUILD, UTENTE, SESSIONE)
    assert await pronto.fetchval("SELECT count(*) FROM ticket_drive_stati") <= 5


async def test_annulla_collegamento_dice_il_server_solo_con_la_stessa_sessione(pronto):
    segreto = await drive.crea_stato(GUILD, UTENTE, SESSIONE)
    assert await drive.annulla_collegamento(segreto, "b" * 64) is None
    segreto = await drive.crea_stato(GUILD, UTENTE, SESSIONE)
    assert await drive.annulla_collegamento(segreto, SESSIONE) == GUILD


# ------------------------------------------------------------------ scollega
async def test_scollega_revoca_e_cancella(pronto):
    await _collega()
    finto = Finto()
    assert await drive.scollega(GUILD, finto) is True
    assert finto.revocati == [SEGRETO_RINNOVO] and await repo.leggi(GUILD) is None
    assert await drive.scollega(GUILD, finto) is False  # niente da scollegare


async def test_scollega_cancella_anche_se_la_revoca_fallisce(pronto):
    await _collega()
    finto = Finto()
    finto.revoca_fallisce = True
    assert await drive.scollega(GUILD, finto) is True
    assert await repo.leggi(GUILD) is None


# ------------------------------------------------------------------ caricamento
async def test_invia_carica_i_file_nella_cartella(pronto):
    await _collega()
    finto = Finto()
    assert await drive.invia(GUILD, 3, [("ticket-0003-transcript.html", b"<p>x</p>"), ("ticket-0003.txt", b"x")], finto) == 2
    assert [c for c in finto.chiamate if c[0] == "carica"] == [
        ("carica", "cartella-1", "ticket-0003-transcript.html", 8), ("carica", "cartella-1", "ticket-0003.txt", 1)]


async def test_non_collegato_o_spento_non_carica_niente(pronto):
    finto = Finto()
    assert await drive.invia(GUILD, 1, [("a.txt", b"x")], finto) == 0 and finto.chiamate == []
    await _collega()
    await repo.spegni(GUILD)
    assert await drive.invia(GUILD, 1, [("a.txt", b"x")], finto) == 0 and finto.chiamate == []


async def test_il_rifiuto_di_google_spegne_e_avvisa_una_volta_sola(pronto):
    await _collega()
    finto = Finto(rinnova=drive.RifiutoGoogle())
    with pytest.raises(drive.DriveRifiutato):
        await drive.invia(GUILD, 1, [("a.txt", b"x")], finto)
    assert (await drive.stato(GUILD)).attivo is False and (await drive.stato(GUILD)).collegato is True
    assert await drive.invia(GUILD, 2, [("a.txt", b"x")], finto) == 0  # spento: nessun secondo avviso


async def test_un_errore_qualunque_non_ferma_la_chiusura_e_non_scrive_segreti(pronto, caplog):
    await _collega()
    finto = Finto(rinnova=drive.ErroreGoogle(503))
    with caplog.at_level(logging.DEBUG):
        assert await drive.invia(GUILD, 4, [("a.txt", b"x")], finto) == 0
        finto2 = Finto(carica=drive.ErroreGoogle(500))
        assert await drive.invia(GUILD, 4, [("a.txt", b"x"), ("b.txt", b"y")], finto2) == 0
    testo = caplog.text
    for segreto in (SEGRETO_RINNOVO, ACCESSO, "csecret-1234", CHIAVE):
        assert segreto not in testo
    assert (await drive.stato(GUILD)).attivo is True  # un errore passeggero non spegne


async def test_cartella_cancellata_si_ricrea_una_volta(pronto):
    await _collega()
    finto = Finto(carica=[drive.ErroreGoogle(404)], cartella="cartella-nuova")
    assert await drive.invia(GUILD, 5, [("a.txt", b"x")], finto) == 1
    assert (await repo.leggi(GUILD)).cartella_id == "cartella-nuova"


async def test_i_tetti_valgono_anche_nel_caricamento(pronto):
    await _collega()
    finto = Finto()
    file_pronti = [(f"f{i}.txt", b"x") for i in range(25)] + [("grosso.zip", b"0" * (logica.MAX_BYTE_FILE + 1))]
    assert await drive.invia(GUILD, 6, file_pronti, finto) == logica.MAX_FILE_PER_TICKET


async def test_token_illeggibile_non_carica_e_non_solleva(pronto, monkeypatch):
    await _collega()
    monkeypatch.setattr(drive, "config", _cfg(OAUTH_ENCRYPTION_KEY="B" * 43 + "="))  # chiave del .env cambiata
    finto = Finto()
    assert await drive.invia(GUILD, 7, [("a.txt", b"x")], finto) == 0 and finto.chiamate == []


# ------------------------------------------------------------------ registro dati
def test_le_tabelle_sono_nel_registro_dati_e_non_si_esportano():
    nomi = {t.nome: t for t in data_registry.REGISTRO} if hasattr(data_registry, "REGISTRO") else {}
    if not nomi:
        pytest.skip("registro con altro nome: coperto da test_data_registry")
    for nome in ("ticket_drive", "ticket_drive_stati"):
        assert nome in nomi and nomi[nome].esporta is False


# ------------------------------------------------------------------ correzioni della caccia 6
async def test_la_risposta_a_pezzi_si_legge_tutta_e_oltre_il_tetto_e_un_errore(monkeypatch):
    import asyncio

    from aiohttp import web

    corpo = json.dumps({"access_token": "a" * 50, "refresh_token": "r" * 50}).encode()

    async def a_pezzi(request):
        r = web.StreamResponse(headers={"Content-Type": "application/json"})
        await r.prepare(request)
        await r.write(corpo[:20])
        await asyncio.sleep(0.1)
        await r.write(corpo[20:])
        await r.write_eof()
        return r

    app = web.Application()
    app.router.add_post("/t", a_pezzi)
    run = web.AppRunner(app)
    await run.setup()
    sito = web.TCPSite(run, "127.0.0.1", 0)
    await sito.start()
    porta = sito._server.sockets[0].getsockname()[1]
    try:
        stato, dati = await drive.ClienteGoogle()._chiedi("POST", f"http://127.0.0.1:{porta}/t", data={"x": "1"})
        assert stato == 200 and dati["refresh_token"] == "r" * 50
        monkeypatch.setattr(logica, "MAX_RISPOSTA", 30)
        with pytest.raises(drive.ErroreGoogle):
            await drive.ClienteGoogle()._chiedi("POST", f"http://127.0.0.1:{porta}/t", data={"x": "1"})
    finally:
        await run.cleanup()


async def test_un_nuovo_collegamento_revoca_il_vecchio_token(pronto, caplog):
    await _collega()
    nuovo = Finto(token={"access_token": ACCESSO, "refresh_token": "1//nuovo-token"})
    await _collega(nuovo)
    assert nuovo.revocati == [SEGRETO_RINNOVO]
    riga = await repo.leggi(GUILD)
    assert logica.apri(riga.cifrato, GUILD, CHIAVE) == "1//nuovo-token"


async def test_stesso_token_non_si_revoca_e_una_revoca_che_fallisce_non_blocca(pronto, caplog):
    await _collega()
    uguale = Finto()
    await _collega(uguale)
    assert uguale.revocati == []
    diverso = Finto(token={"access_token": ACCESSO, "refresh_token": "1//altro"})
    diverso.revoca_fallisce = True
    with caplog.at_level(logging.INFO):
        assert await _collega(diverso) == (GUILD, UTENTE)
    assert "ErroreGoogle" in caplog.text and SEGRETO_RINNOVO not in caplog.text and "1//altro" not in caplog.text
    assert logica.apri((await repo.leggi(GUILD)).cifrato, GUILD, CHIAVE) == "1//altro"
