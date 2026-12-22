"""
core/ai/ai_servizio.py
======================
La sola porta dei moduli verso l'AI. Ogni funzione dice tipo di lavoro,
fascia e se il testo contiene messaggi di utenti; qui si fanno, in ordine:
AI configurata e accesa nel server (consenso dell'admin), canale non
spento, privacy, richieste vietate, limite al minuto, cache e libreria,
quote e tetto di spesa (posto prenotato nel database), lore, dati personali tolti, chiamata, pulizia
della risposta, conti. Se l'AI non può rispondere, `AINonDisponibile`
porta il motivo e il testo da mostrare: ogni funzione ha la sua risposta
locale.
Funzioni coperte: SPEC §25.1–§25.4, §25.9, §25.12, §25.18–§25.20, §25.22, §25.23, §25.33, §25.48 (NF-24)
Dipende da: core/ai/ai_router.py, core/ai/ai_cache_logic.py, core/ai/ai_guardrail_logic.py,
core/ai/ai_cost_logic.py, core/ai/ai_coda_logic.py, core/repositories/ai_repo.py
"""

from __future__ import annotations

import logging
import json
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, replace

from core.ai_cache_logic import LIBRERIA_COMUNE, CacheAI, ambito, chiave, testo_ammesso_in_cache
from core.ai_coda_logic import CodaAI, CodaPiena
from core.ai_cost_logic import QUOTE_FUORI_SERVER, LimitatoreUtente, prova_attiva, prova_finita, stima_token
from core.ai_guardrail_logic import componi_messaggi, pulisci_dati_personali, pulisci_uscita, richiesta_vietata
from core.ai_providers import TrasportoHTTP, env_con_file, leggi_fornitori, usa_chiavi_a_pagamento
from core.ai_router import MotoreAI, NessunFornitore
from core.ai_impostazioni import lore_del_server
from core.ai_testi_logic import interruttore_di, testo_lore
from core.i18n import t

logger = logging.getLogger("iyokai.ai_servizio")

TOKEN_PER_LUNGHEZZA = {"corta": 250, "media": 600, "lunga": 1200}
MAX_STORIA = 6

# I motivi per cui l'AI non risponde: il testo di ognuno e' la chiave `aiserv_<motivo>` nei file delle lingue.
MOTIVI_NON_DISPONIBILE = (
    "non_configurata", "premium", "prova_finita", "manutenzione", "coda_piena", "coda_scaduta", "spenta", "canale",
    "funzione_spenta", "privacy", "utente_spento", "vietata", "troppe", "tetto", "quota_utente", "quota_utente_30",
    "quota_funzione", "quota_immagini", "fornitori_fermi",
)


async def ai_sbloccata(guild_id: int, prova_inizio, bot=None) -> bool:
    """
    Il server può usare l'AI: il modulo non è premium (D13), il server l'ha sbloccato o la prova
    gratuita è in corso (§25.23). Unico controllo per comandi, chiedi, menzione e funzioni automatiche.
    """
    from core.livelli_funzione import server_puo_usare

    if prova_attiva(prova_inizio):
        return True
    return await server_puo_usare(guild_id, "ai", bot=bot)


class AINonDisponibile(Exception):
    def __init__(self, motivo: str, dettaglio: str = "") -> None:
        super().__init__(motivo)
        self.motivo = motivo
        self.dettaglio = dettaglio

    def testo_in(self, lingua: str = "it") -> str:
        """Il testo da mostrare a chi ha chiesto, nella sua lingua (un motivo sconosciuto vale «fornitori fermi»)."""
        motivo = self.motivo if self.motivo in MOTIVI_NON_DISPONIBILE else "fornitori_fermi"
        base = t(f"aiserv_{motivo}", lingua)
        return f"{base}\n{self.dettaglio}" if self.dettaglio else base


