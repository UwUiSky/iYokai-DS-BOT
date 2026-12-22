"""
core/nsfw/nsfw_eta.py
=====================
Data di nascita dichiarata per usare il bot NSFW (D195, #94). Un solo punto per il sito e per il bot: controllo della
data, dichiarazione (una volta sola, mai cambiata dalla persona), esito del controllo di chi chiede, segnalazione di un
minorenne e, solo per lo staff iYokai, sblocco e correzione (sempre scritti nel registro con chi, quando e perché).
Funzioni coperte: SPEC §16.10 (NF-23, D195)
Il controllo usa anche l'esito della verifica con selfie (D204, core/verifica/verifica_eta.py) quando c'è.
Dipende da: core/repositories/nsfw_eta_repo.py, core/repositories/nsfw_eta_verifica_repo.py
"""

from __future__ import annotations

from datetime import date, datetime, timezone

from core.config import config
from core.i18n import t
from core.repositories.nsfw_eta_repo import nsfw_eta_repo
from core.repositories.nsfw_eta_verifica_repo import nsfw_eta_verifica_repo

ETA_MINIMA = 18
ETA_MASSIMA = 120
VERSIONE_TESTO = "2026-12-12"  # cambia quando cambia il testo della dichiarazione e dei termini
MOTIVO_MAX = 512
PERCORSO_PAGINA = "/nsfw-eta"

# esiti di `dichiara`
MAGGIORENNE = "maggiorenne"
MINORENNE = "minorenne"
GIA_DICHIARATA = "gia_dichiarata"
DATA_NON_VALIDA = "data_non_valida"
SENZA_CONFERMA = "senza_conferma"
# esiti di `stato_di`
OK = "ok"
MANCA = "manca"
BLOCCATO = "bloccato"


def anni_compiuti(nascita: date, oggi: date) -> int:
    return oggi.year - nascita.year - ((oggi.month, oggi.day) < (nascita.month, nascita.day))


def leggi_data(testo: object, oggi: date | None = None) -> date | None:
    """`AAAA-MM-GG` plausibile (non nel futuro, non oltre 120 anni fa), altrimenti `None`."""
    if not isinstance(testo, str):
        return None
    testo = testo.strip()
    if len(testo) != 10 or not testo.isascii() or testo[4] != "-" or testo[7] != "-":
        return None
    try:
        nascita = date.fromisoformat(testo)
    except ValueError:
        return None
    oggi = oggi or datetime.now(timezone.utc).date()
    if nascita > oggi or anni_compiuti(nascita, oggi) > ETA_MASSIMA:
        return None
    return nascita


def e_maggiorenne(nascita: date, oggi: date | None = None) -> bool:
    return anni_compiuti(nascita, oggi or datetime.now(timezone.utc).date()) >= ETA_MINIMA


def e_staff_iyokai(user_id: int) -> bool:
    return user_id == config.OWNER_ID


def indirizzo_pagina() -> str:
    """Il link alla pagina di dichiarazione (vuoto se l'indirizzo del pannello non è impostato)."""
    base = (config.WEB_PANEL_PUBLIC_URL or "").rstrip("/")
    return f"{base}{PERCORSO_PAGINA}" if base else ""




async def dichiara(user_id: int, data_testo: object, conferma: bool, oggi: datetime | None = None) -> str:
    """
    Registra la dichiarazione, una volta sola. Torna MAGGIORENNE, MINORENNE (bloccato subito, niente nuovi tentativi),
    GIA_DICHIARATA (la data non si cambia), DATA_NON_VALIDA o SENZA_CONFERMA. Una data non valida non consuma il tentativo.
    """
    if not conferma:
        return SENZA_CONFERMA
    adesso = oggi or datetime.now(timezone.utc)
    nascita = leggi_data(data_testo, adesso.date())
    if nascita is None:
        return DATA_NON_VALIDA
    esito = MAGGIORENNE if e_maggiorenne(nascita, adesso.date()) else MINORENNE
    riga = await nsfw_eta_repo.dichiara(user_id, nascita, adesso, VERSIONE_TESTO, esito)
    return GIA_DICHIARATA if riga is None else esito


