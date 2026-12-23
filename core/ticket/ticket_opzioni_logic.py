"""
core/ticket/ticket_opzioni_logic.py
===================================
Regole pure delle opzioni dei pannelli dei ticket (catalogo #120): chi può aprire,
limiti, pausa, orari, nome del canale, testi con segnaposto, permessi dell'utente.
Niente oggetti Discord: il cog passa numeri e stringhe.
Funzioni coperte: SPEC §13.14–§13.20
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from core.i18n import ErroreTesto, t
from core.parole_scritte import GIORNI, e_parola, elenco, italiana, nella_lingua, pulisci, traduci_giorni

MAX_RUOLI_LISTA = 10
MAX_REGOLE_ACCESSO = 25
MAX_APERTI_PANNELLO = 500
MAX_PAUSA_SECONDI = 7 * 24 * 3600
MAX_TESTO = 1500  # testo scritto dall'admin; con i segnaposto sostituiti resta sotto 2000
MAX_NOME_CANALE = 100
MAX_LISTA_NERA = 500
MAX_REPERIBILI = 10
MAX_ORE_RICHIESTA_CHIUSURA = 168
MAX_CANALI_PER_CATEGORIA = 50
FUSO_PREDEFINITO = "Europe/Rome"

ESCLUSIVA = ("no", "scrivere", "vedere")

# TKT-041: permessi che il server può togliere all'utente dentro il suo ticket.
PERMESSI_UTENTE: dict[str, str] = {
    "allegati": "attach_files",
    "link": "embed_links",
    "reazioni": "add_reactions",
    "emoji": "use_external_emojis",
    "vocali": "send_voice_messages",
}


@dataclass(frozen=True)
class Opzioni:
    """Le opzioni di un pannello. I valori predefiniti valgono anche senza riga nel database."""

    panel_id: int = 0
    max_aperti: int | None = None
    ruoli_esenti: tuple[int, ...] = ()
    pausa_secondi: int = 0
    orari: str | None = None
    fuso: str = FUSO_PREDEFINITO
    fuori_orario_testo: str | None = None
    fuori_orario_apri: bool = False
    nome_modello: str | None = None
    categorie_riserva: tuple[int, ...] = ()
    ping_ruoli: tuple[int, ...] = ()
    ping_here: bool = False
    ping_cancella: bool = False
    fissa_primo: bool = False
    dm_apertura: str | None = None
    dm_chiusura: str | None = None
    permessi_negati: tuple[str, ...] = ()
    ruoli_osservatori: tuple[int, ...] = ()
    ruoli_durante: tuple[int, ...] = ()
    ruoli_staff: tuple[int, ...] = ()
    categoria_presi: int | None = None
    claim_esclusivo: str = "no"
    assegna_auto: bool = False
    testo_presa: str | None = None
    testo_rilascio: str | None = None
    conferma_chiusura: bool = False
    utente_chiude: bool = True
    transcript_dm: bool = True
    chiusura_due_passi: bool = False
    elimina_dopo_ore: int = 0
    categoria_chiusi: int | None = None
    prefisso_chiuso: str | None = None
    prefisso_preso: str | None = None
    solo_admin: bool = False
    transcript_formato: str = "entrambi"  # TKT-072 (D111): il file HTML c'è di base
    allegati_zip: bool = False
    attesa_categoria_id: int | None = None
    attesa_minuti: int = 0
    riserva_canali: int = 0
    tipo: str = "canale"
    canale_padre_id: int | None = None
    canale_avvisi_id: int | None = None


# ----------------------------------------------------------------------
# Liste di ruoli scritte dall'admin: "<@&1> <@&2>" o "1, 2"
# ----------------------------------------------------------------------
_ID = re.compile(r"\d{15,20}")


def leggi_ids(testo: str | None, massimo: int = MAX_RUOLI_LISTA) -> tuple[int, ...]:
    """Gli ID (o le menzioni) in un testo, senza doppioni. Testo vuoto o "nessuno" = lista vuota."""
    if not testo or testo.strip() in {"-", "0"} or e_parola(testo, "nessuno"):
        return ()
    trovati: dict[int, None] = {}
    for pezzo in _ID.findall(testo):
        trovati.setdefault(int(pezzo), None)
    if len(trovati) > massimo:
        raise ErroreTesto("ticket_opz_max_elementi", massimo=massimo)
    return tuple(trovati)


# ----------------------------------------------------------------------
# TKT-020 — chi può aprire: regole lette dall'alto
# ----------------------------------------------------------------------
def accesso_consentito(regole: list[tuple[int, bool]], ruoli_utente: set[int]) -> bool:
    """La prima regola che tocca un ruolo dell'utente decide; nessuna regola toccata = permesso."""
    for role_id, permetti in regole:
        if role_id in ruoli_utente:
            return permetti
    return True


