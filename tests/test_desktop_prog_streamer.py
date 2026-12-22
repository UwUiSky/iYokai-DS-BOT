"""
tests/test_desktop_prog_streamer.py
===================================
Blocco DK2 (#108), lato programma: le rotte `/api/desktop/streamer…` nel servizio e nella libreria, la pagina del
pannello da aprire (solo https, stesso sito del servizio, mai file:// né localhost), la griglia (al massimo 6), le
anteprime (nessun codice del dispositivo verso altri siti), il limite di una ricerca ogni 2 secondi e il riconoscimento
del canale in un avviso `streamer`. Senza Qt: stanno nella libreria.
"""

import json
import urllib.error
import urllib.parse
import urllib.request
from io import BytesIO

import pytest

from desktop.iyokai_desktop import libreria, notifiche, servizio
from desktop.iyokai_desktop.impostazioni import Impostazioni
from desktop.iyokai_desktop.servizio import ErroreServizio, Servizio, scarica_anteprima


class Risposta:
    def __init__(self, dati, stato=200):
        self._corpo = json.dumps(dati).encode() if not isinstance(dati, bytes) else dati
        self.stato, self.headers = stato, {}

    def read(self, n=-1):
        return self._corpo[:n] if n >= 0 else self._corpo

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Rete:
    """Registra le richieste e risponde con quanto serve."""

    def __init__(self, risposte=None):
        self.richieste, self.risposte = [], risposte or {}

    def __call__(self, richiesta, tempo):
        self.richieste.append(richiesta)
        percorso = urllib.parse.urlsplit(richiesta.full_url).path
        dato = self.risposte.get(percorso, {})
        if isinstance(dato, tuple):  # (stato, corpo) = errore del servizio
            stato, corpo = dato
            raise urllib.error.HTTPError(richiesta.full_url, stato, "x", {}, BytesIO(json.dumps(corpo).encode()))
        return Risposta(dato)


def _servizio(rete):
    return Servizio("https://p.example", "dsk_prova", apri=rete)


def _query(richiesta):
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(richiesta.full_url).query))


# ------------------------------------------------------------ servizio
def test_elenco_manda_piattaforma_categoria_e_pagina():
    rete = Rete({"/api/desktop/streamer": {"piattaforma": "kick", "dirette": [], "altre": False, "pagina": 2}})
    assert _servizio(rete).streamer("kick", "123", 2)["pagina"] == 2
    r = rete.richieste[0]
    assert _query(r) == {"piattaforma": "kick", "categoria": "123", "pagina": "2"} and r.get_header("Authorization") == "Bearer dsk_prova"


def test_categorie_ricerca_e_guarda():
    rete = Rete({
        "/api/desktop/streamer/categorie": {"categorie": [{"id": "1", "nome": "Giochi"}]},
        "/api/desktop/streamer/cerca": {"risultati": [{"canale": "uno"}]},
        "/api/desktop/streamer/guarda": {"pagina": "https://p.example/hub/guarda/twitch/uno", "apri": "https://www.twitch.tv/uno"},
    })
    s = _servizio(rete)
    assert s.streamer_categorie("twitch")[0]["nome"] == "Giochi"
    assert s.streamer_cerca("uno")[0]["canale"] == "uno" and _query(rete.richieste[1]) == {"q": "uno"}
    assert s.streamer_guarda("twitch", "uno")["apri"].startswith("https://www.twitch.tv/")


def test_preferiti_leggi_aggiungi_togli():
    rete = Rete({"/api/desktop/streamer/preferiti": {"preferiti": [{"piattaforma": "twitch", "canale": "uno"}], "esito": "ok"}})
    s = _servizio(rete)
    assert s.streamer_preferiti()[0]["canale"] == "uno"
    assert s.streamer_aggiungi_preferito("twitch", "uno") == "ok"
    s.streamer_togli_preferito("twitch", "uno")
    assert [r.get_method() for r in rete.richieste] == ["GET", "POST", "DELETE"]
    assert json.loads(rete.richieste[1].data) == {"piattaforma": "twitch", "canale": "uno"}


def test_i_motivi_del_servizio_arrivano_come_codice():
    rete = Rete({"/api/desktop/streamer/preferiti": (409, {"errore": "preferiti_pieni"}), "/api/desktop/streamer": (503, {"errore": "piattaforma_non_disponibile"})})
    s = _servizio(rete)
    with pytest.raises(ErroreServizio) as e:
        s.streamer_aggiungi_preferito("twitch", "uno")
    assert e.value.codice == "preferiti_pieni"
    with pytest.raises(ErroreServizio) as e:
        s.streamer("twitch")
    assert e.value.codice == "piattaforma_non_disponibile" and e.value.stato == 503