@dataclass(frozen=True)
class RichiestaAI:
    user_id: int
    funzione: str
    tipo: str
    testo: str
    guild_id: int | None = None
    channel_id: int | None = None
    fascia: str = "bassa"
    istruzioni: str = ""
    messaggi_utenti: bool = False
    lingua: str = ""
    riusa: bool = True
    conversazione: tuple | None = None  # chiave della memoria corta (None = senza memoria)
    max_token: int | None = None
    # False per i lavori che il server fa da solo (moderazione, traduzione automatica):
    # non contano sulla quota della persona né sul suo limite al minuto.
    conta_utente: bool = True
    # True solo per testi scritti da zero che finiranno nella libreria comune (boss, dungeon): niente lore libera del server.
    libreria_comune: bool = False
    # True quando il testo viene da un server di cui non si leggono le regole AI: solo fornitori che non addestrano (D55).
    solo_non_addestranti: bool = False


@dataclass(frozen=True)
class RispostaAI:
    testo: str = ""
    immagine: bytes | None = None
    fornitore: str = ""
    da_cache: bool = False
    # Frase vietata trovata in un lavoro del server (moderazione, giudizi): il lavoro si fa lo stesso, chi lo chiama segnala allo staff.
    frase_vietata: str = ""


class MemoriaCorta:
    """Ultimi messaggi di una conversazione, in memoria, per al più `minuti` (AI-R-035, AI-R-018)."""

    def __init__(self, max_conversazioni: int = 2000) -> None:
        self._dati: OrderedDict[tuple, deque] = OrderedDict()
        self._max = max_conversazioni

    def leggi(self, chiave_conv: tuple, minuti: int, ora: float | None = None) -> list[dict]:
        ora = time.monotonic() if ora is None else ora
        coda = self._dati.get(chiave_conv)
        if not coda or minuti <= 0:
            return []
        while coda and coda[0][0] < ora - minuti * 60:
            coda.popleft()
        return [m for _, m in coda]

    def aggiungi(self, chiave_conv: tuple, domanda: str, risposta: str, ora: float | None = None) -> None:
        ora = time.monotonic() if ora is None else ora
        coda = self._dati.setdefault(chiave_conv, deque(maxlen=MAX_STORIA))
        coda.append((ora, {"role": "user", "content": domanda}))
        coda.append((ora, {"role": "assistant", "content": risposta}))
        self._dati.move_to_end(chiave_conv)
        while len(self._dati) > self._max:
            self._dati.popitem(last=False)

    def dimentica(self, guild_id: int | None = None) -> None:
        for k in [k for k in self._dati if guild_id is None or k[0] == guild_id]:
            del self._dati[k]


