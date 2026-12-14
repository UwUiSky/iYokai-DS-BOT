"""
tests/test_panel_tornei.py
==========================
Pagina «Tornei» del pannello (D167, D16): lo spazio S3 e le regole del torneo passano dalle stesse funzioni dei comandi; le credenziali non
tornano mai nella pagina; solo gli admin; CSRF obbligatorio.
"""

import pytest

from core import ac_spazio as Z
from core import iyokai_ac_servizio as S
from core import safe_http
from core.oauth_crypto import generate_key
from core.repositories.tornei_repo import tornei_repo
from tests.test_ac_spazio import BUCKET, CHIAVE, HOST, SEGRETO, S3Finto
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, ambiente, _come, _imposta  # noqa: F401
from tests.test_web_panel_server import _csrf

CAMPI = {"azione": "spazio", "endpoint": f"https://{HOST}", "regione": "auto", "bucket": BUCKET, "chiave": CHIAVE, "segreto": SEGRETO}


@pytest.fixture
def s3(monkeypatch):
    finto = S3Finto()
    monkeypatch.setattr(safe_http, "safe_richiesta_grezza", finto)

    async def risolve(url):
        return True

    monkeypatch.setattr(safe_http, "url_e_sicuro", risolve)
    chiave = generate_key()
    monkeypatch.setattr(Z, "_chiave_cifratura", lambda: chiave)
    return finto