async def stato_di(user_id: int) -> str:
    """
    Il risultato verificato col selfie vale più dell'età dichiarata (D204): un minore verificato è BLOCCATO, un maggiorenne
    verificato è OK. Un blocco dello staff resta sempre. Senza verifica vale la dichiarazione (OK solo se maggiorenne e non
    bloccata); con `NSFW_ETA_VERIFICA_RICHIESTA` e un fornitore attivo la dichiarazione da sola non basta (MANCA).
    """
    riga = await nsfw_eta_repo.per_utente(user_id)
    if riga is not None and riga["bloccato"]:
        return BLOCCATO
    verifica = await nsfw_eta_verifica_repo.verifica_di(user_id)
    if verifica is not None:
        return OK if verifica["esito"] == MAGGIORENNE else BLOCCATO
    if riga is not None and riga["esito"] != MAGGIORENNE:
        return BLOCCATO
    if getattr(config, "NSFW_ETA_VERIFICA_RICHIESTA", False):
        from core import verifica_eta

        if verifica_eta.e_attiva():
            return MANCA
    return MANCA if riga is None else OK


async def segnala_minorenne(user_id: int, da: int, guild_id: int | None, motivo: str) -> None:
    """Blocco subito nel bot NSFW. Lo sblocco lo fa solo lo staff iYokai."""
    await nsfw_eta_repo.blocca(user_id, da, guild_id, " ".join(motivo.split())[:MOTIVO_MAX] or "segnalato come minorenne")


async def sblocca(user_id: int, staff_id: int, motivo: str) -> str | None:
    """Solo staff iYokai. Torna l'esito del repository, `None` se `staff_id` non è staff o manca il motivo."""
    motivo = " ".join(motivo.split())[:MOTIVO_MAX]
    if not e_staff_iyokai(staff_id) or not motivo:
        return None
    riga = await nsfw_eta_repo.per_utente(user_id)
    maggiore = bool(riga and riga["data_nascita"] and e_maggiorenne(riga["data_nascita"]))
    esito = await nsfw_eta_repo.sblocca(user_id, staff_id, motivo, maggiore)
    if esito in ("sbloccato", "tolta"):
        await nsfw_eta_verifica_repo.togli(user_id)  # un minore verificato si sblocca solo con la prova dello staff
    return esito


async def correggi(user_id: int, nuova_data: object, staff_id: int, motivo: str) -> str | None:
    """Solo staff iYokai, su richiesta con prova. Torna MAGGIORENNE/MINORENNE, `None` se rifiutata o la persona non ha riga."""
    motivo = " ".join(motivo.split())[:MOTIVO_MAX]
    nascita = leggi_data(nuova_data)
    if not e_staff_iyokai(staff_id) or not motivo or nascita is None:
        return None
    esito = MAGGIORENNE if e_maggiorenne(nascita) else MINORENNE
    if not await nsfw_eta_repo.correggi(user_id, nascita, esito, staff_id, motivo):
        return None
    await nsfw_eta_verifica_repo.togli(user_id)
    return esito


def testo_rifiuto(stato: str, lingua: str) -> str:
    """Il testo effimero per chi non può usare il bot NSFW: il link alla pagina (manca) o il blocco (nessun link, niente nuovi tentativi)."""
    if stato == BLOCCATO:
        return t("nsfw_eta_bloccata", lingua)
    link = indirizzo_pagina()
    return t("nsfw_eta_manca", lingua, link=link) if link else t("nsfw_eta_manca_senza_link", lingua)


async def scheda_di(user_id: int):
    """La riga di una persona per lo staff (`None` se non ha dichiarato). Chi legge non mostra la data di nascita."""
    return await nsfw_eta_repo.per_utente(user_id)