# ----------------------------------------------------------------------
# TKT-022 — orari di apertura: "lun-ven 09:00-18:00; sab 10:00-12:30"
# ----------------------------------------------------------------------
_FASCIA = re.compile(r"^(\d{1,2}):(\d{2})-(\d{1,2}):(\d{2})$")


def _giorni(pezzo: str) -> list[int]:
    if "-" in pezzo:
        inizio, fine = (italiana("giorno", g) for g in pezzo.split("-", 1))
        if inizio not in GIORNI or fine not in GIORNI:
            raise ErroreTesto("ticket_opz_giorno_intervallo", pezzo=pezzo)
        a, b = GIORNI.index(inizio), GIORNI.index(fine)
        if a > b:
            raise ErroreTesto("ticket_opz_giorni_ordine", pezzo=pezzo)
        return list(range(a, b + 1))
    giorni = []
    for scritto in pezzo.split(","):
        g = italiana("giorno", scritto)
        if g not in GIORNI:
            raise ErroreTesto("ticket_opz_giorno_sconosciuto", giorno=scritto)
        giorni.append(GIORNI.index(g))
    return giorni


def leggi_orari(testo: str) -> dict[int, list[tuple[int, int]]]:
    """
    Le fasce per giorno (0 = lunedì), in minuti dalla mezzanotte. Ogni parte è
    "giorni fascia[, fascia]" e le parti si separano con ";". 24:00 vale come fine giornata.
    """
    orari: dict[int, list[tuple[int, int]]] = {}
    parti = [p.strip() for p in pulisci(testo).split(";") if p.strip()]
    if not parti:
        raise ErroreTesto("ticket_opz_orari_vuoti")
    for parte in parti:
        pezzi = parte.split()
        if len(pezzi) < 2:
            raise ErroreTesto("ticket_opz_orari_parte", parte=parte)
        giorni = _giorni(pezzi[0])
        for fascia in " ".join(pezzi[1:]).replace(" ", "").split(","):
            m = _FASCIA.match(fascia)
            if not m:
                raise ErroreTesto("ticket_opz_fascia_formato", fascia=fascia)
            h1, m1, h2, m2 = (int(x) for x in m.groups())
            inizio, fine = h1 * 60 + m1, h2 * 60 + m2
            if m1 > 59 or m2 > 59 or inizio >= 24 * 60 or fine > 24 * 60 or inizio >= fine:
                raise ErroreTesto("ticket_opz_fascia_ordine", fascia=fascia)
            for g in giorni:
                orari.setdefault(g, []).append((inizio, fine))
    return orari


def orari_da_salvare(testo: str) -> str:
    """Gli orari controllati e scritti con i giorni in italiano: nel database c'è una forma sola, qualunque lingua usi l'admin."""
    leggi_orari(testo)
    parti = []
    for parte in (p.split() for p in pulisci(testo).split(";") if p.strip()):
        giorni = re.sub(r"[^-,]+", lambda m: italiana("giorno", m.group()) or m.group(), parte[0])
        parti.append(" ".join([giorni, *parte[1:]]))
    return "; ".join(parti)


def fuso_valido(nome: str) -> ZoneInfo:
    try:
        return ZoneInfo(nome)
    except (ZoneInfoNotFoundError, ValueError):
        raise ErroreTesto("ticket_opz_fuso", nome=nome[:50]) from None