# ------------------------------------------------------------ anteprime: mai il codice del dispositivo
def test_anteprima_solo_https_dei_siti_delle_piattaforme_e_senza_codice():
    visti = []

    def apri(richiesta, tempo):
        visti.append(richiesta)
        return Risposta(b"\x89PNG-dati")

    assert scarica_anteprima("https://static-cdn.jtvnw.net/previews/x-320x180.jpg", apri=apri) == b"\x89PNG-dati"
    assert "Authorization" not in {k.title() for k in visti[0].headers}
    for storto in ("http://static-cdn.jtvnw.net/x.jpg", "https://evil.example/x.jpg", "file:///etc/passwd", "https://jtvnw.net.evil.example/x.jpg", ""):
        with pytest.raises(ErroreServizio):
            scarica_anteprima(storto, apri=apri)
    assert len(visti) == 1


def test_anteprima_troppo_grande_si_rifiuta():
    with pytest.raises(ErroreServizio) as e:
        scarica_anteprima("https://static-cdn.jtvnw.net/x.jpg", apri=lambda r, t: Risposta(b"0" * (servizio.MAX_ANTEPRIMA + 10)))
    assert e.value.codice == "risposta_troppo_grande"


# ------------------------------------------------------------ pagina del pannello
BASE = "https://p.example"


@pytest.mark.parametrize("url", [
    "https://p.example/hub/guarda/twitch/uno", "https://p.example/hub/guarda/kick/uno-2", "https://p.example/hub/griglia?c=twitch:uno",
])
def test_pagine_del_pannello_valide(url):
    assert libreria.pagina_del_pannello(BASE, url) == url


@pytest.mark.parametrize("url", [
    "file:///C:/pagina.html", "http://p.example/hub/guarda/twitch/uno", "https://altro.example/hub/guarda/twitch/uno",
    "https://p.example/admin", "https://p.example/hub/guarda/../x", "https://localhost/hub/guarda/twitch/uno", "https://utente@p.example/hub/guarda/twitch/uno", "",
    "https://p.example:8443/hub/guarda/twitch/uno",
])
def test_pagine_non_valide_si_rifiutano(url):
    with pytest.raises(ErroreServizio) as e:
        libreria.pagina_del_pannello(BASE, url)
    assert e.value.codice == "indirizzo_pannello_non_valido"


def test_pannello_in_http_su_localhost_non_apre_il_lettore():
    """Il lettore Twitch vuole un https vero: con un servizio locale in http non si apre (il lettore non partirebbe)."""
    with pytest.raises(ErroreServizio):
        libreria.pagina_del_pannello("http://localhost:8080", "http://localhost:8080/hub/guarda/twitch/uno")


def test_url_della_griglia_e_al_massimo_6_canali_senza_doppioni():
    url = libreria.url_griglia(BASE, [("twitch", "uno"), ("kick", "due"), ("twitch", "uno")])
    assert url == "https://p.example/hub/griglia?c=twitch%3Auno&c=kick%3Adue"
    assert libreria.pagina_del_pannello(BASE, url) == url
    sei = [("twitch", f"c{i}") for i in range(6)]
    assert url.count("c=") == 2 and libreria.url_griglia(BASE, sei).count("c=") == 6
    with pytest.raises(ErroreServizio) as e:
        libreria.url_griglia(BASE, sei + [("kick", "sette")])
    assert e.value.codice == "griglia_piena"
    with pytest.raises(ErroreServizio):
        libreria.url_griglia(BASE, [])
    with pytest.raises(ErroreServizio):
        libreria.url_griglia(BASE, [("youtube", "uno")])


# ------------------------------------------------------------ libreria
def _programma(tmp_path, rete):
    imp = Impostazioni(tmp_path, None)
    imp.imposta_servizio(BASE)
    imp.salva_codice("dsk_prova")
    return libreria.Programma(imp, lambda base, codice: Servizio(base, codice, apri=rete))


def test_guarda_restituisce_solo_pagine_del_pannello(tmp_path):
    rete = Rete({"/api/desktop/streamer/guarda": {"piattaforma": "twitch", "canale": "uno", "pagina": "https://p.example/hub/guarda/twitch/uno", "apri": "https://www.twitch.tv/uno"}})
    d = _programma(tmp_path, rete).streamer_guarda("twitch", "uno")
    assert d["pagina"] == "https://p.example/hub/guarda/twitch/uno" and d["apri"] == "https://www.twitch.tv/uno"
    rete.risposte["/api/desktop/streamer/guarda"]["pagina"] = "https://player.twitch.tv/?channel=uno&parent=x"
    with pytest.raises(ErroreServizio):
        _programma(tmp_path, rete).streamer_guarda("twitch", "uno")