class ServizioAI:
    def __init__(self, motore: MotoreAI, repo=None) -> None:
        if repo is None:
            from core.repositories.ai_repo import ai_repo as repo
        self.motore = motore
        self.repo = repo
        self.cache = CacheAI()
        self.memoria = MemoriaCorta()
        self.limitatore = LimitatoreUtente()
        self.coda = CodaAI()
        self._manutenzione: tuple[float, str | None] = (0.0, None)
        self._override_scade = 0.0
        self.tetto_token: int | None = None
        self._preferenze: dict[int, tuple[float, bool]] = {}

    @property
    def configurato(self) -> bool:
        return self.motore.configurato

    async def controlla_accesso(
        self, guild_id: int | None, channel_id: int | None = None, tipo: str = "chat", funzione: str | None = None
    ):
        """La config del server se l'AI può lavorare lì, altrimenti `AINonDisponibile`."""
        await self._leggi_scelte_owner()  # prima del controllo: i tipi scelti dall'owner valgono già dalla prima richiesta
        if not self.motore.configurato or not self.motore.sa_fare(tipo):
            raise AINonDisponibile("non_configurata")
        avviso = await self._messaggio_manutenzione()
        if avviso is not None:
            raise AINonDisponibile("manutenzione", avviso)
        if guild_id is None:
            return None
        cfg = await self.repo.get_config(guild_id)
        if not cfg.attivo:
            raise AINonDisponibile("spenta")
        if not await ai_sbloccata(guild_id, cfg.prova_inizio):
            raise AINonDisponibile("prova_finita" if prova_finita(cfg.prova_inizio) else "premium")
        if channel_id is not None and channel_id in cfg.canali_spenti:
            raise AINonDisponibile("canale")
        if funzione is not None and interruttore_di(funzione) in cfg.funzioni_spente:
            raise AINonDisponibile("funzione_spenta")  # AI-017
        return cfg

    def ricarica_scelte_owner(self) -> None:
        self._override_scade = 0.0

    async def _leggi_scelte_owner(self) -> None:
        """Modello, fascia, tipi e tetto di lunghezza scelti dall'owner: letti dal database al più ogni 15 secondi."""
        if time.monotonic() < self._override_scade:
            return
        self._override_scade = time.monotonic() + 15
        try:
            from core import ai_override_logic as ov

            valori = await self.repo.globali(("override_ai", "tetto_token"))
            self.motore.applica_override(ov.leggi(valori.get("override_ai")))
            self.tetto_token = ov.tetto_valido(valori.get("tetto_token"))
        except Exception:  # noqa: BLE001 - senza scelte dell'owner vale il `.env`
            logger.warning("Scelte dell'owner per l'AI non lette.", exc_info=True)

    async def _messaggio_manutenzione(self) -> str | None:
        """Il messaggio di manutenzione globale (None = in servizio). Letto dal database al più ogni 15 secondi."""
        scade, valore = self._manutenzione
        if time.monotonic() >= scade:
            valore = await self.repo.manutenzione()
            self._manutenzione = (time.monotonic() + 15, valore)
        return valore

    def ricarica_manutenzione(self) -> None:
        """Dopo un cambio dell'owner: il prossimo controllo rilegge il database."""
        self._manutenzione = (0.0, None)

    async def assistente_acceso(self, user_id: int) -> bool:
        """La preferenza personale (AI-R-094), letta dal database al più ogni 60 secondi per persona."""
        scade, valore = self._preferenze.get(user_id, (0.0, True))
        if time.monotonic() >= scade:
            valore = await self.repo.assistente_acceso(user_id)
            self._preferenze[user_id] = (time.monotonic() + 60, valore)
            if len(self._preferenze) > 5000:
                self._preferenze.clear()
        return valore

    def dimentica_preferenza(self, user_id: int) -> None:
        self._preferenze.pop(user_id, None)

    async def richiedi(self, r: RichiestaAI) -> RispostaAI:
        cfg = await self.controlla_accesso(r.guild_id, r.channel_id, r.tipo, r.funzione)
        if r.conta_utente and not await self.assistente_acceso(r.user_id):
            raise AINonDisponibile("utente_spento")
        if cfg is not None and r.messaggi_utenti and cfg.privacy == "senza_messaggi":
            raise AINonDisponibile("privacy")
        vietata = richiesta_vietata(r.testo, cfg.parole_vietate if cfg else ()) or ""
        if vietata and r.conta_utente and r.tipo != "giudizio":
            raise AINonDisponibile("vietata")
        # Un lavoro del server (moderazione, giudizi) non si ferma per una frase vietata: si fa, e chi chiama segnala (SC2-3).
        if r.conta_utente and not self.limitatore.consenti(r.user_id):
            raise AINonDisponibile("troppe")

        testo = pulisci_dati_personali(r.testo)
        if cfg is None:
            lore = ""
        elif r.libreria_comune:  # un testo per tutti i server: solo il tema pronto, mai le parole libere dell'admin (SC2-7)
            lore = pulisci_dati_personali(testo_lore(cfg.lore_tema, None))
        else:
            lore = pulisci_dati_personali(await lore_del_server(r.guild_id, cfg))
        istruzioni_pulite = pulisci_dati_personali(r.istruzioni)
        istruzioni = istruzioni_pulite + (f"\n[lore] {lore}" if lore else "")
        # La traduzione contiene il testo della persona: resta nel server, mai nella libreria comune.
        amb = ambito(r.guild_id, r.messaggi_utenti or r.tipo == "traduzione", r.user_id, r.libreria_comune)
        usa_cache = r.riusa and r.conversazione is None and r.tipo != "immagine"
        if r.tipo == "traduzione" and amb == LIBRERIA_COMUNE:
            usa_cache = False
        if vietata or not testo_ammesso_in_cache(r.testo, r.istruzioni, r.lingua):
            usa_cache = False  # caratteri invisibili: il modello li legge, la chiave no
        if usa_cache:
            salvata = self.cache.trova(amb, r.tipo, istruzioni + r.lingua, testo)
            if salvata is None:
                salvata = await self.repo.cache_trova(amb, chiave(r.tipo, istruzioni + r.lingua, testo)) if amb >= 0 else None
                if salvata is not None:
                    self.cache.metti(amb, r.tipo, istruzioni + r.lingua, testo, salvata)
            if salvata is not None:
                return RispostaAI(testo=salvata, da_cache=True)

        guild_conti = r.guild_id or 0
        utente_conti = r.user_id if r.conta_utente else 0
        esito, risposta = await self._chiama(r, cfg, testo, lore, istruzioni_pulite, guild_conti, utente_conti)

        if usa_cache and risposta:
            k = self.cache.metti(amb, r.tipo, istruzioni + r.lingua, testo, risposta)
            if amb >= 0:  # l'ambito di una persona fuori dai server resta solo in memoria
                await self.repo.cache_metti(amb, k, r.tipo, risposta)
        if r.conversazione and risposta:
            self.memoria.aggiungi(r.conversazione, testo, risposta)
        return RispostaAI(testo=risposta, immagine=esito.immagine, fornitore=esito.fornitore, frase_vietata=vietata)

    async def modera_immagine(self, png: bytes, guild_id: int | None = None) -> bool | None:
        """
        FUN-017 (D122): True se l'immagine è per adulti, False se no, None se il controllo non c'è (nessun fornitore di
        moderazione, manutenzione, quota o rete). Passa sempre dallo snodo; mai un fornitore che addestra sui dati (è la
        foto di una persona, non un testo del server); non conta sulla quota di nessuna persona.
        """
        try:
            await self.controlla_accesso(None, tipo="moderazione_immagine")
            r = RichiestaAI(user_id=0, funzione="moderazione_immagine", tipo="moderazione_immagine", testo="", guild_id=guild_id, conta_utente=False)
            async with self.coda.posto(guild_id or 0):
                _, risposta = await self._con_posto(r, None, [], 0, guild_id or 0, 0, "", True, immagine_in=png)
        except (AINonDisponibile, CodaPiena, NessunFornitore):
            return None
        except Exception:  # noqa: BLE001 - un controllo che non riesce non ferma la funzione: «non so»
            logger.warning("Moderazione dell'immagine non riuscita.", exc_info=True)
            return None
        return risposta.strip().lower() == "adulti"

    async def _chiama(self, r: RichiestaAI, cfg, testo, lore, istruzioni, guild_conti, utente_conti):
        quote = cfg.quote() if cfg else QUOTE_FUORI_SERVER  # fuori dai server vale il tetto fisso per persona (D209)
        if quote is not None and not r.conta_utente:
            quote = replace(quote, utente_giorno=0, utente_30_giorni=0)
        minuti = cfg.conservazione_minuti if cfg else 10
        storia = self.memoria.leggi(r.conversazione, minuti) if r.conversazione else []
        messaggi = componi_messaggi(istruzioni, testo, lore=lore, lingua=r.lingua, storia=storia)
        max_token = r.max_token or TOKEN_PER_LUNGHEZZA.get(cfg.lunghezza if cfg else "media", 600)
        if self.tetto_token:
            max_token = min(max_token, self.tetto_token)

        # Quote e tetto: posto prenotato nel database prima della chiamata (atomico tra persone
        # e processi), poi confermato con i numeri veri o annullato se la chiamata non va.
        try:
            async with self.coda.posto(guild_conti):
                senza_addestranti = r.solo_non_addestranti or (cfg is not None and cfg.privacy == "senza_messaggi")
                return await self._con_posto(
                    r, quote, messaggi, max_token, guild_conti, utente_conti, testo, senza_addestranti
                )
        except CodaPiena as exc:
            raise AINonDisponibile(exc.motivo) from None

    async def _con_posto(self, r, quote, messaggi, max_token, guild_conti, utente_conti, testo, senza_addestranti=False, immagine_in=None):
        token_previsti = stima_token(" ".join(str(m.get("content", "")) for m in messaggi)) + max_token
        p = await self.repo.prenota(
            guild_conti, utente_conti, r.funzione, quote=quote, immagine=r.tipo == "immagine",
            costo_stimato=self.motore.costo_massimo(r.tipo, token_previsti),
        )
        if p.motivo:
            raise AINonDisponibile(p.motivo)
        try:
            esito = await self.motore.esegui(
                r.tipo, r.fascia, messaggi=messaggi, prompt=testo, max_token=max_token, solo_gratuiti=p.solo_gratuiti,
                senza_addestranti=senza_addestranti, immagine_in=immagine_in, guild_id=r.guild_id, user_id=r.user_id,
            )
        except BaseException as exc:
            await self.repo.annulla(p)
            if isinstance(exc, NessunFornitore):
                raise AINonDisponibile("fornitori_fermi") from None
            raise

        risposta = pulisci_uscita(esito.testo, 4000) if esito.testo else ""
        await self.repo.conferma(
            p, esito.fornitore, token_in=esito.token_in, token_out=esito.token_out, costo_millesimi=esito.costo_millesimi
        )
        return esito, risposta