def in_orario(testo_orari: str | None, fuso: str, adesso_utc: datetime) -> bool:
    """Senza orari si apre sempre. Un orario salvato e poi non più leggibile non blocca nessuno."""
    if not testo_orari:
        return True
    try:
        orari = leggi_orari(testo_orari)
        locale = adesso_utc.astimezone(fuso_valido(fuso))
    except ValueError:
        return True
    minuti = locale.hour * 60 + locale.minute
    return any(a <= minuti < b for a, b in orari.get(locale.weekday(), []))


def orari_come_testo(testo_orari: str | None, fuso: str, lingua: str = "it") -> str:
    return f"{traduci_giorni(testo_orari, lingua)} ({fuso})" if testo_orari else t("ticket_opz_sempre", lingua)


# ----------------------------------------------------------------------
# TKT-019 — pausa tra un'apertura e l'altra
# ----------------------------------------------------------------------
def secondi_di_pausa(
    ultima_apertura: datetime | None, azzerata_at: datetime | None, pausa_secondi: int, adesso: datetime
) -> int:
    """Quanti secondi mancano prima di poter aprire di nuovo (0 = può aprire)."""
    if not pausa_secondi or ultima_apertura is None:
        return 0
    if azzerata_at is not None and azzerata_at >= ultima_apertura:
        return 0
    fine = ultima_apertura + timedelta(seconds=pausa_secondi)
    return max(0, int((fine - adesso).total_seconds() + 0.999))


def durata_leggibile(secondi: int, lingua: str = "it") -> str:
    if secondi < 60:
        return t("ticket_opz_durata_secondi", lingua, n=secondi)
    minuti = (secondi + 59) // 60
    if minuti < 120:
        return t("ticket_opz_durata_minuti", lingua, n=minuti)
    ore = (minuti + 59) // 60
    return t("ticket_opz_durata_ore", lingua, n=ore)


# ----------------------------------------------------------------------
# TKT-025 — nome del canale
# ----------------------------------------------------------------------
SEGNAPOSTO_NOME = ("{numero}", "{num}", "{utente}", "{nickname}")
_SEGNAPOSTO = re.compile(r"\{[^{}]*\}")
_NON_VALIDI = re.compile(r"[^a-z0-9\-_À-ɏ]+")


def controlla_modello_nome(modello: str) -> str:
    modello = modello.strip()
    sconosciuti = [s for s in _SEGNAPOSTO.findall(modello) if s not in SEGNAPOSTO_NOME]
    if sconosciuti:
        raise ErroreTesto("ticket_opz_segnaposto", segnaposto=sconosciuti[0][:30], elenco=", ".join(SEGNAPOSTO_NOME))
    if not modello or len(nome_canale(modello, 9999, "u" * 32, "n" * 32)) == 0:
        raise ErroreTesto("ticket_opz_nome_vuoto")
    return modello


PREFISSO_MAX = 20


def prefisso_valido(prefisso: str) -> bool:
    """Un prefisso di nome serve se, ripulito, resta almeno una lettera o un numero."""
    return bool(_pulisci(prefisso))


def nome_con_prefisso(nome: str, prefisso: str | None, prefissi_noti: tuple[str | None, ...] = ()) -> str:
    """
    Il nome del canale con un prefisso davanti (TKT-026): un prefisso già messo dallo stesso
    meccanismo (`prefissi_noti`) si toglie prima, non si somma. Senza prefisso restituisce il
    nome senza i prefissi noti. Al massimo 100 caratteri.
    """
    base = nome
    for noto in prefissi_noti:
        pulito = _pulisci(noto or "")
        if pulito and base.startswith(pulito + "-"):
            base = base[len(pulito) + 1:]
    nuovo = _pulisci(prefisso or "")
    if not nuovo:
        return base
    return f"{nuovo}-{base}"[:MAX_NOME_CANALE].strip("-")


def _pulisci(testo: str) -> str:
    return _NON_VALIDI.sub("-", testo.lower()).strip("-")


