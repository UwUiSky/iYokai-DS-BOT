"""
tests/test_hub_streamer_logic.py
================================
Hub degli streamer (D158, #108): parser con risposte finte, cache (24 ore al massimo), attesa dopo il 429,
consenso della sezione «iYokai», griglia.
"""

from core import hub_streamer_logic as h


def test_parse_twitch_dirette_con_spettatori_anteprima_id_inizio_categoria():
    payload = {"data": [
        {"id": "9", "user_login": "Ciao_X", "user_name": "CiaoX", "game_id": "5", "game_name": "Chess", "type": "live",
         "title": "Una  partita", "viewer_count": 42, "started_at": "2026-12-01T10:00:00Z", "language": "it",
         "thumbnail_url": "https://static-cdn.jtvnw.net/previews-ttv/live_user_x-{width}x{height}.jpg"},
        {"user_login": "vod", "type": "rerun"}, {"user_login": "cattivo!"}, "storto",
    ]}
    [d] = h.parse_twitch_dirette(payload)
    assert (d.canale, d.spettatori, d.id_diretta, d.categoria, d.iniziata) == ("ciao_x", 42, "9", "Chess", "2026-12-01T10:00:00Z")
    assert d.anteprima.endswith("440x248.jpg") and d.titolo == "Una partita"
    assert d.link == "https://www.twitch.tv/ciao_x"


def test_anteprima_di_altri_siti_o_http_si_scarta():
    assert h.anteprima_valida("http://static-cdn.jtvnw.net/a.jpg") == ""
    assert h.anteprima_valida("https://evil.example/a.jpg") == ""
    assert h.anteprima_valida("https://images.kick.com/a.webp") != ""


def test_parse_kick_dirette_e_ordine():
    payload = {"data": [
        {"slug": "a", "stream_title": "T", "viewer_count": 5, "started_at": "x", "channel_id": 7,
         "category": {"id": 3, "name": "Just"}, "thumbnail": "https://images.kick.com/t.jpg"},
        {"slug": "b", "viewer_count": 50}, {"slug": "BAD SLUG"},
    ]}
    out = h.ordina(h.parse_kick_dirette(payload))
    assert [d.canale for d in out] == ["b", "a"]
    assert out[1].categoria == "Just" and out[1].id_diretta == "7"
    assert out[0].link == "https://kick.com/b"


def test_categorie_e_ricerca():
    assert h.parse_twitch_categorie({"data": [{"id": "1", "name": "G", "box_art_url": "https://static-cdn.jtvnw.net/{width}x{height}.jpg"}, {"id": "2"}]})[0].nome == "G"
    assert h.parse_kick_categorie({"data": [{"id": 4, "name": "K"}]})[0].id == "4"
    r = h.parse_twitch_ricerca({"data": [{"broadcaster_login": "zed", "display_name": "Zed", "is_live": False, "title": "vecchio"}]})
    assert r[0].titolo == "" and r[0].spettatori == 0
    assert h.testo_ricerca_valido("ab") is None and h.testo_ricerca_valido("a" * 51) is None and h.testo_ricerca_valido(" abc ") == "abc"


def test_attesa_429():
    assert h.attesa_dopo_429({"Ratelimit-Reset": "1100"}, 1000.0) == 100.0
    assert h.attesa_dopo_429({"Retry-After": "30"}) == 30.0
    assert h.attesa_dopo_429({}) == h.ATTESA_429_MIN
    assert h.attesa_dopo_429({"Retry-After": "99999"}) == h.ATTESA_429_MAX
    assert h.attesa_dopo_429({"Retry-After": "boh"}) == h.ATTESA_429_MIN


def test_cache_mai_oltre_24_ore_e_scade():
    t = [0.0]
    c = h.CacheHub(ora=lambda: t[0], capienza=2)
    c.metti(("a",), 1, 10 * 24 * 3600)
    t[0] = 24 * 3600 - 1
    assert c.prendi(("a",)) == 1
    t[0] = 24 * 3600
    assert c.prendi(("a",)) is None
    c.metti(("b",), 1, 5)
    c.metti(("c",), 2, 5)
    c.metti(("d",), 3, 5)
    assert len(c) == 2 and c.prendi(("b",)) is None


def test_sezione_iyokai_solo_con_consenso():
    collegati = [("twitch", "a", True), ("kick", "b", False)]
    seguiti = [("twitch", "a"), ("kick", "b"), ("twitch", "c")]
    assert h.sezione_iyokai(collegati, seguiti) == [("twitch", "a"), ("twitch", "c")]


def test_pagina_e_griglia():
    assert h.pagina(list(range(30)), 1) == (list(range(24)), True)
    assert h.pagina(list(range(30)), 2)[1] is False
    g = h.griglia_valida([("twitch", f"c{i}") for i in range(9)] + [("twitch", "c1"), ("x", "y")])
    assert len(g) == 6 and g[0] == ("twitch", "c0")
    assert h.griglia_valida([("kick", "A"), ("kick", "a")]) == [("kick", "a")]