async def test_salva_lo_spazio_dal_pannello_senza_rimostrare_i_segreti(ambiente, s3):
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}/tornei")
        r = await client.post(f"/server/{GUILD}/tornei", data={"csrf": csrf, **CAMPI}, allow_redirects=False)
        assert r.status == 302 and r.headers["Location"].endswith("?e=ok_spazio")
        riga = await tornei_repo.spazio(GUILD)
        assert riga["bucket"] == BUCKET and riga["provato_ok"] and SEGRETO not in riga["segreto_cifrato"]
        html = await (await client.get(f"/server/{GUILD}/tornei?e=ok_spazio")).text()
        assert HOST in html and SEGRETO not in html and CHIAVE not in html
        r = await client.post(f"/server/{GUILD}/tornei", data={"csrf": csrf, "azione": "togli"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_tolto") and await tornei_repo.spazio(GUILD) is None
    finally:
        await client.close()


async def test_indirizzo_pericoloso_o_prova_fallita_non_salvano(ambiente, s3):
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}/tornei")
        r = await client.post(f"/server/{GUILD}/tornei", data={"csrf": csrf, **CAMPI, "endpoint": "http://127.0.0.1"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_spazio_endpoint")
        s3.giu = True
        r = await client.post(f"/server/{GUILD}/tornei", data={"csrf": csrf, **CAMPI}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_spazio_prova_fallita") and await tornei_repo.spazio(GUILD) is None
        pagina = await (await client.get(f"/server/{GUILD}/tornei?e=chiave_inventata")).text()
        assert "chiave_inventata" not in pagina  # un codice che non è nostro non si mostra
    finally:
        await client.close()


async def test_regole_del_torneo_dal_pannello(ambiente):
    t = await S.crea_torneo(GUILD, ADMIN, "Coppa", "CS2")
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}/tornei")
        dati = {"csrf": csrf, "azione": "regole", "torneo": str(t["id"]), "microfono": "vietato", "revisione_giorni": "45"}
        r = await client.post(f"/server/{GUILD}/tornei", data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_regole")
        riga = await tornei_repo.torneo(t["id"])
        assert (riga["microfono"], riga["revisione_giorni"]) == ("vietato", 45)
        for storto in ({"microfono": "forse"}, {"revisione_giorni": "0"}, {"revisione_giorni": "abc"}, {"torneo": "x"}, {"torneo": "999999"}):
            r = await client.post(f"/server/{GUILD}/tornei", data={**dati, **storto}, allow_redirects=False)
            assert "ac_" in r.headers["Location"] and "ok_" not in r.headers["Location"]
        assert (await tornei_repo.torneo(t["id"]))["revisione_giorni"] == 45
    finally:
        await client.close()


async def test_documento_del_torneo_dal_pannello(ambiente):
    t = await S.crea_torneo(GUILD, ADMIN, "Coppa", "CS2")
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}/tornei")
        dati = {"csrf": csrf, "azione": "documento", "torneo": str(t["id"]), "tipo": "privacy", "testo": "Informativa del torneo."}
        r = await client.post(f"/server/{GUILD}/tornei", data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_documento")
        assert "Informativa del torneo." in str((await tornei_repo.torneo(t["id"]))["documenti"])
        for storto in ({"tipo": "boh"}, {"testo": ""}, {"testo": "x" * 1001}, {"torneo": "x"}):
            r = await client.post(f"/server/{GUILD}/tornei", data={**dati, **storto}, allow_redirects=False)
            assert "ok_" not in r.headers["Location"]
    finally:
        await client.close()


async def test_solo_admin_e_con_csrf(ambiente, s3):
    await _imposta(ambiente, "lettura", [7001])
    client = await _come(ambiente, LETTORE)
    try:
        assert (await client.get(f"/server/{GUILD}/tornei")).status == 403
        r = await client.post(f"/server/{GUILD}/tornei", data=CAMPI, allow_redirects=False)
        assert r.status == 403 and await tornei_repo.spazio(GUILD) is None
    finally:
        await client.close()
    admin = await _come(ambiente, ADMIN)
    try:
        r = await admin.post(f"/server/{GUILD}/tornei", data=CAMPI, allow_redirects=False)  # senza CSRF
        assert r.status == 403 and await tornei_repo.spazio(GUILD) is None
    finally:
        await admin.close()


async def test_varianti_del_torneo_dal_pannello_con_le_stesse_funzioni_dei_comandi(ambiente):
    t = await S.crea_torneo(GUILD, ADMIN, "Coppa", "CS2")
    sha = "ab" * 32
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}/tornei")
        dati = {"csrf": csrf, "azione": "variante_aggiungi", "torneo": str(t["id"]), "impronta": sha.upper(), "ore": "48"}
        r = await client.post(f"/server/{GUILD}/tornei", data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_variante")
        assert [v["sha256"] for v in await tornei_repo.varianti_torneo(t["id"])] == [sha]
        html = await (await client.get(f"/server/{GUILD}/tornei?e=ok_variante")).text()
        assert sha in html and "ac_variante" not in html
        for storto in ({"impronta": "xyz"}, {"ore": "0"}, {"ore": "abc"}, {"ore": "99999"}, {"torneo": "x"}, {"torneo": "999999"}):
            r = await client.post(f"/server/{GUILD}/tornei", data={**dati, **storto}, allow_redirects=False)
            assert "ok_" not in r.headers["Location"] and "?e=" in r.headers["Location"]
            pagina = await (await client.get(r.headers["Location"])).text()
            assert "{max}" not in pagina and "{min}" not in pagina
        assert len(await tornei_repo.varianti_torneo(t["id"])) == 1
        r = await client.post(f"/server/{GUILD}/tornei", data={**dati, "azione": "variante_togli"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_variante_tolta") and await tornei_repo.varianti_torneo(t["id"]) == []
        r = await client.post(f"/server/{GUILD}/tornei", data={**dati, "azione": "variante_togli"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_variante_inesistente")
    finally:
        await client.close()


async def test_le_varianti_hanno_un_tetto_anche_dal_pannello(ambiente):
    t = await S.crea_torneo(GUILD, ADMIN, "Coppa", "CS2")
    for i in range(12):
        await S.aggiungi_variante(t["id"], GUILD, f"{i:064x}", 24)
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}/tornei")
        r = await client.post(f"/server/{GUILD}/tornei", data={"csrf": csrf, "azione": "variante_aggiungi", "torneo": str(t["id"]), "impronta": "ff" * 32},
                              allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_troppe_varianti")
        pagina = await (await client.get(r.headers["Location"])).text()
        assert "{max}" not in pagina and len(await tornei_repo.varianti_torneo(t["id"])) == 12
    finally:
        await client.close()


async def test_il_canale_dello_staff_passa_dalla_stessa_funzione_del_comando(ambiente):
    from tests.support.discord_fakes import fake_text_channel

    ambiente.guild.text_channels = [fake_text_channel(777, "staff-tornei")]
    t = await S.crea_torneo(GUILD, ADMIN, "Coppa", "CS2")
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}/tornei")
        dati = {"csrf": csrf, "azione": "staff", "torneo": str(t["id"])}
        r = await client.post(f"/server/{GUILD}/tornei", data={**dati, "canale": "777"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_staff")
        assert (await tornei_repo.tornei_server(GUILD))[0]["canale_staff_id"] == 777
        pagina = await (await client.get(r.headers["Location"])).text()
        assert "#staff-tornei" in pagina and "selected" in pagina
        for storto in ({"canale": "888"}, {"canale": "x"}, {"canale": "9" * 40}):  # non di questo server o non un numero
            r = await client.post(f"/server/{GUILD}/tornei", data={**dati, **storto}, allow_redirects=False)
            assert r.headers["Location"].endswith("?e=impval_canale_ruolo")
        r = await client.post(f"/server/{GUILD}/tornei", data={**dati, "torneo": "999999", "canale": "777"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_torneo_sconosciuto")
        assert (await tornei_repo.tornei_server(GUILD))[0]["canale_staff_id"] == 777
        r = await client.post(f"/server/{GUILD}/tornei", data={**dati, "canale": ""}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_staff_tolto")
        assert (await tornei_repo.tornei_server(GUILD))[0]["canale_staff_id"] is None
        senza = await client.post(f"/server/{GUILD}/tornei", data={k: v for k, v in dati.items() if k != "csrf"}, allow_redirects=False)
        assert senza.status in (400, 403)
    finally:
        await client.close()


async def test_orari_del_torneo_dal_pannello(ambiente):
    """Inizio, fine e AC passano da `imposta_orari`, la stessa funzione del comando (D16, D197)."""
    from datetime import datetime, timedelta, timezone
    t = await S.crea_torneo(GUILD, ADMIN, "Coppa", "CS2")
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}/tornei")
        inizio = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
        dati = {"csrf": csrf, "azione": "orari", "torneo": str(t["id"]), "inizio": inizio, "fine": "", "anticheat": "si"}
        r = await client.post(f"/server/{GUILD}/tornei", data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_orari")
        riga = await tornei_repo.torneo(t["id"])
        assert riga["ac_richiesto"] is True and riga["inizio_previsto"] is not None
        pagina = await (await client.get(f"/server/{GUILD}/tornei")).text()
        assert inizio in pagina
        for storto, atteso in (({"inizio": "domani"}, "ac_orario_non_valido"), ({"fine": "2020-01-01 10:00"}, "ac_orario_non_valido"),
                               ({"anticheat": "forse"}, "ac_regola_non_valida"), ({"inizio": "-"}, "ac_orario_inizio_mancante"),
                               ({"torneo": "x"}, "ac_torneo_sconosciuto"), ({"inizio": "x" * 41}, "ac_regola_non_valida")):
            r = await client.post(f"/server/{GUILD}/tornei", data={**dati, **storto}, allow_redirects=False)
            assert r.headers["Location"].endswith("?e=" + atteso), (storto, r.headers["Location"])
    finally:
        await client.close()


async def test_piattaforme_regola_e_correzione_dal_pannello(ambiente):
    """Le stesse funzioni dei comandi (D16, D202): piattaforme ammesse, regola dei controlli, correzione a mano con storico."""
    t = await S.crea_torneo(GUILD, ADMIN, "Coppa", "CS2")
    await S.imposta_stato(t["id"], GUILD, "aperto")
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}/tornei")
        base = {"csrf": csrf, "torneo": str(t["id"])}
        r = await client.post(f"/server/{GUILD}/tornei", data={**base, "azione": "piattaforme", "piattaforma": ["pc", "xbox"]}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_piattaforme")
        assert list((await tornei_repo.torneo(t["id"]))["piattaforme_ammesse"]) == ["pc", "xbox"]
        r = await client.post(f"/server/{GUILD}/tornei", data={**base, "azione": "piattaforme", "piattaforma": ["ps5"]}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_piattaforma_non_valida")
        r = await client.post(f"/server/{GUILD}/tornei", data={**base, "azione": "piattaforme"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_piattaforma_non_valida")
        r = await client.post(f"/server/{GUILD}/tornei", data={**base, "azione": "regola", "regola": "Screen a fine partita"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_regola") and (await tornei_repo.torneo(t["id"]))["regola_controlli"] == "Screen a fine partita"
        r = await client.post(f"/server/{GUILD}/tornei", data={**base, "azione": "regola", "regola": "x" * 2001}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_regola_non_valida")
        r = await client.post(f"/server/{GUILD}/tornei", data={**base, "azione": "regola", "regola": ""}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_regola_tolta")
        await S.iscrivi(t["id"], GUILD, 123456789012345678, piattaforma="xbox")
        dati = {**base, "azione": "piattaforma", "utente": "123456789012345678", "piattaforma": "pc"}
        r = await client.post(f"/server/{GUILD}/tornei", data={**dati, "piattaforma": "ps5"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_piattaforma_non_valida")
        r = await client.post(f"/server/{GUILD}/tornei", data={**dati, "utente": "12"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_regola_non_valida")
        r = await client.post(f"/server/{GUILD}/tornei", data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_piattaforma_pc")
        assert await tornei_repo.piattaforma_di(t["id"], 123456789012345678) == "pc"
        assert [x["a"] for x in await tornei_repo._pool.fetch("SELECT da, a, staff_id FROM tornei_piattaforme_storico WHERE torneo_id = $1 ORDER BY id DESC", t["id"])] == ["pc"]
        pagina = await (await client.get(f"/server/{GUILD}/tornei")).text()
        assert "Xbox" in pagina and "piattaforme" in pagina
    finally:
        await client.close()


async def test_ammetti_dal_pannello_rifiuta_chi_non_e_nel_server(ambiente):
    """D201: «ammetti» accetta solo chi è membro del server (get_member o fetch_member)."""
    t = await S.crea_torneo(GUILD, ADMIN, "Coppa", "CS2")
    await tornei_repo.imposta_stato_torneo(t["id"], "aperto")
    estraneo = 123456789012345678
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, f"/server/{GUILD}/tornei")
        r = await client.post(f"/server/{GUILD}/tornei", data={"csrf": csrf, "azione": "ammetti", "torneo": str(t["id"]), "utente": str(estraneo)}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ac_ammissione_non_membro")
        assert not await tornei_repo.e_iscritto(t["id"], estraneo)
        pagina = await (await client.get(r.headers["Location"])).text()
        assert "ac_ammissione_non_membro" not in pagina
    finally:
        await client.close()