def nome_canale(modello: str | None, numero: int, utente: str, nickname: str | None = None) -> str:
    """Il nome del canale dal modello: minuscole, trattini al posto degli spazi, al massimo 100 caratteri."""
    if not modello:
        return f"ticket-{numero:04d}"
    nome = (
        modello.replace("{numero}", f"{numero:04d}")
        .replace("{num}", str(numero))
        .replace("{utente}", _pulisci(utente) or "utente")
        .replace("{nickname}", _pulisci(nickname or utente) or "utente")
    )
    nome = re.sub(r"-{2,}", "-", _pulisci(nome))[:MAX_NOME_CANALE].strip("-")
    return nome or f"ticket-{numero:04d}"


# ----------------------------------------------------------------------
# TKT-039, TKT-053 — testi con segnaposto
# ----------------------------------------------------------------------
SEGNAPOSTO_TESTO = ("{utente}", "{server}", "{numero}", "{staff}")


def riempi(testo: str, *, utente: str = "", server: str = "", numero: int = 0, staff: str = "") -> str:
    return (
        testo.replace("{utente}", utente)
        .replace("{server}", server)
        .replace("{numero}", f"{numero:04d}")
        .replace("{staff}", staff)
    )


def controlla_testo(testo: str | None) -> str | None:
    """Un testo dell'admin, controllato al salvataggio: entro 2000 caratteri anche con i segnaposto pieni."""
    if testo is None or not testo.strip() or e_parola(testo, "nessuno"):
        return None
    testo = testo.strip()
    pieno = riempi(testo, utente="<@" + "9" * 20 + ">", server="s" * 100, numero=9999, staff="<@" + "9" * 20 + ">")
    if len(pieno) > 2000:
        raise ErroreTesto("ticket_opz_testo_lungo")
    return testo


# ----------------------------------------------------------------------
# TKT-041 — permessi dell'utente
# ----------------------------------------------------------------------
def leggi_permessi_negati(testo: str | None) -> tuple[str, ...]:
    if not testo or testo.strip() == "-" or e_parola(testo, "nessuno"):
        return ()
    scelti, sconosciuto = elenco("permesso", testo)
    if sconosciuto is not None:
        raise ErroreTesto("ticket_opz_permesso", permesso=sconosciuto[:30])
    return tuple(scelti)


def permessi_utente(negati: tuple[str, ...]) -> dict[str, bool]:
    """Gli argomenti per l'overwrite dell'utente: vede, scrive, legge; i permessi tolti a False."""
    permessi = {"view_channel": True, "send_messages": True, "read_message_history": True}
    for nome in negati:
        attributo = PERMESSI_UTENTE.get(nome)
        if attributo:
            permessi[attributo] = False
    return permessi


# ----------------------------------------------------------------------
# TKT-030 — categoria con posto
# ----------------------------------------------------------------------
def prima_con_posto(candidate: list[tuple[int, int]]) -> int | None:
    """(id categoria, canali dentro) in ordine: la prima sotto i 50 canali, o None."""
    for categoria_id, canali in candidate:
        if canali < MAX_CANALI_PER_CATEGORIA:
            return categoria_id
    return None


# ----------------------------------------------------------------------
# Ordine dei controlli all'apertura (TKT-017…TKT-024)
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class Richiedente:
    user_id: int
    ruoli: frozenset[int]
    staff: bool = False


@dataclass
class Situazione:
    """Quello che il cog ha letto dal database, per decidere senza Discord."""

    opzioni: Opzioni = field(default_factory=Opzioni)
    in_lista_nera: bool = False
    sospesa_motivo: str | None = None
    sospesa_fino: datetime | None = None
    regole_accesso: list[tuple[int, bool]] = field(default_factory=list)
    aperti_nel_pannello: int = 0
    ultima_apertura: datetime | None = None
    azzerata_at: datetime | None = None


