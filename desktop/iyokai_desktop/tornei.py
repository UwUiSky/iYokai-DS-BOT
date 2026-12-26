"""
desktop/iyokai_desktop/tornei.py
================================
Il modulo Tornei del Desktop (D166), sulle rotte `/api/ac/` del bot (D164). Si accende prima qui (documenti del programma letti,
«Accetto», durata), poi per ogni torneo col consenso del servizio (documenti del torneo letti, «Accetto»); lo stesso per la
registrazione. Codice del torneo, match attivo, classifica, registrazione integrale (i pezzi restano sul PC, al servizio vanno
solo le impronte SHA-256; il caricamento parte solo se il servizio ne ha una richiesta) e punteggio (fonte ufficiale o capitano).
Tutto spento di base, spento da solo alla scadenza, niente di nascosto: lo stato per gli indicatori sempre visibili è `indicatori()`.
L'anticheat (iYokai AC) si accende solo con il driver firmato (`ANTICHEAT_DISPONIBILE`): il pulsante del torneo, l'avviso «Riavvia ora» / tra 5
minuti e l'invio del rapporto firmato (con il nonce del bot) passano da `ClientAc`; fuori da Windows non fanno niente.
Funzioni coperte: SPEC D.19
Dipende da: moduli.py, tornei_registrazione.py, tornei_punteggio.py, servizio.py, ac_avvio.py
"""

from __future__ import annotations

import re
import threading
import time
from pathlib import Path
from datetime import datetime, timezone

from . import cartella_sicura, clip, nativo, tornei_sessione, moduli as _moduli, tornei_elevazione, tornei_pacchetto, tornei_punteggio, tornei_registrazione
from .ac_avvio import ClientAc, ErroreRapportoPulizia
from .clip import ErroreClip
from .moduli import DURATE_S, ErroreModulo, GestoreModuli
from .impostazioni import ErroreImpostazioni
from .servizio import ErroreServizio
from .tornei_flusso import Flusso
from .tornei_registrazione import Archivio, Registrazione

_VERSIONE = re.compile(r"^[A-Za-z0-9_.:-]{1,80}$")
_TIPO = re.compile(r"^[a-z0-9_.-]{1,40}$")
_MODULI_SERVER = ("tornei", "registrazione", "anticheat")
MAX_DOCUMENTI, MAX_TESTO_DOCUMENTO = 10, 300_000
CONSENSO_MIN, CONSENSO_MAX = 10, 480  # minuti che il servizio accetta per un consenso
RETENZIONE_GIORNI = 30  # ripiego: i pezzi restano sul PC almeno fin qui se il servizio non dà i dettagli del match
DURATA_STIMATA_S = 2 * 3600  # per controllare lo spazio prima di partire
INTERVALLO_RICHIESTE_S = 60  # ogni quanto si chiede se il servizio vuole una registrazione
INTERVALLO_CLASSIFICA_S = 30
INTERVALLO_RAPPORTO_S = 300  # il rapporto firmato di iYokai AC si manda a ogni inizio di match e poi ogni 5 minuti
INTERVALLO_FLUSSO_S = 30  # ogni quanto si chiede al bot l'ora del riavvio, le uscite e la fine del torneo con l'AC
INTERVALLO_OVERLAY_S = 60  # in modalità torneo l'inventario delle finestre va al servizio ogni minuto
INTERVALLO_INPUT_S = 60  # e un giro di 10 secondi su tempi e movimento di mouse e controller (AC6), in un filo a parte
INTERVALLO_DETTAGLI_S = 300  # la finestra di revisione si sposta finché il torneo è aperto: si rilegge ogni tanto
RIPROVA_DIRETTA_S = 60  # dopo una diretta caduta si va a polling con ETag e si riprova dopo un minuto
MICROFONI = ("richiesto", "vietato", "facoltativo")
MAX_RICHIESTE_PER_GIRO = 20
_GIOCO_CS2 = re.compile(r"cs2|counter.?strike|csgo", re.I)


def _non_valida() -> ErroreServizio:
    return ErroreServizio("risposta_non_valida")


def _intero(valore) -> int:
    if isinstance(valore, bool) or not isinstance(valore, int) or not 0 <= valore < 2 ** 53:
        raise _non_valida()
    return valore


def _testo(valore, massimo: int, obbligatorio: bool = True) -> str:
    if not isinstance(valore, str) or (obbligatorio and not valore.strip()):
        raise _non_valida()
    return valore[:massimo]


def epoca(testo) -> float:
    """Una data ISO del servizio (`scade_il`) in secondi di orologio. Senza fuso si intende UTC."""
    try:
        data = datetime.fromisoformat(str(testo).replace("Z", "+00:00"))
    except ValueError:
        raise _non_valida() from None
    return (data if data.tzinfo else data.replace(tzinfo=timezone.utc)).timestamp()


def dichiarazione_valida(grezza) -> dict:
    """La dichiarazione del servizio, pulita: `{versione, documenti: [{tipo, testo}], partner, giorni}`. Testo semplice, mai HTML."""
    if not isinstance(grezza, dict) or not _VERSIONE.fullmatch(str(grezza.get("versione", ""))):
        raise _non_valida()
    doc = grezza.get("documenti") if isinstance(grezza.get("documenti"), dict) else {}
    if len(doc) > MAX_DOCUMENTI:
        raise _non_valida()
    documenti = []
    for tipo, testo in doc.items():
        if not _TIPO.fullmatch(str(tipo)) or not isinstance(testo, str):
            raise _non_valida()
        if testo.strip():
            documenti.append({"tipo": str(tipo), "testo": testo[:MAX_TESTO_DOCUMENTO]})
    partner = grezza.get("partner") if isinstance(grezza.get("partner"), list) else []
    giorni = grezza.get("giorni")
    return {
        "versione": str(grezza["versione"]), "documenti": documenti, "partner": [p[:60] for p in partner[:20] if isinstance(p, str)],
        "giorni": giorni if isinstance(giorni, int) and not isinstance(giorni, bool) and 0 < giorni <= 3650 else 0,
    }


def torneo_valido(grezzo) -> dict:
    """Un torneo di `/api/ac/tornei` (o del codice), pulito: `{id, nome, gioco, regole, match_attivo, dichiarazione}`."""
    if not isinstance(grezzo, dict):
        raise _non_valida()
    match = grezzo.get("match_attivo")
    if isinstance(match, dict):
        match = match.get("id")
    return {
        "id": _intero(grezzo.get("id")), "nome": _testo(grezzo.get("nome"), 100), "gioco": _testo(grezzo.get("gioco"), 60),
        "regole": _testo(grezzo.get("regole") or "", 100_000, False), "match_attivo": _intero(match) if match is not None else None,
        "dichiarazione": dichiarazione_valida(grezzo.get("dichiarazione")),
        "ac_richiesto": grezzo.get("ac_richiesto") is True, "inizio_previsto": _data_o_nulla(grezzo.get("inizio_previsto")),
        "fine_prevista": _data_o_nulla(grezzo.get("fine_prevista")), "riavvio_alle": _data_o_nulla(grezzo.get("riavvio_alle")),
        "consenso_entro": _data_o_nulla(grezzo.get("consenso_entro")), "consenso_ac": _consenso_ac_valido(grezzo.get("consenso")),
    }


def _consenso_ac_valido(consenso) -> bool:
    """Il servizio dice che il consenso al modulo `anticheat` di questo torneo è valido (la persona ha accettato l'AC)."""
    voce = consenso.get("anticheat") if isinstance(consenso, dict) else None
    return isinstance(voce, dict) and voce.get("stato") == "valido"


def _data_o_nulla(valore) -> float | None:
    return None if valore is None else epoca(valore)


