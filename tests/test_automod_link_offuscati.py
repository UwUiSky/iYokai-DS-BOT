"""
tests/test_automod_link_offuscati.py
====================================
B4: i filtri dei link leggono l'indirizzo come un browser e lo cercano ovunque nel messaggio.
"""

from types import SimpleNamespace as N

import pytest

from tests.support.area import area
am = area("cogs.automod.automod")
from core import controllo_link as cl
from core import phishing_logic as ph
from core.automod_advanced_logic import (
    AntiLinkConfig,
    AutomodAdvancedConfig,
    VIOLATION_ANTI_LINK,
    evaluate_message_violations,
    extract_domains,
    is_link_violation,
)
from core.url_host import estrai_host

SCRITTURE = [
    "https://grabify.link/x",
    "https://%67rabify.link/x",
    "https://grabify\u3002link/x",
    "https://grabify\uff0elink/x",
    "https://\uff47rabify.link/x",
    "https://grabify.link\\@youtube.com/x",
    "https://youtube.com@grabify.link/x",
    "https://gra\u00adbify.link/x",
    "https://grabify\u200b.link/x",
    "[ciao](https://grabify.link)",
    "<https://grabify.link>",
    "||https://grabify.link||",
    "**https://grabify.link**",
    "https:/\\grabify.link/x",
    "https:\\\\grabify.link",
    "https://GRABIFY.LINK./x",
]


@pytest.mark.parametrize("testo", SCRITTURE)
def test_lista_nera_e_bianca_vedono_il_sito_vero(testo):
    domini = extract_domains(testo)
    assert domini == ("grabify.link",)
    assert is_link_violation(domini, "blacklist", (), ("grabify.link",))
    assert is_link_violation(domini, "whitelist", ("youtube.com",), ())
    assert ph.e_sito_pericoloso(ph.domini_nel_testo(testo), ("ip_logger",))


def test_il_markdown_non_blocca_i_siti_permessi():
    assert not is_link_violation(extract_domains("[x](https://youtube.com)"), "whitelist", ("youtube.com",), ())


def test_estrai_host():
    assert estrai_host("https://user:pw@Esempio.IT:8080/a") == "esempio.it"
    assert estrai_host("https://m\u00fcnchen.de/") == "xn--mnchen-3ya.de"
    assert estrai_host("sito.com/pagina") == "sito.com"
    assert estrai_host("https://") == ""
    assert estrai_host("") == ""


def test_la_marca_con_lettere_finte_resta_riconosciuta():
    assert ph.sembra_phishing(estrai_host("https://d\u0456scord.com/x"))


async def test_controllo_link_guarda_tutti_i_link_con_le_liste_locali():
    cl.svuota_cache()
    testo = " ".join(f"https://youtube.com/{i}" for i in range(8)) + " https://grabify.link/x"
    esito = await cl.primo_pericoloso(testo, anche_sospetti=True)
    assert esito is not None and esito.dominio == "grabify.link"


async def test_oltre_il_tetto_non_si_chiamano_i_servizi(monkeypatch):
    cl.svuota_cache()
    chiamati = []

    async def servizi(url, host, locale, k, richiesta):
        chiamati.append(host)
        return cl.Esito("sicuro", "", "", host), 60

    monkeypatch.setattr(cl, "_chiedi_ai_servizi", servizi)
    await cl.primo_pericoloso(" ".join(f"https://s{i}.example/x" for i in range(30)))
    assert len(chiamati) == cl.MAX_LINK_PER_MESSAGGIO


async def test_il_bot_toglie_anche_il_link_dopo_il_quinto(monkeypatch):
    cl.svuota_cache()
    monkeypatch.setattr(cl.liste, "cerca", lambda h: ("urlhaus", "malware") if h == "cattivo.example" else None)
    testo = " ".join(f"https://youtube.com/{i}" for i in range(6)) + " https://catti\u00advo.example/x"
    nuovo, tolti = await cl.togli_link_pericolosi(testo)
    assert tolti == 1 and "vo.example" not in nuovo


async def test_un_url_lunghissimo_non_scappa():
    cl.svuota_cache()
    esito = await cl.valuta("https://grabify.link/x?a=" + "b" * 3000, segui=None)
    assert esito.dominio == "grabify.link" and esito.livello != "sicuro"


def test_controllo_link_barra_rovesciata():
    assert cl.normalizza("https://cattivo.example\\@youtube.com/").raw_host == "cattivo.example"


def _msg(**k):
    base = dict(guild=N(id=1), author=N(id=2), channel=N(id=3), content="", embeds=[], attachments=[],
                stickers=[], mentions=[], role_mentions=[], mention_everyone=False, message_snapshots=[],
                poll=None, components=[])
    base.update(k)
    return N(**base)


def _embed(**k):
    base = dict(title=None, description=None, fields=[], url=None, author=N(name=None, url=None), footer=N(text=None))
    base.update(k)
    return N(**base)


NERO = "https://grabify.link/x"


@pytest.mark.parametrize("messaggio", [
    _msg(embeds=[_embed(url=NERO)]),
    _msg(embeds=[_embed(author=N(name="a", url=NERO))]),
    _msg(embeds=[_embed(footer=N(text=NERO))]),
    _msg(poll=N(question=NERO, answers=[])),
    _msg(poll=N(question="?", answers=[N(text=NERO)])),
    _msg(components=[N(children=[N(url=NERO, label="vai")])]),
    _msg(message_snapshots=[N(content=NERO, embeds=[], attachments=[], components=[])]),
    _msg(message_snapshots=[N(content="", embeds=[_embed(url=NERO)], attachments=[], components=[])]),
])
def test_il_link_si_trova_ovunque_anche_con_le_opzioni_spente(messaggio):
    config = AutomodAdvancedConfig(anti_link=AntiLinkConfig(mode="blacklist", blacklist=("grabify.link",)))
    segnali = am.build_message_signals(messaggio, config, conta_nel_tempo=False)
    assert VIOLATION_ANTI_LINK in evaluate_message_violations(segnali, config)