@dataclass(frozen=True)
class Esito:
    """
    Il verdetto sull'apertura. Se è negativo, il perché è una chiave dei testi (`chiave`, con i suoi `valori`)
    oppure un testo scritto dall'admin (`testo_libero`, per il messaggio fuori orario). Si legge con `testo(lingua)`.
    """

    permesso: bool
    chiave: str | None = None
    valori: dict = field(default_factory=dict)
    testo_libero: str | None = None
    fuori_orario: bool = False  # TKT-023: aperto lo stesso, con l'avviso nel ticket
    tetto_pannello: int | None = None  # TKT-017: da ricontrollare sotto blocco quando si registra il ticket

    def testo(self, lingua: str = "it") -> str | None:
        """Il perché del rifiuto nella lingua di chi legge (None se l'apertura è permessa)."""
        if self.testo_libero is not None:
            return self.testo_libero
        if not self.chiave:
            return None
        valori = dict(self.valori)
        if "secondi" in valori:  # la durata si scrive solo adesso, nella lingua giusta
            valori["durata"] = durata_leggibile(valori.pop("secondi"), lingua)
        return t(self.chiave, lingua, **valori)


def decidi_apertura(r: Richiedente, s: Situazione, adesso: datetime) -> Esito:
    o = s.opzioni
    if s.in_lista_nera and not r.staff:
        return Esito(False, "ticket_opz_lista_nera")
    esente = r.staff or bool(r.ruoli & set(o.ruoli_esenti))
    if s.sospesa_motivo is not None and not esente:
        if s.sospesa_fino:
            return Esito(False, "ticket_opz_sospesa_fino", {"data": f"<t:{int(s.sospesa_fino.timestamp())}:f>", "motivo": s.sospesa_motivo})
        return Esito(False, "ticket_opz_sospesa", {"motivo": s.sospesa_motivo})
    if not r.staff and not accesso_consentito(s.regole_accesso, set(r.ruoli)):
        return Esito(False, "ticket_opz_nessun_ruolo")
    fuori = False
    if not esente and not in_orario(o.orari, o.fuso, adesso):
        if not o.fuori_orario_apri:
            if o.fuori_orario_testo:
                return Esito(False, testo_libero=o.fuori_orario_testo)
            return Esito(False, "ticket_opz_fuori_orario", {"orari": f"{o.orari} ({o.fuso})"})
        fuori = True
    if not esente and o.max_aperti is not None and s.aperti_nel_pannello >= o.max_aperti:
        return Esito(False, "ticket_opz_pannello_pieno")
    if not esente:
        attesa = secondi_di_pausa(s.ultima_apertura, s.azzerata_at, o.pausa_secondi, adesso)
        if attesa:
            return Esito(False, "ticket_opz_pausa", {"secondi": attesa})
    return Esito(True, fuori_orario=fuori, tetto_pannello=None if esente else o.max_aperti)


# ----------------------------------------------------------------------
# TKT-009 — ticket da un messaggio: il link del messaggio
# ----------------------------------------------------------------------
_LINK = re.compile(r"https?://(?:(?:ptb|canary)\.)?discord(?:app)?\.com/channels/(\d{1,20})/(\d{1,20})/(\d{1,20})")


def leggi_link_messaggio(testo: str | None) -> tuple[int, int, int] | None:
    """(server, canale, messaggio) da un link "Copia link del messaggio"; None se non è un link valido."""
    m = _LINK.search(testo or "")
    return (int(m[1]), int(m[2]), int(m[3])) if m else None


# ----------------------------------------------------------------------
# Riassunto per /admin-ticket-opzioni mostra (campi entro 1024 caratteri)
# ----------------------------------------------------------------------
def _ruoli(ids: tuple[int, ...], lingua: str = "it") -> str:
    return " ".join(f"<@&{r}>" for r in ids) or t("ticket_opz_nessuno", lingua)


def _si(valore: bool, lingua: str = "it") -> str:
    return t("ticket_opz_si" if valore else "ticket_opz_no", lingua)