def test_la_ricerca_si_controlla_prima_di_chiamare(tmp_path):
    rete = Rete({"/api/desktop/streamer/cerca": {"risultati": []}})
    p = _programma(tmp_path, rete)
    for corto in ("", "  ", "ab", "x" * 51):
        with pytest.raises(ErroreServizio) as e:
            p.streamer_cerca(corto)
        assert e.value.codice == "ricerca_non_valida"
    assert rete.richieste == []
    assert p.streamer_cerca("  tre  ") == [] and _query(rete.richieste[0]) == {"q": "tre"}


def test_apri_solo_link_delle_piattaforme(tmp_path):
    aperti = []
    registra = lambda u: aperti.append(u) or True  # noqa: E731
    for ok in ("https://www.twitch.tv/uno", "https://twitch.tv/uno", "https://kick.com/uno", "https://www.kick.com/uno"):
        assert libreria.link_piattaforma_valido(ok) == ok
    for no in ("http://www.twitch.tv/uno", "https://twitch.tv.evil.example/uno", "https://evil.example/", "file:///x", "javascript:alert(1)", None, ""):
        assert libreria.link_piattaforma_valido(no) is None
    p = _programma(tmp_path, Rete())
    assert p.apri_link_piattaforma("https://kick.com/uno", apri=registra) and aperti == ["https://kick.com/uno"]
    assert not p.apri_link_piattaforma("https://evil.example/", apri=registra) and len(aperti) == 1


def test_apri_pagina_nel_browser_solo_se_valida(tmp_path):
    aperti = []
    registra = lambda u: aperti.append(u) or True  # noqa: E731
    p = _programma(tmp_path, Rete())
    assert p.apri_pagina_nel_browser("https://p.example/hub/griglia?c=twitch%3Auno", apri=registra)
    with pytest.raises(ErroreServizio):
        p.apri_pagina_nel_browser("file:///C:/x.html", apri=registra)
    assert aperti == ["https://p.example/hub/griglia?c=twitch%3Auno"]


def test_anteprime_in_cache_e_con_tetto(tmp_path):
    chiamate = []

    def scarica(url):
        chiamate.append(url)
        return b"dati"

    p = _programma(tmp_path, Rete())
    p._scarica_anteprima = scarica
    for _ in range(3):
        assert p.anteprima("https://static-cdn.jtvnw.net/a.jpg") == b"dati"
    assert chiamate == ["https://static-cdn.jtvnw.net/a.jpg"]
    for i in range(libreria.MAX_ANTEPRIME_IN_CACHE + 20):
        p.anteprima(f"https://static-cdn.jtvnw.net/{i}.jpg")
    assert len(p._anteprime) <= libreria.MAX_ANTEPRIME_IN_CACHE


# ------------------------------------------------------------ una ricerca ogni 2 secondi
def test_il_limite_di_ricerca_dice_quanto_manca():
    t = [100.0]
    limite = libreria.LimiteRicerca(ora=lambda: t[0])
    assert limite.manca() == 0
    limite.segna()
    assert 1.9 < limite.manca() <= 2.0
    t[0] += 1.5
    assert 0.4 < limite.manca() < 0.6
    t[0] += 1.0
    assert limite.manca() == 0


# ------------------------------------------------------------ avvisi «streamer»
TESTO = "uno è in diretta su Twitch · Giochi: https://www.twitch.tv/uno"


def test_il_canale_si_riconosce_nel_testo_dell_avviso():
    assert notifiche.canale_dall_avviso({"tipo": "streamer", "testo": TESTO}) == ("twitch", "uno")
    assert notifiche.canale_dall_avviso({"tipo": "streamer", "testo": "due è in diretta su Kick: https://kick.com/due-2"}) == ("kick", "due-2")
    for no in ({"tipo": "menzione", "testo": TESTO}, {"tipo": "streamer", "testo": "https://evil.example/uno"}, {"tipo": "streamer", "testo": ""}, {"tipo": "streamer"}):
        assert notifiche.canale_dall_avviso(no) is None


def test_il_titolo_della_riga_di_comando_per_streamer():
    assert "uno" in notifiche.titolo_evento({"tipo": "streamer", "testo": TESTO}, "it")
    assert "uno" in notifiche.titolo_evento({"tipo": "streamer", "testo": TESTO}, "en-US")


def test_minuti_in_onda_e_link_del_canale():
    from datetime import datetime, timezone

    ora = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
    assert libreria.minuti_in_onda("2026-12-06T10:30:00Z", ora) == 90
    assert libreria.minuti_in_onda("2026-12-06T11:59:30+00:00", ora) == 0
    assert libreria.minuti_in_onda("2026-12-06T13:00:00Z", ora) == 0  # un orologio avanti non dà numeri negativi
    assert libreria.minuti_in_onda("", ora) is None and libreria.minuti_in_onda(None, ora) is None
    assert libreria.link_canale("twitch", "uno") == "https://www.twitch.tv/uno" and libreria.link_canale("kick", "due") == "https://kick.com/due"
    assert libreria.link_piattaforma_valido(libreria.link_canale("kick", "due"))