_servizio: ServizioAI | None = None


def servizio_ai() -> ServizioAI:
    """Il servizio condiviso, costruito al primo uso dal `.env`."""
    global _servizio
    if _servizio is None:
        env = env_con_file()
        fornitori, scarti = leggi_fornitori(env)
        for motivo in scarti:
            # Il file dei fornitori elenca tutti i servizi: quelli senza chiave sono normali, non un guasto.
            logger.log(logging.INFO if "manca AI_KEY_" in motivo else logging.WARNING, "Fornitore AI scartato: %s", motivo)
        _servizio = ServizioAI(MotoreAI(fornitori, TrasportoHTTP(), usa_pagamento=usa_chiavi_a_pagamento(env)))
    return _servizio


async def imposta_manutenzione_ai(acceso: bool, messaggio: str, user_id: int | None) -> None:
    """Il solo punto che mette l'AI in manutenzione (o la rimette in servizio): `/owner ai manutenzione` e pannello web."""
    servizio = servizio_ai()
    await servizio.repo.imposta_manutenzione(acceso, messaggio.strip()[:300], user_id)
    servizio.ricarica_manutenzione()


async def imposta_scelte_owner(
    nome: str | None = None, modello: str | None = None, fascia: str | None = None, tipi: str | None = None,
    tetto_token: int | None = None, user_id: int | None = None, *, togli_tetto: bool = False,
) -> str | None:
    """Il solo punto che cambia modello, fascia, tipi di un fornitore e il tetto di lunghezza: `/owner ai modello` e pannello web.
    Restituisce il motivo dell'errore, o None se è fatto."""
    from core import ai_override_logic as ov

    servizio = servizio_ai()
    if nome is not None:
        if nome not in {f.nome for f in servizio.motore._fornitori_base}:
            return "Fornitore sconosciuto."
        errore = ov.errore_scelta(modello, fascia, tipi)
        if errore:
            return errore
        attuali = ov.leggi((await servizio.repo.globali(("override_ai",))).get("override_ai"))
        nuovo = ov.unisci(attuali, nome, modello, fascia, tipi)
        await servizio.repo.imposta_globale("override_ai", json.dumps(nuovo), user_id)
    if tetto_token is not None:
        if not ov.TETTO_MIN <= tetto_token <= ov.TETTO_MAX:
            return f"Il tetto va da {ov.TETTO_MIN} a {ov.TETTO_MAX} token."
        await servizio.repo.imposta_globale("tetto_token", str(tetto_token), user_id)
    if togli_tetto:
        await servizio.repo.imposta_globale("tetto_token", None, user_id)
    servizio.ricarica_scelte_owner()
    return None


def imposta_servizio_ai(servizio: ServizioAI | None) -> None:
    """Sostituisce il servizio (test con fornitore finto, ricarica del `.env`)."""
    global _servizio
    _servizio = servizio