def riassunto(o: Opzioni, lingua: str = "it") -> list[tuple[str, str]]:
    """Le opzioni in campi (nome, valore) pronti per un embed: al massimo 8 campi, nella lingua di chi legge."""

    def tr(chiave: str, **valori: object) -> str:
        return t(chiave, lingua, **valori)

    def si(valore: bool) -> str:
        return _si(valore, lingua)

    def ruoli(ids: tuple[int, ...]) -> str:
        return _ruoli(ids, lingua)

    if o.tipo == "thread" and o.canale_padre_id:
        extra = tr("ticket_opz_canale_thread", padre=o.canale_padre_id)
        if o.canale_avvisi_id:
            extra += tr("ticket_opz_canale_thread_avvisi", avvisi=o.canale_avvisi_id)
    else:
        extra = tr("ticket_opz_canale_canali")
    righe = [
        (tr("ticket_opz_campo_limiti"), tr(
            "ticket_opz_valore_limiti",
            aperti=o.max_aperti or tr("ticket_opz_senza_tetto"),
            pausa=durata_leggibile(o.pausa_secondi, lingua) if o.pausa_secondi else tr("ticket_opz_nessuna"),
            esenti=ruoli(o.ruoli_esenti),
            riserva=o.riserva_canali or tr("ticket_opz_nessuna"),
        )),
        (tr("ticket_opz_campo_orari"), tr(
            "ticket_opz_valore_orari",
            orari=orari_come_testo(o.orari, o.fuso, lingua),
            fuori=tr("ticket_opz_fuori_apre" if o.fuori_orario_apri else "ticket_opz_fuori_non_apre"),
        )),
        (tr("ticket_opz_campo_canale"), tr(
            "ticket_opz_valore_canale",
            nome=o.nome_modello or "ticket-{numero}",
            riserva=" ".join(f"<#{c}>" for c in o.categorie_riserva) or tr("ticket_opz_nessuna"),
            extra=extra,
        )),
        (tr("ticket_opz_campo_avvisi"), tr(
            "ticket_opz_valore_avvisi",
            ping=ruoli(o.ping_ruoli), here=" + @here" if o.ping_here else "",
            cancella=si(o.ping_cancella), fissa=si(o.fissa_primo),
        )),
        (tr("ticket_opz_campo_messaggi"), tr(
            "ticket_opz_valore_messaggi",
            dm_apertura=si(bool(o.dm_apertura)), dm_chiusura=si(bool(o.dm_chiusura)),
            transcript=si(o.transcript_dm), presa=si(bool(o.testo_presa)), rilascio=si(bool(o.testo_rilascio)),
        )),
        (tr("ticket_opz_campo_permessi"), tr(
            "ticket_opz_valore_permessi",
            solo_admin=si(o.solo_admin), tolti=", ".join(nella_lingua("permesso", p, lingua) for p in o.permessi_negati) or tr("ticket_opz_nessuno"),
            osservatori=ruoli(o.ruoli_osservatori), durante=ruoli(o.ruoli_durante),
            squadra=ruoli(o.ruoli_staff) if o.ruoli_staff else tr("ticket_opz_ruoli_supporto"),
        )),
        (tr("ticket_opz_campo_presa"), tr(
            "ticket_opz_valore_presa",
            categoria=f"<#{o.categoria_presi}>" if o.categoria_presi else tr("ticket_opz_la_stessa"),
            esclusiva=o.claim_esclusivo, auto=si(o.assegna_auto),
        )),
        (tr("ticket_opz_campo_chiusura"), tr(
            "ticket_opz_valore_chiusura",
            conferma=si(o.conferma_chiusura), utente=si(o.utente_chiude), due_passi=si(o.chiusura_due_passi),
            elimina=tr("ticket_opz_elimina_dopo_ore", n=o.elimina_dopo_ore) if o.elimina_dopo_ore else tr("ticket_opz_mai"),
            cat_chiusi=f"<#{o.categoria_chiusi}>" if o.categoria_chiusi else tr("ticket_opz_nessuna"),
            pref_chiuso=o.prefisso_chiuso or tr("ticket_opz_invariato"),
            pref_preso=o.prefisso_preso or tr("ticket_opz_invariato"),
            formato=o.transcript_formato, zip=si(o.allegati_zip),
            attesa=(
                tr("ticket_opz_attesa_dopo", minuti=o.attesa_minuti, categoria=o.attesa_categoria_id)
                if o.attesa_minuti and o.attesa_categoria_id else tr("ticket_opz_spento")
            ),
        )),
    ]
    return [(nome, valore[:1024]) for nome, valore in righe]
