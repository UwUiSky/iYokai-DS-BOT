"""
core/automod/automod_link_fonti.py
==================================
Dove un messaggio può nascondere un link oltre al testo: messaggi inoltrati, indirizzo, autore e piè di pagina
degli embed, sondaggi e bottoni. Valgono solo per i filtri dei link e si leggono sempre.
Funzioni coperte: SPEC §6 (filtri dei link)
"""

from __future__ import annotations

MAX_COMPONENTI = 200


def _testo(valore) -> str:
    return valore if isinstance(valore, str) else ""


def _elenco(valore) -> list:
    return list(valore) if isinstance(valore, (list, tuple)) else []


def _embed(embed) -> list[str]:
    autore, pie = getattr(embed, "author", None), getattr(embed, "footer", None)
    return [
        _testo(getattr(embed, "url", None)), _testo(getattr(autore, "url", None)),
        _testo(getattr(autore, "name", None)), _testo(getattr(pie, "text", None)),
    ]


def _sondaggio(sondaggio) -> list[str]:
    if sondaggio is None:
        return []
    risposte = _elenco(getattr(sondaggio, "answers", None))
    return [_testo(getattr(sondaggio, "question", None))] + [_testo(getattr(r, "text", None)) for r in risposte]


def _componenti(radici) -> list[str]:
    """Indirizzi e testi dei bottoni e dei blocchi di un messaggio (anche annidati)."""
    pezzi: list[str] = []
    da_vedere = _elenco(radici)
    visti = 0
    while da_vedere and visti < MAX_COMPONENTI:
        c = da_vedere.pop()
        visti += 1
        pezzi += [_testo(getattr(c, nome, None)) for nome in ("url", "label", "content")]
        da_vedere += _elenco(getattr(c, "children", None))
        accessorio = getattr(c, "accessory", None)
        if accessorio is not None:
            da_vedere.append(accessorio)
    return pezzi


def testo_dei_link(message) -> str:
    """Tutto ciò che, fuori dal testo scritto, può portare un link."""
    pezzi: list[str] = []
    inoltri = _elenco(getattr(message, "message_snapshots", None))
    for inoltro in inoltri:
        pezzi.append(_testo(getattr(inoltro, "content", None)))
    for sorgente in (message, *inoltri):
        for embed in _elenco(getattr(sorgente, "embeds", None)):
            pezzi += _embed(embed)
        pezzi += _componenti(getattr(sorgente, "components", None))
    pezzi += _sondaggio(getattr(message, "poll", None))
    return "\n".join(p for p in pezzi if p)