def flusso_valido(dati) -> tuple[list[dict], list[dict], float | None]:
    """`esclusi`, `chiusi` e `ora_server` della risposta di `/api/ac/tornei`, puliti. Mancanti = vuoti (un bot più vecchio non li manda)."""
    if not isinstance(dati, dict):
        return [], [], None
    esclusi, chiusi = dati.get("esclusi"), dati.get("chiusi")
    if not isinstance(esclusi, list) or not isinstance(chiusi, list) or len(esclusi) > 50 or len(chiusi) > 50:
        return [], [], None
    return ([{"torneo": _intero(e.get("torneo")), "nome": _testo(e.get("nome"), 100), "con_la_squadra": e.get("con_la_squadra") is True,
              "motivo": _testo(e.get("motivo") or "-", 40)}
             for e in esclusi if isinstance(e, dict)],
            [{"id": _intero(c.get("id")), "nome": _testo(c.get("nome"), 100)} for c in chiusi if isinstance(c, dict)],
            epoca(dati["ora_server"]) if dati.get("ora_server") else None)


class Tornei:
    """Il modulo, per un `Programma` (che dà servizio, impostazioni, ffmpeg e disco)."""

    def __init__(self, programma, gestore: GestoreModuli | None = None, ora=time.time, ricevitore_di=tornei_punteggio.RicevitoreGsi, client_ac=None) -> None:
        self.p = programma
        self.ac = client_ac if client_ac is not None else ClientAc()  # fuori da Windows non apre niente
        self.flusso = Flusso(self.ac, ora, self._finiti_gestiti(programma), self._segna_finito, self._seguiti(programma), self._segna_seguiti,
                             lambda: self._servizio(), self._build_ac, self._togli_build)
        self._ora = ora
        self.moduli = gestore or GestoreModuli(ora)
        self.moduli.osserva(self._spento)
        self._ricevitore_di = ricevitore_di
        self.elenco: list[dict] = []  # i tornei della persona (dall'ultima lettura)
        self.proposto: dict | None = None  # il torneo scelto, in attesa dei documenti accettati
        self.torneo: dict | None = None
        self.match: dict = {}  # `{id}` del match attivo, o vuoto
        self.ultimo_match: int | None = None  # per confermare o contestare un punteggio anche a match chiuso
        self._registrazione: Registrazione | None = None
        self._ricevitore = None
        self._classifica: dict | None = None
        self._ultima_classifica = self._ultime_richieste = 0.0
        self.dettagli: dict | None = None  # i dettagli del match attivo dal servizio (avversari, microfono, finestra di revisione)
        self._ultimi_dettagli = 0.0
        self._diretta: threading.Thread | None = None
        self._diretta_ferma: threading.Event | None = None
        self._diretta_riprova = 0.0
        self._consensi_server: dict[str, int] = {}  # modulo -> torneo con il consenso dato al servizio
        self._da_revocare: list[tuple[int, str]] = self._coda_salvata()  # anche quelle rimaste dall'ultima volta (uscita prima che partissero)
        self._revoca_dal: dict[tuple[int, str], float] = {}  # da quando una revoca non riesce: dopo la scadenza massima del consenso si lascia
        self._lavoro = threading.RLock()  # ffmpeg, impronte, revoche e registrazione: un filo alla volta (mai nel filo grafico)
        self._chiudi = False  # la registrazione si è spenta: ffmpeg e impronte si chiudono nel filo di lavoro (`chiudi_pendenti`)
        self._impronte_in_attesa: set[str] = set()  # match con impronte ancora da mandare dopo lo stop
        self.microfono_accettato = False  # di base no: solo se la persona lo sceglie
        self.avversario_id: int | None = None
        self.finale_in_attesa: dict | None = None  # punteggio del gioco arrivato senza sapere chi è l'avversario
        self.punteggio_inviato: dict | None = None
        self.errore_punteggio: str | None = None
        self.esito_rapporto: dict | None = None  # l'ultima risposta del bot al rapporto AC (`{esito, ...}`), per la pagina
        self._ultimo_rapporto = 0.0
        self._rapporto_match: int | None = None
        self._ultimo_flusso = -INTERVALLO_FLUSSO_S
        self._ultimo_overlay = -INTERVALLO_OVERLAY_S
        self._ultimo_input = -INTERVALLO_INPUT_S
        self._input_in_corso = threading.Lock()
        self.errore_input: Exception | None = None
        self._schermi_in_corso = threading.Lock()
        self._schermi_letti: tuple | None = None              # (schermi, struttura per il servizio)
        self._schermi_mandati: tuple[str, ...] | None = None  # gli schermi già letti: il DDC si rilegge solo se cambiano
        self.errore_schermi: Exception | None = None
        self._ultima_ripresa = -INTERVALLO_FLUSSO_S
        self._sessione_reg: tornei_sessione.SessioneRegistrata | None = None  # D197: la registrazione dell'intera sessione del torneo con l'AC

    # ------------------------------------------------ servizio e archivio
    def _servizio(self):
        return self.p.servizio()

    def archivio(self) -> Archivio:
        return Archivio(self._base_sessioni(), self._ora)

    # ------------------------------------------------ moduli: accendere, spegnere
    def _accendi_modulo(self, modulo: str, scadenza: float, durata_s: int) -> None:
        self.moduli.accendi(modulo, scadenza, durata_s)

    def accendi(self, modulo: str, durata_s: int) -> None:
        """
        Primo passo: la persona ha letto i documenti del programma e ha scelto «Accetto» e la durata. Il modulo Tornei si accende qui,
        la registrazione subito dopo aver scelto un torneo (`accendi_registrazione`). Errori: `anticheat_in_arrivo`, `durata_non_valida`.
        """
        if modulo == "registrazione":
            raise ErroreModulo("registrazione_senza_tornei")
        if modulo == "anticheat":
            raise ErroreModulo("anticheat_senza_tornei" if _moduli.ANTICHEAT_DISPONIBILE else "anticheat_in_arrivo")
        if durata_s not in DURATE_S:
            raise ErroreModulo("durata_non_valida")
        self._accendi_modulo(modulo, self._ora() + durata_s, durata_s)

    def spegni(self, modulo: str) -> None:
        self.moduli.spegni(modulo)

    def spegni_tutto(self) -> None:
        """All'uscita dal programma: tutto spento (i pezzi già registrati restano sul disco)."""
        self.moduli.spegni_tutto()

    def _spento(self, modulo: str, motivo: str) -> None:
        torneo = self._consensi_server.pop(modulo, None)
        if torneo is not None and motivo != "scaduto":
            self._metti_in_coda((torneo, modulo))  # la persona ha spento: anche il servizio lo deve sapere (`revoca_pendenti`)
        if modulo == "registrazione":
            self._chiudi = True  # niente rete né ffmpeg qui (può essere il filo grafico): lo fa `chiudi_pendenti` in un filo di lavoro
        if modulo == "anticheat":
            self.esito_rapporto, self._ultimo_rapporto, self._rapporto_match = None, 0.0, None
        if modulo == "tornei":
            self._ferma_ricevitore()
            self._ferma_diretta()
            self.proposto = self.torneo = None
            self.match, self._classifica, self.avversario_id, self.dettagli = {}, None, None, None

    @staticmethod
    def _finiti_gestiti(programma) -> list[int]:
        try:
            return programma.imp.tornei_finiti_gestiti()
        except (AttributeError, OSError, ErroreImpostazioni):
            return []

    @staticmethod
    def _seguiti(programma) -> list[int]:
        try:
            return programma.imp.tornei_ac_seguiti()
        except (AttributeError, OSError, ErroreImpostazioni):
            return []

    def _build_ac(self, torneo: int) -> list[str]:
        try:
            return self.p.imp.build_ac(torneo)
        except (AttributeError, OSError, ErroreImpostazioni):
            return []

    def _togli_build(self, torneo: int) -> None:
        try:
            self.p.imp.imposta_build_ac(torneo, [])
        except (AttributeError, OSError, ErroreImpostazioni):
            pass

    def _segna_seguiti(self, ids) -> None:
        try:
            self.p.imp.imposta_tornei_ac_seguiti(ids)
        except (AttributeError, OSError, ErroreImpostazioni):
            pass

    def _segna_finito(self, torneo: int) -> None:
        try:
            self.p.imp.segna_torneo_finito(torneo)
        except (AttributeError, OSError, ErroreImpostazioni):
            pass  # senza disco il popup può rifarsi al prossimo avvio

    def _coda_salvata(self) -> list[tuple[int, str]]:
        try:
            return list(self.p.imp.revoche_in_coda())
        except (AttributeError, OSError, ErroreImpostazioni):
            return []

    def _salva_coda(self) -> None:
        try:
            self.p.imp.imposta_revoche_in_coda(self._da_revocare)
        except (AttributeError, OSError, ErroreImpostazioni):
            pass  # senza disco la coda vale solo finché il programma è aperto

    def _metti_in_coda(self, voce: tuple[int, str]) -> None:
        if voce not in self._da_revocare:
            self._da_revocare.append(voce)
            self._salva_coda()

    def revoca_pendenti(self) -> int:
        """
        Dice al servizio che la persona ha spento (rete: da un filo di lavoro). Ritorna quante revoche sono partite. Se il servizio non
        risponde (rete, 5xx, 401, 429) la revoca resta in coda e si riprova; la si lascia solo dopo la scadenza massima del consenso.
        """
        fatte = 0
        with self._lavoro:
            while self._da_revocare:
                voce = self._da_revocare[0]
                try:
                    self._servizio().ac_revoca(*voce)
                except ErroreServizio as errore:
                    if errore.stato == 0 or errore.stato >= 500 or errore.stato in (401, 429):
                        dal = self._revoca_dal.setdefault(voce, self._ora())
                        if self._ora() - dal < CONSENSO_MAX * 60:
                            break  # si riprova al prossimo giro
                self._da_revocare.pop(0)
                self._revoca_dal.pop(voce, None)
                self._salva_coda()
                fatte += 1
        return fatte

    def in_sospeso(self) -> bool:
        """C'è ancora qualcosa da chiudere o da dire al servizio (per il giro che gira anche a moduli spenti)."""
        return bool(self._chiudi or self._da_revocare or self._impronte_in_attesa)

    def chiudi_pendenti(self) -> int:
        """
        Da un filo di lavoro (mai il grafico): ferma ffmpeg se la registrazione si è spenta, manda le impronte che mancano e le revoche.
        Un errore del servizio non impedisce le revoche; esce alla fine (la parte non riuscita si riprova al prossimo giro).
        """
        errore: Exception | None = None
        with self._lavoro:
            if self._chiudi:
                self._chiudi = False
                try:
                    self.registrazione_ferma()
                except Exception as e:  # noqa: BLE001 - le revoche partono comunque
                    errore = e
            try:
                self._manda_impronte_in_attesa()
            except Exception as e:  # noqa: BLE001
                errore = errore or e
            fatte = self.revoca_pendenti()
        if errore is not None:
            raise errore
        return fatte

    def controlla(self) -> list[str]:
        """Ogni secondo o due: spegne i moduli scaduti. Ritorna quali si sono spenti ora."""
        return self.moduli.controlla()

    def indicatori(self) -> dict:
        """Per gli indicatori SEMPRE visibili: `{tornei: {stato, restante_s, scadenza}, registrazione: {…, in_corso}, anticheat: {…}}`."""
        fuori = {m: {"stato": self.moduli.stato(m), "restante_s": self.moduli.restante(m), "scadenza": self.moduli.scadenza(m)} for m in _moduli.MODULI}
        fuori["registrazione"]["in_corso"] = self.registrazione_in_corso()
        fuori["anticheat"]["disponibile"] = _moduli.ANTICHEAT_DISPONIBILE
        return fuori

    # ------------------------------------------------ torneo: elenco, codice, consenso del servizio
    def tornei_della_persona(self) -> list[dict]:
        """I tornei a cui la persona è iscritta (`GET /api/ac/tornei`)."""
        servizio = self._servizio()
        completo = getattr(servizio, "ac_tornei_completo", None)
        dati = completo() if completo else {"tornei": servizio.ac_tornei()}
        grezzi = dati.get("tornei") if isinstance(dati, dict) else None
        if not isinstance(grezzi, list) or len(grezzi) > 200:
            raise _non_valida()
        self.elenco = [torneo_valido(t) for t in grezzi]
        esclusi, chiusi, ora_server = flusso_valido(dati)
        self.flusso.aggiorna(self.elenco, esclusi, chiusi, ora_server)
        return self.elenco

    def scegli_torneo(self, torneo_id: int) -> dict:
        """Sceglie uno dei tornei dell'elenco: ritorna i suoi documenti da leggere. Errore: `nessun_torneo`."""
        if not self.moduli.acceso("tornei"):
            raise ErroreModulo("modulo_spento")
        trovato = next((t for t in self.elenco if t["id"] == torneo_id), None)
        if trovato is None:
            raise ErroreModulo("nessun_torneo")
        self.proposto = trovato
        return trovato

    def entra_con_codice(self, codice: str) -> dict:
        """Il codice del briefing: iscrive e dà i documenti del torneo. Errori: `codice_non_valido`, quelli del servizio (404, 429)."""
        if not self.moduli.acceso("tornei"):
            raise ErroreModulo("modulo_spento")
        pulito = (codice or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9-]{4,40}", pulito):
            raise ErroreModulo("codice_non_valido")
        r = self._servizio().ac_codice(pulito)
        t = r.get("torneo") if isinstance(r, dict) else None
        if not isinstance(t, dict):
            raise _non_valida()
        trovato = torneo_valido({"id": t.get("id"), "nome": t.get("nome"), "gioco": t.get("gioco"), "dichiarazione": r.get("dichiarazione")})
        self.elenco = [x for x in self.elenco if x["id"] != trovato["id"]] + [trovato]
        self.proposto = trovato
        return trovato

    def _consenso_server(self, modulo: str, torneo: dict, versione: str, scadenza_massima: float) -> float:
        """Dà il consenso al servizio per quel torneo e modulo. Ritorna la scadenza (la più vicina tra la nostra e la sua)."""
        if versione != torneo["dichiarazione"]["versione"]:
            raise ErroreModulo("documenti_non_accettati")
        minuti = int((scadenza_massima - self._ora()) // 60)
        if minuti < CONSENSO_MIN:
            raise ErroreModulo("durata_non_valida")
        minuti = min(minuti, CONSENSO_MAX)
        risposta = self._servizio().ac_consenso(torneo["id"], versione, modulo, minuti, False)
        server = epoca(risposta.get("scade_il") if isinstance(risposta, dict) else None)
        vecchio = self._consensi_server.get(modulo)
        if vecchio is not None and vecchio != torneo["id"]:
            self._metti_in_coda((vecchio, modulo))  # il consenso del torneo lasciato non resta acceso sul servizio
        self._consensi_server[modulo] = torneo["id"]
        return min(scadenza_massima, server)

    def conferma_torneo(self, versione: str) -> dict:
        """La persona ha letto e accettato i documenti del torneo (di quella `versione`): consenso al servizio per il modulo Tornei."""
        if self.proposto is None:
            raise ErroreModulo("nessun_torneo")
        scadenza = self.moduli.scadenza("tornei")
        if scadenza is None:
            raise ErroreModulo("modulo_spento")
        fine = self._consenso_server("tornei", self.proposto, versione, scadenza)
        if self.torneo is not None and self.torneo["id"] != self.proposto["id"]:
            self.moduli.spegni("registrazione")  # il consenso alla registrazione e la scelta del microfono valgono per UN torneo
            self.microfono_accettato = False
        self._accendi_modulo("tornei", fine, int(fine - self._ora()) + 1)
        self._ferma_diretta()
        self.torneo, self.proposto = self.proposto, None
        self.match, self._classifica, self.avversario_id, self.dettagli = {}, None, None, None
        return self.torneo

    def accendi_registrazione(self, versione: str, durata_s: int) -> None:
        """
        Accende la registrazione (documenti del programma e del torneo letti, «Accetto», durata). Serve il modulo Tornei con un torneo.
        Errori: `registrazione_senza_tornei`, `nessun_torneo`, `durata_non_valida`, `documenti_non_accettati`.
        """
        if not self.moduli.acceso("tornei"):
            raise ErroreModulo("registrazione_senza_tornei")
        if self.torneo is None:
            raise ErroreModulo("nessun_torneo")
        if durata_s not in DURATE_S:
            raise ErroreModulo("durata_non_valida")
        limite = min(self._ora() + durata_s, self.moduli.scadenza("tornei") or 0)
        fine = self._consenso_server("registrazione", self.torneo, versione, limite)
        self._accendi_modulo("registrazione", fine, durata_s)

    def accendi_anticheat(self, versione: str, durata_s: int) -> None:
        """
        Accende iYokai AC per il torneo scelto (documenti del programma e del torneo letti, «Accetto», durata). Serve il modulo Tornei con un
        torneo e il driver firmato. Errori: `anticheat_in_arrivo`, `anticheat_senza_tornei`, `nessun_torneo`, `durata_non_valida`, `documenti_non_accettati`.
        """
        if not _moduli.ANTICHEAT_DISPONIBILE:
            raise ErroreModulo("anticheat_in_arrivo")
        if not self.moduli.acceso("tornei"):
            raise ErroreModulo("anticheat_senza_tornei")
        if self.torneo is None:
            raise ErroreModulo("nessun_torneo")
        if durata_s not in DURATE_S:
            raise ErroreModulo("durata_non_valida")
        limite = min(self._ora() + durata_s, self.moduli.scadenza("tornei") or 0)
        fine = self._consenso_server("anticheat", self.torneo, versione, limite)
        self._accendi_modulo("anticheat", fine, durata_s)

    # ------------------------------------------------ iYokai AC: pulsante, avviso, rapporto
    def ac_attivo(self) -> bool:
        """Il modulo è acceso (consenso dato), il driver è firmato e siamo su Windows."""
        return _moduli.ANTICHEAT_DISPONIBILE and self.ac.disponibile and self.moduli.acceso("anticheat")

    def _serve_ac(self) -> None:
        if not _moduli.ANTICHEAT_DISPONIBILE:
            raise ErroreModulo("anticheat_in_arrivo")
        if not self.moduli.acceso("anticheat"):
            raise ErroreModulo("modulo_spento")

    def ac_stato(self) -> dict:
        """Per la pagina: `{pulsante: non_disponibile|avvia|riavvio_necessario|pronto, avviso: {azioni, scade_tra_s}|None, rapporto: ultimo esito|None}`."""
        if not self.ac_attivo():
            return {"pulsante": "non_disponibile", "avviso": None, "rapporto": None}
        return {"pulsante": self.ac.stato_pulsante(), "avviso": self.ac.avviso(), "rapporto": self.esito_rapporto}

    def ac_avvia(self) -> dict:
        """Il pulsante del torneo: il driver parte con Windows. Se serve un riavvio lo dice `ac_stato` (avviso). Fuori da Windows non fa niente."""
        self._serve_ac()
        if self.torneo is None:
            raise ErroreModulo("nessun_torneo")
        self.ac.avvia(self._servizio(), self.torneo["id"])
        return self.ac_stato()

    def ac_riavvio(self, scelta: str) -> dict:
        """«Riavvia ora» (`ora`), «tra 5 minuti» (`tra_5_minuti`) o `rimanda` (una sola volta: lo conta il servizio)."""
        self._serve_ac()
        azioni = {"ora": self.ac.riavvio_ora, "tra_5_minuti": self.ac.riavvio_tra_5_minuti, "rimanda": self.ac.rimanda_riavvio}
        if scelta not in azioni:
            raise ErroreModulo("richiesta_non_valida")
        torneo = self.torneo["id"] if self.torneo is not None else None
        azioni[scelta](servizio=self._servizio(), torneo=torneo)   # D210: il riavvio vuole la firma del bot
        return self.ac_stato()

    def ac_rapporto_ora(self) -> dict | None:
        """
        Manda il rapporto firmato per il match attivo, da un filo di lavoro (pipe e rete). Il nonce lo dà il bot, il testo del servizio parte
        tale e quale. Ritorna la risposta del bot: `{esito, ...}` oppure `{esito: "non_firmato", motivo}`. Fuori da Windows ritorna None.
        """
        self._serve_ac()
        match = self.match.get("id")
        if match is None:
            raise ErroreModulo("nessun_match")
        with self._lavoro:
            self._ultimo_rapporto, self._rapporto_match = self._ora(), match
            risposta = self.ac.invia_rapporto(self._servizio(), match)
        self.esito_rapporto = risposta if isinstance(risposta, dict) else None
        return self.esito_rapporto

    def modalita_torneo(self, torneo: int) -> bool:
        """
        Un torneo con l'AC è cominciato per questo PC (consenso dato): lo si segue anche dopo i riavvii. Ritorna True se per il torneo serve il
        permesso di amministratore e il programma non lo ha ancora: la finestra chiede `eleva_se_serve`.
        """
        if tornei_elevazione.serve_elevazione(True, tornei_elevazione.e_amministratore()):
            cartella_sicura.installazione_sicura()  # D198: se il programma non è installato in modo sicuro niente modalità torneo (`installazione_non_sicura`)
        self.flusso.seguiti.add(torneo)
        self._segna_seguiti(self.flusso.seguiti)
        return tornei_elevazione.serve_elevazione(True, tornei_elevazione.e_amministratore())

    @staticmethod
    def eleva_se_serve(seguiti, riavvia=None, amministratore=None, controllo=None) -> bool:
        """
        All'avvio e dopo il consenso: con un torneo in corso e senza permessi il programma si rilancia con `runas` (poi esce). Prima di `runas`, e di
        nuovo da elevati all'avvio, la cartella del programma si controlla (D198): errore `installazione_non_sicura`, e `runas` non parte.
        """
        if not seguiti:
            return False
        e_admin = tornei_elevazione.e_amministratore() if amministratore is None else amministratore
        if tornei_elevazione.e_windows() or controllo is not None:
            (controllo or cartella_sicura.installazione_sicura)()
        if not tornei_elevazione.serve_elevazione(True, e_admin):
            return False
        return (riavvia or tornei_elevazione.riavvia_elevato)(["gui", "--nascosto"])

    def pacchetti_dovuti(self) -> list[int]:
        """I tornei seguiti per cui il pacchetto AC non è ancora stato scaricato, a programma elevato (l'installazione lo vuole)."""
        if not tornei_elevazione.e_amministratore():
            return []
        return [t for t in sorted(self.flusso.seguiti) if not self._build_ac(t)]

    def installa_pacchetto(self, torneo: int, cartella=None, scarica=None, installa=None) -> list[str]:
        """
        Scarica e installa il pacchetto AC di questo torneo. Solo da un filo di lavoro e solo da elevati. Tutto avviene in una cartella casuale di
        `%ProgramData%\\iYokai\\AC\\pacchetto` (solo SYSTEM e Administrators): mai nel %TEMP% dell'utente. Manifesto firmato, SHA di ogni file
        dopo il download e dopo l'estrazione; la cartella si cancella sempre, anche se l'installazione non riesce. Le impronte ricevute si
        ricordano per la pulizia finale. Errori: `serve_amministratore`, `cartella_non_sicura`, quelli del pacchetto e del servizio.
        """
        if not tornei_elevazione.e_amministratore() and tornei_elevazione.e_windows():
            raise ErroreModulo("serve_amministratore")
        with self._lavoro:
            lavoro = cartella or cartella_sicura.crea_cartella_di_lavoro("pacchetto")
            try:
                pronto = (scarica or tornei_pacchetto.scarica_pacchetto)(self._servizio(), self.ac, torneo, lavoro)
                self.p.imp.imposta_build_ac(torneo, pronto["build"])
                (installa or tornei_pacchetto.installa)(pronto["file"][0], pronto["contenuto"])
            finally:
                cartella_sicura.togli_lavoro(lavoro)
        return pronto["build"]

    # ------------------------------------------------ registrazione cifrata dell'intera sessione (D197)
    def sessione_in_corso(self) -> bool:
        return self._sessione_reg is not None and self._sessione_reg.attiva()

    def _torneo_in_corso_con_ac(self) -> dict | None:
        adesso = self.flusso.adesso()
        for t in self.elenco:
            inizio = t.get("inizio_previsto")
            if t["id"] in self.flusso.seguiti and t.get("ac_richiesto") and inizio is not None and inizio <= adesso:
                return t
        return None

    def sessione_aggiorna(self) -> None:
        """
        Dall'inizio del torneo con l'AC, con la registrazione accesa (consenso della persona e del servizio), registra tutta la sessione:
        cifra i pezzi chiusi e li manda al servizio. Dopo un riavvio la sessione riprende dall'ultimo pezzo. Senza torneo in corso riprende
        solo ciò che era rimasto da caricare. Chiamata dal giro di lavoro (`tick`, con `_lavoro`).
        """
        torneo = self._torneo_in_corso_con_ac()
        if torneo is not None and self.moduli.acceso("registrazione"):
            if self._sessione_reg is None or self._sessione_reg.torneo_id != torneo["id"]:
                self._sessione_reg = self._nuova_sessione(torneo["id"])
            if not self._sessione_reg.chiusa():
                if not self._sessione_reg.attiva():
                    self._avvia_sessione(self._sessione_reg)
                self._sessione_reg.tick()
            return
        if self.sessione_in_corso():
            return  # un torneo senza moduli accesi: si lascia andare, si chiude con la fine (`flusso_fine`)
        self._riprendi_sessioni_rimaste()

    def _base_sessioni(self) -> Path:
        """
        Dove sta la registrazione della sessione. Da elevati MAI una cartella che l'utente può scrivere (giunzioni e collegamenti scambiati mentre
        ffmpeg scrive o il programma cancella): la cartella sicura `%ProgramData%\\iYokai\\AC\\sessioni`. Da utente normale il disco scelto per il buffer.
        """
        if tornei_elevazione.e_windows() and tornei_elevazione.e_amministratore():
            return cartella_sicura.cartella_dati("sessioni")
        return Path(self.p.clip_base_buffer())

    def _nuova_sessione(self, torneo_id: int):
        strumenti = self.p.clip_strumenti()
        return tornei_sessione.SessioneRegistrata(self._base_sessioni(), self._servizio, torneo_id, strumenti.ffmpeg, spazio=self.p._spazio_libero, ora=self._ora)

    def _avvia_sessione(self, sessione) -> None:
        i = self.p.imp.clip()
        codificatore = clip.scegli_codificatore(self.p.clip_strumenti().codificatori(), i["codificatore"])
        sessione.avvia(codificatore, i["audio_pc"] or None, i["fonte"], i["monitor"], self.p.imp.tornei()["tetto_gb"])  # niente microfono: la sessione intera è solo schermo e gioco

    def sessione_chiudi(self, torneo: int) -> dict | None:
        """Fine del torneo: ferma, cifra l'ultimo pezzo, carica quanto manca e chiude la sessione. Mai un errore verso la persona: si riprova dopo."""
        with self._lavoro:
            sessione = self._sessione_reg if self._sessione_reg is not None and self._sessione_reg.torneo_id == torneo else self._sessione_rimasta(torneo)
            if sessione is None:
                return None
            try:
                esito = sessione.chiudi()
                sessione.ripulisci()
                return esito
            except Exception:  # noqa: BLE001 - rete assente o servizio che non risponde: i pezzi restano cifrati e si riprendono al prossimo avvio
                return None
            finally:
                if sessione is self._sessione_reg:
                    self._sessione_reg = None

    def _sessione_rimasta(self, torneo: int):
        cartella = self._base_sessioni() / tornei_sessione.CARTELLA / f"torneo_{torneo}"
        return self._nuova_sessione(torneo) if (cartella / "sessione.json").is_file() else None

    def _riprendi_sessioni_rimaste(self) -> None:
        """Dopo il riavvio o a torneo finito: i pezzi cifrati non ancora arrivati si caricano; quando è tutto lì la sessione si chiude e si toglie."""
        radice = self._base_sessioni() / tornei_sessione.CARTELLA
        if not radice.is_dir() or self._ora() - self._ultima_ripresa < INTERVALLO_FLUSSO_S:
            return
        self._ultima_ripresa = self._ora()
        for c in sorted(radice.glob("torneo_*")):
            if not c.name[7:].isdigit() or not (c / "sessione.json").is_file():
                continue
            torneo = int(c.name[7:])
            if torneo in self.flusso.seguiti and self.moduli.acceso("registrazione"):
                continue  # è in corso: ci pensa `sessione_aggiorna`
            sessione = self._nuova_sessione(torneo)
            sessione.scarta_corse()  # senza la chiave i pezzi in chiaro rimasti non si possono cifrare: non devono restare sul disco
            sessione.chiudi()
            sessione.ripulisci()

    def invia_overlay(self, pid_di=None) -> dict | None:
        """
        In modalità torneo: l'inventario delle finestre sopra il gioco (`ac_overlay`, formato convalidato dal servizio) va al servizio con
        `ClientAc.giro_overlay`. Solo per i tornei seguiti; fuori da Windows non fa niente. Ritorna la risposta del servizio o None.
        """
        if not self.ac.disponibile or not self.flusso.seguiti:
            return None
        if pid_di is None and not tornei_elevazione.e_windows():
            return None
        for torneo in self.elenco:
            if torneo["id"] in self.flusso.seguiti:
                pid = (pid_di or tornei_elevazione.pid_del_gioco)(torneo["gioco"])
                return self.ac.giro_overlay(pid, True)
        return None

    def invia_input(self, avvia=None) -> bool:
        """
        In modalità torneo: un giro su tempi e movimento di mouse e controller (`ac_input`, mai la tastiera) va al servizio con
        `ClientAc.giro_input`. Dura 10 secondi, perciò gira in un filo a parte e mai due insieme. Solo per i tornei seguiti; fuori da
        Windows non fa niente. L'ultimo errore resta in `errore_input`: è un segnale debole, non blocca il torneo.
        """
        if not self.ac.disponibile or not self.flusso.seguiti:
            return False
        if avvia is None and not tornei_elevazione.e_windows():
            return False
        if not self._input_in_corso.acquire(blocking=False):
            return False

        def lavoro():
            try:
                self.ac.giro_input()
                self.errore_input = None
            except Exception as e:  # noqa: BLE001 - si tiene per la finestra; il giro dopo riprova
                self.errore_input = e
            finally:
                self._input_in_corso.release()

        (avvia or (lambda f: threading.Thread(target=f, name="ac-input", daemon=True).start()))(lavoro)
        return True

    def invia_schermi(self, avvia=None, modulo=None) -> bool:
        """
        In modalità torneo: come rispondono i monitor sul canale DDC (`ac_schermi`, sola lettura) va al servizio. Il DDC è lento e può
        dare fastidio al gioco: si legge all'inizio e poi solo se cambiano gli schermi collegati. Segnale debole, non blocca il torneo.
        """
        if not self.ac.disponibile or not self.flusso.seguiti:
            return False
        if modulo is None:
            if not tornei_elevazione.e_windows():
                return False
            from . import ac_schermi as modulo
        if not self._schermi_in_corso.acquire(blocking=False):
            return False

        def lavoro():
            try:
                collegati = modulo.collegati()
                if collegati != self._schermi_mandati:
                    if self._schermi_letti is None or self._schermi_letti[0] != collegati:
                        self._schermi_letti = (collegati, modulo.raccogli())
                    self.ac.schermi(self._schermi_letti[1])      # se il servizio rifiuta (torneo non ancora aperto) si rimanda, senza rileggere
                    self._schermi_mandati = collegati
                self.errore_schermi = None
            except Exception as e:  # noqa: BLE001 - si tiene per la finestra; il giro dopo riprova
                self.errore_schermi = e
            finally:
                self._schermi_in_corso.release()

        (avvia or (lambda f: threading.Thread(target=f, name="ac-schermi", daemon=True).start()))(lavoro)
        return True

    def flusso_eventi(self) -> list[dict]:
        """Gli eventi del flusso per la finestra: riavvio a 5 minuti, uscita dal torneo, torneo finito (D197)."""
        return self.flusso.prendi_eventi()

    def flusso_rimanda(self) -> dict | None:
        return self.flusso.rimanda_riavvio()

    def flusso_fine(self, torneo: int) -> list[str]:
        """Dopo il popup «Il torneo è finito»: pulizia dell'AC e riavvio. Il modulo AC si spegne: non serve più."""
        self.sessione_chiudi(torneo)  # prima della pulizia: ultimo pezzo, caricamento e chiusura; se non riesce si riprende dopo il riavvio
        cartella_sicura.togli_cartelle_di_lavoro()  # pacchetto e copia di ffmpeg: via a fine torneo, comunque vada
        try:
            passi = self.flusso.conferma_fine(torneo)
        except ErroreRapportoPulizia:  # pulizia fatta, rapporto da rimandare: il torneo è chiuso e il modulo si spegne comunque
            if self.moduli.acceso("anticheat"):
                self.spegni("anticheat")
            raise
        if self.moduli.acceso("anticheat"):
            self.spegni("anticheat")
        return passi

    def _rapporto_dovuto(self) -> bool:
        match = self.match.get("id")
        return (self.ac_attivo() and match is not None
                and (match != self._rapporto_match or self._ora() - self._ultimo_rapporto >= INTERVALLO_RAPPORTO_S))

    # ------------------------------------------------ match e classifica
    def match_corrente(self) -> dict:
        """Il match attivo del torneo scelto (o `{}`), e subito si agisce: la registrazione parte e si ferma, si cerca il punteggio."""
        if self.torneo is None:
            raise ErroreModulo("nessun_torneo")
        self.tornei_della_persona()
        mio = next((t for t in self.elenco if t["id"] == self.torneo["id"]), None)
        attivo = mio["match_attivo"] if mio else None
        self.match = {"id": attivo} if attivo is not None else {}
        if attivo is not None:
            if attivo != self.ultimo_match:  # un match nuovo: il punteggio e l'avversario di prima non valgono più
                self.punteggio_inviato = self.finale_in_attesa = self.errore_punteggio = self.avversario_id = self.dettagli = None
                self._ultimi_dettagli = 0.0
            self.ultimo_match = attivo
            self._leggi_dettagli(attivo)
        self._segui()
        return self.match

    def classifica(self, forza: bool = False) -> dict | None:
        """
        La classifica del torneo (righe con id, nome, giocati, vittorie, pareggi, sconfitte, punti, differenza). In diretta (SSE) quando il
        servizio la dà; se la diretta non c'è o cade, al massimo ogni 30 secondi con l'ETag (304: non è cambiata).
        """
        if self.torneo is None:
            raise ErroreModulo("nessun_torneo")
        self._avvia_diretta()
        if not forza and self._classifica is not None and (self._diretta_viva() or self._ora() - self._ultima_classifica < INTERVALLO_CLASSIFICA_S):
            return self._classifica
        etag = None if forza or self._classifica is None else self._classifica.get("etag")
        dati = self._servizio().ac_classifica(self.torneo["id"], etag if isinstance(etag, str) else None)
        if dati is not None:
            self._classifica = self._classifica_valida(dati)
        self._ultima_classifica = self._ora()
        return self._classifica

    @staticmethod
    def _classifica_valida(dati) -> dict:
        if not isinstance(dati, dict) or not isinstance(dati.get("righe"), list):
            raise _non_valida()
        return dati

    def _diretta_viva(self) -> bool:
        return self._diretta is not None and self._diretta.is_alive()

    def _avvia_diretta(self) -> None:
        """La classifica in tempo reale in un filo suo. Se non parte o cade, `classifica()` torna al polling con ETag."""
        if self._diretta_viva() or self._ora() < self._diretta_riprova or self.torneo is None:
            return
        torneo_id, servizio, fermati = self.torneo["id"], self._servizio(), threading.Event()
        ultimo = (self._classifica or {}).get("etag")

        def lavoro() -> None:
            try:
                servizio.ac_diretta(torneo_id, lambda d: self._evento_diretta(torneo_id, d), ultimo if isinstance(ultimo, str) else None, fermati)
            except (ErroreServizio, ErroreModulo):
                pass  # si resta sul polling
            finally:
                self._diretta_riprova = self._ora() + RIPROVA_DIRETTA_S

        self._diretta_ferma = fermati
        self._diretta = threading.Thread(target=lavoro, name="tornei-diretta", daemon=True)
        self._diretta.start()

    def _evento_diretta(self, torneo_id: int, dati: dict) -> None:
        if self.torneo is None or self.torneo["id"] != torneo_id:
            return
        self._classifica, self._ultima_classifica = self._classifica_valida(dati), self._ora()

    def _ferma_diretta(self) -> None:
        if self._diretta_ferma is not None:
            self._diretta_ferma.set()
        self._diretta = self._diretta_ferma = None
        self._diretta_riprova = 0.0

    def _leggi_dettagli(self, match_id: int, forza: bool = False) -> None:
        """
        Gli avversari, la regola del microfono e la fine vera della finestra di revisione dal servizio (D167): niente ID a mano. Senza rete
        o con un servizio che non li dà, si resta sulle regole prudenti (microfono come sceglie la persona, `RETENZIONE_GIORNI`).
        """
        if not forza and self._ora() - self._ultimi_dettagli < INTERVALLO_DETTAGLI_S:
            return  # anche dopo un errore: niente richiesta a ogni giro
        self._ultimi_dettagli = self._ora()
        try:
            dati = self._servizio().ac_match(int(match_id))
            self.dettagli = self._dettagli_validi(dati, int(match_id))
        except ErroreServizio:
            return
        avversari = self.dettagli["avversari"]
        if avversari and self.avversario_id is None:
            self.avversario_id = int(avversari[0]["id"])
            if self.finale_in_attesa is not None:
                dati_finale, self.finale_in_attesa = self.finale_in_attesa, None
                self._punteggio_ufficiale(dati_finale)
        archivio = self.archivio()
        manifesto = archivio.leggi(str(match_id))
        if manifesto is not None:
            fino = self.dettagli["revisione_fino"]
            attuale = manifesto.get("finestra_fino")
            definitiva = self.dettagli["revisione"]["definitiva"]
            if not isinstance(attuale, (int, float)) or definitiva or fino > attuale:
                archivio.segna(str(match_id), finestra_fino=fino)  # a torneo chiuso la data vera; prima, mai più corta di prima

    def _dettagli_validi(self, dati, match_id: int) -> dict:
        if not isinstance(dati, dict) or dati.get("match") != match_id or dati.get("microfono") not in MICROFONI:
            raise _non_valida()
        avversari = dati.get("avversari")
        revisione = dati.get("revisione")
        if not isinstance(avversari, list) or not isinstance(revisione, dict):
            raise _non_valida()
        voci = []
        for a in avversari[:50]:
            if not isinstance(a, dict) or not re.fullmatch(r"\d{15,20}", str(a.get("id", ""))):
                raise _non_valida()
            voci.append({"id": str(a["id"]), "nome": _testo(a.get("nome", ""), 40, False)})
        return {
            "match": match_id, "microfono": dati["microfono"], "avversari": voci, "previsto_il": dati.get("previsto_il"),
            "revisione": {"giorni": revisione.get("giorni"), "definitiva": bool(revisione.get("definitiva"))},
            "revisione_fino": epoca(revisione.get("fine")),
        }

    def nome_avversario(self) -> str:
        """Il nome visibile dell'avversario per la pagina, o `""` se il servizio non l'ha dato."""
        if self.dettagli and self.avversario_id is not None:
            return next((a["nome"] for a in self.dettagli["avversari"] if a["id"] == str(self.avversario_id)), "")
        return ""

    def regolamento(self) -> str:
        """Il testo del regolamento: il documento «regolamento» del torneo, altrimenti le sue regole."""
        if self.torneo is None:
            return ""
        for d in self.torneo["dichiarazione"]["documenti"]:
            if d["tipo"] == "regolamento":
                return d["testo"]
        return self.torneo["regole"]

    def fonte_ufficiale(self) -> bool:
        """Il gioco del torneo manda il punteggio da solo (oggi: CS2)."""
        return bool(self.torneo and _GIOCO_CS2.search(self.torneo["gioco"]))

    def _segui(self) -> None:
        if self.match and self.moduli.acceso("registrazione") and not self.registrazione_in_corso() and not self.sessione_in_corso() \
                and self.archivio().leggi(str(self.match["id"])) is None:  # con la sessione intera il match è già dentro
            self.registrazione_avvia(self.match["id"], self.microfono_accettato)
        if not self.match and self.registrazione_in_corso():
            self.registrazione_ferma()
        if self.match and self.fonte_ufficiale() and self._ricevitore is None and self.punteggio_inviato is None:
            self._avvia_ricevitore()
        if not self.match or self.punteggio_inviato is not None:
            self._ferma_ricevitore()  # il punteggio è partito (o il match è chiuso): non si ascolta più

    # ------------------------------------------------ registrazione
    def registrazione_in_corso(self) -> bool:
        return self._registrazione is not None and self._registrazione.attiva()

    def registrazione_avvia(self, match_id: int, microfono_accettato: bool = False) -> None:
        """
        Parte la registrazione del match (ffmpeg, pezzi sul PC). Il microfono solo se la persona l'ha scelto e l'ha impostato nelle
        clip. Errori: `registrazione_spenta`, `ffmpeg_mancante`, `solo_windows`, `spazio_insufficiente`, `tetto_registrazioni`.
        """
        with self._lavoro:
            self._avvia_registrazione(match_id, microfono_accettato)

    def _avvia_registrazione(self, match_id: int, microfono_accettato: bool) -> None:
        if not self.moduli.acceso("registrazione"):
            raise ErroreModulo("registrazione_spenta")
        i = self.p.imp.clip()
        regola = self.dettagli["microfono"] if self.dettagli and self.dettagli["match"] == match_id else "facoltativo"
        # il microfono solo con la scelta della persona (consenso); «vietato» lo spegne sempre; con «richiesto» e senza scelta si registra
        # senza microfono e decidono i moderatori (la pagina mostra la regola)
        usa_microfono = bool(i["microfono"] and microfono_accettato and regola != "vietato")
        fino = self.dettagli["revisione_fino"] if self.dettagli and self.dettagli["match"] == match_id else self._ora() + RETENZIONE_GIORNI * 86400
        strumenti = self.p.clip_strumenti()
        codificatore = clip.scegli_codificatore(strumenti.codificatori(), i["codificatore"])
        audio_pc = i["audio_pc"] or None
        if self._registrazione is None:
            self._registrazione = Registrazione(self.archivio(), strumenti.ffmpeg, spazio=self.p._spazio_libero, ora=self._ora)
        self._registrazione.avvia(
            str(match_id), str(self.torneo["id"]) if self.torneo else "", codificatore, DURATA_STIMATA_S, fino, None,
            audio_pc, i["microfono"] or None if usa_microfono else None, i["fonte"], i["monitor"], None, self.p.imp.tornei()["tetto_gb"],
        )

    def registrazione_ferma(self) -> None:
        with self._lavoro:
            if self._registrazione is not None and self._registrazione.match_id:
                match_id = self._registrazione.match_id
                self._impronte_in_attesa.add(str(match_id))  # se l'invio fallisce si riprova (il processo è comunque fermo)
                self._registrazione.ferma()
            self._manda_impronte_in_attesa()

    def _manda_impronte(self, match_id: str) -> None:
        tornei_registrazione.invia_impronte(self.archivio(), match_id, self._servizio())

    def _manda_impronte_in_attesa(self) -> None:
        for match_id in sorted(self._impronte_in_attesa):
            self._manda_impronte(match_id)
            manifesto = self.archivio().leggi(match_id)
            if manifesto is None or all(p.get("impronta_inviata") for p in manifesto["pezzi"]):
                self._impronte_in_attesa.discard(match_id)

    def tick(self) -> None:
        """
        Ogni pochi secondi: chiude i pezzi finiti e ne manda le impronte; ogni minuto chiede se il servizio vuole una registrazione. Se il giro
        di prima è ancora in corso (rete lenta) questo salta: mai due fili sulla stessa registrazione, mai la stessa impronta due volte.
        """
        if not self._lavoro.acquire(blocking=False):
            return
        try:
            errore = None
            if self._registrazione is not None and self._registrazione.match_id and not self._chiudi:
                self._registrazione.tick()
                self._manda_impronte(self._registrazione.match_id)
            if self.in_sospeso():
                try:
                    self.chiudi_pendenti()
                except Exception as e:  # noqa: BLE001 - il resto del giro va avanti; l'errore esce alla fine
                    errore = e
            if self.moduli.acceso("registrazione") and self._ora() - self._ultime_richieste >= INTERVALLO_RICHIESTE_S:
                self._ultime_richieste = self._ora()
                self.controlla_richieste()
            if (self.flusso.seguiti or self.moduli.acceso("tornei")) and self._ora() - self._ultimo_flusso >= INTERVALLO_FLUSSO_S:  # dopo il riavvio i moduli sono spenti ma il torneo no
                self._ultimo_flusso = self._ora()
                try:
                    self.tornei_della_persona()
                except Exception as e:  # noqa: BLE001 - l'errore esce alla fine del giro
                    errore = errore or e
            if self.flusso.seguiti and self._ora() - self._ultimo_overlay >= INTERVALLO_OVERLAY_S:
                self._ultimo_overlay = self._ora()
                try:
                    self.invia_overlay()
                except Exception as e:  # noqa: BLE001 - l'errore esce alla fine del giro; l'inventario è un segnale debole, non blocca il torneo
                    errore = errore or e
            if self.flusso.seguiti and self._ora() - self._ultimo_input >= INTERVALLO_INPUT_S:
                self._ultimo_input = self._ora()
                self.invia_input()
                self.invia_schermi()
            try:
                self.sessione_aggiorna()
            except Exception as e:  # noqa: BLE001 - l'errore esce alla fine del giro; i pezzi restano cifrati sul disco e si riprende
                errore = errore or e
            if self._rapporto_dovuto():  # ogni inizio di match e poi ogni 5 minuti; il giro non si ripete se la prima volta va male
                try:
                    self.ac_rapporto_ora()
                except Exception as e:  # noqa: BLE001 - l'errore esce alla fine del giro
                    errore = errore or e
            if errore is not None:
                raise errore
        finally:
            self._lavoro.release()

    def controlla_richieste(self) -> int:
        """Per ogni registrazione chiusa e non ancora caricata: c'è una richiesta del servizio? Si ricorda nel manifesto. Ritorna quante."""
        archivio, trovate = self.archivio(), 0
        for m in [m for m in archivio.elenco() if m.get("stato") == "chiusa" and not m.get("completata")][:MAX_RICHIESTE_PER_GIRO]:
            if self.controlla_richiesta(m["match_id"], archivio):
                trovate += 1
        return trovate

    def controlla_richiesta(self, match_id: str, archivio: Archivio | None = None) -> dict | None:
        """La richiesta del servizio per quel match (di un moderatore o del regolamento), salvata nel manifesto. `None` se non c'è."""
        archivio = archivio or self.archivio()
        manifesto = archivio.leggi(match_id)
        if manifesto is None:
            return None
        self._leggi_dettagli(int(match_id), forza=True)  # la finestra di revisione vera (si sposta finché il torneo è aperto)
        r = self._servizio().ac_richiesta(int(match_id))
        if r is None:
            return manifesto.get("richiesta")
        if r.get("stato") not in ("in_attesa", "completata", "segnalata"):
            raise _non_valida()
        richiesta = {"stato": r["stato"], "scadenza": epoca(r.get("scade_il")), "motivo": str(r.get("motivo") or "")[:200], "problema": str(r.get("problema") or "")[:20]}
        archivio.segna(match_id, richiesta=richiesta, **({"completata": True} if r["stato"] == "completata" else {}))
        return richiesta

    def carica(self, match_id: str, avanzamento=None, fermati=None) -> dict:
        """Carica i pezzi della registrazione (solo con una richiesta in attesa). Errori: `registrazione_spenta`, `nessuna_richiesta`, quelli di `carica`."""
        if not self.moduli.acceso("registrazione"):
            raise ErroreClip("registrazione_spenta")
        archivio = self.archivio()
        manifesto = archivio.leggi(match_id)
        richiesta = manifesto.get("richiesta") if manifesto else None
        if not richiesta or richiesta.get("stato") != "in_attesa":
            raise ErroreClip("nessuna_richiesta")
        return tornei_registrazione.carica(archivio, match_id, self._servizio(), avanzamento, fermati)

    def registrazioni(self) -> list[dict]:
        """Le registrazioni su questo PC: `{match_id, stato, pezzi, caricati, byte, finestra_fino, protetta, richiesta}` (per la pagina)."""
        a = self.archivio()
        return [
            {
                "match_id": m["match_id"], "stato": m.get("stato"), "pezzi": len(m["pezzi"]), "caricati": sum(1 for p in m["pezzi"] if p.get("caricato")),
                "byte": sum(int(p.get("byte") or 0) for p in m["pezzi"]), "finestra_fino": m.get("finestra_fino"), "protetta": a.protetta(m),
                "richiesta": m.get("richiesta"),
            }
            for m in a.elenco()
        ]

    def elimina_registrazione(self, match_id: str) -> None:
        """Errori: `registrazione_protetta` (prima della fine della finestra di revisione o con una richiesta aperta)."""
        self.archivio().elimina(match_id)

    def ripulisci(self) -> list[str]:
        return self.archivio().ripulisci()

    # ------------------------------------------------ punteggio
    def configurazione_gsi(self) -> tuple[str, str]:
        """(nome del file, testo) della configurazione del gioco per mandare lo stato qui. Porta e token si scelgono la prima volta."""
        import random

        i = self.p.imp.tornei()
        porta = i["gsi_porta"] or random.SystemRandom().randint(49152, 65000)
        token = i["gsi_token"] or tornei_punteggio.token_nuovo()
        if (porta, token) != (i["gsi_porta"], i["gsi_token"]):
            self.p.imp.imposta_tornei(gsi_porta=porta, gsi_token=token)
        return "gamestate_integration_iyokai.cfg", tornei_punteggio.testo_configurazione_gsi(porta, token)

    def _avvia_ricevitore(self) -> None:
        self.configurazione_gsi()
        i = self.p.imp.tornei()
        self.errore_punteggio = None
        try:
            self._ricevitore = self._ricevitore_di(i["gsi_token"], self._punteggio_ufficiale, i["gsi_porta"])
            self._ricevitore.avvia()
        except OSError:
            self._ricevitore = None
            self.errore_punteggio = "gsi_porta_occupata"

    def _ferma_ricevitore(self) -> None:
        ricevitore, self._ricevitore = self._ricevitore, None
        if ricevitore is not None:
            ricevitore.ferma()

    def _mio_id(self) -> int:
        return int(self._servizio().io()["utente"])

    def imposta_avversario(self, avversario: str) -> None:
        """L'id Discord dell'avversario a mano: serve solo se il servizio non ha dato i dettagli del match. Se un punteggio del gioco aspettava, parte ora."""
        testo = str(avversario).strip()
        if not re.fullmatch(r"\d{15,20}", testo):
            raise ErroreModulo("avversario_non_valido")
        self.avversario_id = int(testo)
        if self.finale_in_attesa is not None:
            dati, self.finale_in_attesa = self.finale_in_attesa, None
            self._punteggio_ufficiale(dati)

    def _punteggio_ufficiale(self, dati: dict) -> None:
        """Dal ricevitore (un altro filo): il gioco dice che la partita è finita; il servizio riceve il punteggio con le due squadre."""
        if not self.match or not self.moduli.acceso("tornei"):
            return
        if self.avversario_id is None:
            self.finale_in_attesa, self.errore_punteggio = dati, "avversario_sconosciuto"
            return
        try:
            mio, loro = self._mio_id(), self.avversario_id
            squadre = {dati["lato"]: mio, ("t" if dati["lato"] == "ct" else "ct"): loro}
            self._servizio().ac_risultato_ufficiale(self.match["id"], dati["nome_fonte"], dati["payload"], squadre)
            self.punteggio_inviato, self.errore_punteggio = {"fonte": "ufficiale", "mio": dati["mio"], "avversario": dati["avversario"]}, None
        except (ErroreServizio, ErroreModulo) as errore:
            self.errore_punteggio = errore.codice

    def punteggio_manuale(self, mio, avversario, screenshot: str) -> dict:
        """
        Il capitano scrive il punteggio e incolla l'indirizzo della schermata (un allegato di Discord); l'avversario poi conferma.
        Errori: `punteggio_non_valido`, `nessun_match`, `avversario_sconosciuto`, `screenshot_non_valido`.
        """
        if not self.ultimo_match:
            raise ErroreModulo("nessun_match")
        if self.avversario_id is None:
            raise ErroreModulo("avversario_sconosciuto")
        a, b = tornei_punteggio.punteggio_valido(mio, avversario)
        esito = self._servizio().ac_risultato_capitano(self.ultimo_match, {str(self._mio_id()): a, str(self.avversario_id): b}, screenshot)
        self.punteggio_inviato = {"fonte": "capitano", "mio": a, "avversario": b}
        return esito

    def punteggio_conferma(self) -> dict:
        if not self.ultimo_match:
            raise ErroreModulo("nessun_match")
        return self._servizio().ac_risultato_conferma(self.ultimo_match)

    def punteggio_contesta(self, motivo: str) -> dict:
        if not self.ultimo_match:
            raise ErroreModulo("nessun_match")
        if not motivo.strip():
            raise ErroreModulo("motivo_mancante")
        return self._servizio().ac_risultato_contesta(self.ultimo_match, motivo.strip())


nativo.usa(globals(), "epoca", "dichiarazione_valida", "torneo_valido", "flusso_valido", errore=ErroreServizio)
