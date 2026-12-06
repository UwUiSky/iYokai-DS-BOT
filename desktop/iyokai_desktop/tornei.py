"""
desktop/iyokai_desktop/tornei.py
================================
Il modulo Tornei del Desktop (D166): accensione con consenso (documenti da leggere e accettare a ogni volta), codice del torneo,
match corrente, classifica, registrazione integrale della partita (pezzi che restano sul PC, impronte al servizio, caricamento
solo a richiesta) e punteggio (fonte ufficiale o capitano). Tutto spento di base, spento da solo alla scadenza, niente di
nascosto: lo stato per gli indicatori sempre visibili è `indicatori()`. L'anticheat non fa niente (in arrivo).
Funzioni coperte: SPEC D.17
Dipende da: moduli.py, tornei_registrazione.py, tornei_punteggio.py, servizio.py
"""

from __future__ import annotations

import re
import time
from pathlib import Path

from . import clip, moduli as _moduli, tornei_punteggio, tornei_registrazione
from .clip import ErroreClip
from .moduli import DURATE_S, GestoreModuli, ErroreModulo
from .servizio import ErroreServizio
from .tornei_registrazione import Archivio, Registrazione

_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_TIPO = re.compile(r"^[a-z0-9_.-]{1,40}$")
_VERSIONE = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")
MAX_DOCUMENTI, MAX_TESTO_DOCUMENTO, MAX_REGOLAMENTO = 10, 300_000, 100_000
STATI_MATCH = ("in_attesa", "in_corso", "finito")
INTERVALLO_RICHIESTA_S = 30  # ogni quanto si chiede al servizio se un moderatore vuole la registrazione


def _non_valida() -> ErroreServizio:
    return ErroreServizio("risposta_non_valida")


def _testo(valore, massimo: int, obbligatorio: bool = True) -> str:
    if not isinstance(valore, str) or (obbligatorio and not valore.strip()):
        raise _non_valida()
    return valore[:massimo]


def documenti_validi(grezzi) -> list[dict]:
    """I documenti dal servizio, puliti: `[{tipo, versione, titolo, testo}]`. Testo solo semplice (si mostra come testo, mai come HTML)."""
    if not isinstance(grezzi, list) or not 0 < len(grezzi) <= MAX_DOCUMENTI:
        raise _non_valida()
    puliti = []
    for d in grezzi:
        if not isinstance(d, dict) or not _TIPO.match(str(d.get("tipo", ""))) or not _VERSIONE.match(str(d.get("versione", ""))):
            raise _non_valida()
        puliti.append({"tipo": d["tipo"], "versione": str(d["versione"]), "titolo": _testo(d.get("titolo"), 200), "testo": _testo(d.get("testo"), MAX_TESTO_DOCUMENTO)})
    return puliti


def match_valido(grezzo) -> dict:
    """Il match corrente dal servizio, pulito."""
    if not isinstance(grezzo, dict):
        raise _non_valida()
    m = grezzo.get("match") if isinstance(grezzo.get("match"), dict) else None
    if m is None:
        return {}
    if not _ID.match(str(m.get("id", ""))) or m.get("stato") not in STATI_MATCH:
        raise _non_valida()
    reg = m.get("registrazione") if isinstance(m.get("registrazione"), dict) else {}
    pun = m.get("punteggio") if isinstance(m.get("punteggio"), dict) else {}

    def numero(v):
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else None

    avversari = m.get("avversari")
    return {
        "id": str(m["id"]), "stato": m["stato"], "turno": str(m.get("turno") or "")[:60], "inizio": numero(m.get("inizio")),
        "avversari": [str(a)[:60] for a in avversari[:20]] if isinstance(avversari, list) else [],
        "registrazione": {
            "attiva": bool(reg.get("attiva")), "microfono": bool(reg.get("microfono")), "carica_sempre": bool(reg.get("carica_sempre")),
            "durata_massima_s": min(max(int(reg.get("durata_massima_s") or 3600), 600), 4 * 3600) if isinstance(reg.get("durata_massima_s", 3600), (int, float)) else 3600,
            "finestra_fino": numero(reg.get("finestra_fino")), "carica_entro": numero(reg.get("carica_entro")),
        },
        "punteggio": {
            "fonte": pun.get("fonte") if pun.get("fonte") in tornei_punteggio.FONTI else "manuale",
            "proposto": [int(x) for x in pun["proposto"][:2]] if isinstance(pun.get("proposto"), list) and len(pun["proposto"]) == 2 and all(isinstance(x, int) for x in pun["proposto"]) else None,
            "da_confermare": bool(pun.get("da_confermare")),
        },
    }


class Tornei:
    """Il modulo, per un `Programma` (che dà servizio, impostazioni, ffmpeg e disco)."""

    def __init__(self, programma, gestore: GestoreModuli | None = None, ora=time.time, ricevitore_di=tornei_punteggio.RicevitoreGsi) -> None:
        self.p = programma
        self._ora = ora
        self.moduli = gestore or GestoreModuli(ora)
        self.moduli.osserva(self._spento)
        self._ricevitore_di = ricevitore_di
        self.proposto: dict | None = None  # il torneo trovato col codice, in attesa di documenti accettati
        self.torneo: dict | None = None
        self.match: dict = {}
        self._registrazione: Registrazione | None = None
        self._ricevitore = None
        self._classifica: tuple[dict | None, str | None] = (None, None)
        self._ultima_richiesta = 0.0
        self.microfono_accettato = False  # la persona ha accettato il microfono chiesto dal regolamento (di base no)
        self.punteggio_inviato: dict | None = None
        self.errore_punteggio: str | None = None

    # ------------------------------------------------ servizio e archivio
    def _servizio(self):
        return self.p.servizio()

    def archivio(self) -> Archivio:
        return Archivio(self.p.clip_base_buffer(), self._ora)

    # ------------------------------------------------ moduli: accendere, spegnere
    def documenti_modulo(self, modulo: str) -> list[dict]:
        """I documenti del modulo da mostrare PRIMA di accenderlo. L'anticheat non ne ha ancora: errore `anticheat_in_arrivo`."""
        if modulo == "anticheat" and not _moduli.ANTICHEAT_DISPONIBILE:
            raise ErroreModulo("anticheat_in_arrivo")
        return documenti_validi(self._servizio().moduli_documenti(modulo))

    def accendi(self, modulo: str, documenti: list[dict], accettati: list[tuple[str, str]], durata_s: int, torneo_id: str | None = None) -> None:
        """
        Accende il modulo per `durata_s`. `accettati`: (tipo, versione) di OGNI documento mostrato (la persona li ha letti in fondo
        e ha scelto «Accetto»). Errori: `anticheat_in_arrivo`, `registrazione_senza_tornei`, `durata_non_valida`, `documenti_non_accettati`.
        """
        if modulo == "anticheat" and not _moduli.ANTICHEAT_DISPONIBILE:
            raise ErroreModulo("anticheat_in_arrivo")
        if modulo == "registrazione" and not self.moduli.acceso("tornei"):
            raise ErroreModulo("registrazione_senza_tornei")
        if durata_s not in DURATE_S and not (torneo_id and 60 <= durata_s <= _moduli.DURATA_MASSIMA_S):
            raise ErroreModulo("durata_non_valida")
        if {(d["tipo"], d["versione"]) for d in documenti} != {tuple(a) for a in accettati} or not documenti:
            raise ErroreModulo("documenti_non_accettati")
        consenso = self._servizio().moduli_consenso(modulo, documenti, durata_s, torneo_id)
        self.moduli.accendi(modulo, consenso, durata_s)

    def spegni(self, modulo: str) -> None:
        self.moduli.spegni(modulo)

    def spegni_tutto(self) -> None:
        """All'uscita dal programma: tutto spento (i pezzi già registrati restano sul disco)."""
        self.moduli.spegni_tutto()

    def _spento(self, modulo: str, motivo: str) -> None:
        if modulo == "registrazione":
            self.registrazione_ferma()
        if modulo == "tornei":
            self._ferma_ricevitore()
            self.proposto = self.torneo = None
            self.match, self._classifica = {}, (None, None)

    def controlla(self) -> list[str]:
        """Ogni secondo o due: spegne i moduli scaduti. Ritorna quali si sono spenti ora."""
        return self.moduli.controlla()

    def indicatori(self) -> dict:
        """Per gli indicatori SEMPRE visibili: `{tornei: {stato, restante_s, scadenza}, registrazione: {…, in_corso}, anticheat: {…}}`."""
        fuori = {m: {"stato": self.moduli.stato(m), "restante_s": self.moduli.restante(m), "scadenza": self.moduli.scadenza(m)} for m in _moduli.MODULI}
        fuori["registrazione"]["in_corso"] = self.registrazione_in_corso()
        fuori["anticheat"]["disponibile"] = _moduli.ANTICHEAT_DISPONIBILE
        return fuori

    # ------------------------------------------------ codice e torneo
    def entra_con_codice(self, codice: str) -> dict:
        """Cerca il torneo dal codice del briefing. Si diventa «dentro» solo con `conferma_torneo`. Errori del servizio: codice non valido o scaduto."""
        pulito = (codice or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9-]{4,40}", pulito):
            raise ErroreModulo("codice_non_valido")
        r = self._servizio().torneo_codice(pulito, self.moduli.intestazione("tornei"))
        t = r.get("torneo") if isinstance(r, dict) else None
        if not isinstance(t, dict) or not _ID.match(str(t.get("id", ""))):
            raise _non_valida()
        self.proposto = {
            "torneo": {"id": str(t["id"]), "nome": _testo(t.get("nome"), 100), "gioco": _testo(t.get("gioco"), 60), "pubblico": bool(t.get("pubblico")), "stato": str(t.get("stato") or "")[:30]},
            "documenti": documenti_validi(r.get("documenti")), "regolamento": _testo(r.get("regolamento") or "", MAX_REGOLAMENTO, False),
            "dashboard": _testo(r.get("dashboard") or "", 300, False),
        }
        return self.proposto

    def conferma_torneo(self, accettati: list[tuple[str, str]]) -> dict:
        """La persona ha accettato i documenti del server e del torneo: nuovo consenso legato al torneo (resta la scadenza scelta)."""
        if self.proposto is None:
            raise ErroreModulo("nessun_torneo")
        restante = self.moduli.restante("tornei")
        if restante < 60:
            raise ErroreModulo("modulo_spento")
        self.accendi("tornei", self.proposto["documenti"], accettati, restante, self.proposto["torneo"]["id"])
        self.torneo, self.proposto = self.proposto, None
        return self.torneo

    # ------------------------------------------------ match e classifica
    def match_corrente(self) -> dict:
        """Il match di adesso (o `{}`), e subito si agisce: registrazione che parte e si ferma, punteggio ufficiale."""
        if self.torneo is None:
            raise ErroreModulo("nessun_torneo")
        self.match = match_valido(self._servizio().torneo_match(self.torneo["torneo"]["id"], self.moduli.intestazione("tornei")))
        self._segui()
        return self.match

    def classifica(self) -> dict | None:
        """Risultati e classifica. Con l'ETag di prima il servizio può dire «non cambiato»: ritorna la copia che si ha."""
        if self.torneo is None:
            raise ErroreModulo("nessun_torneo")
        dati, etag = self._servizio().torneo_classifica(self.torneo["torneo"]["id"], self.moduli.intestazione("tornei"), self._classifica[1])
        if dati is not None:
            if not isinstance(dati, dict):
                raise _non_valida()
            self._classifica = (dati, etag)
        return self._classifica[0]

    def _segui(self) -> None:
        m = self.match
        if not m:
            return
        if m["stato"] == "in_corso" and m["registrazione"]["attiva"] and self.moduli.acceso("registrazione") and not self.registrazione_in_corso():
            if self.archivio().leggi(m["id"]) is None:
                self.registrazione_avvia(m, self.microfono_accettato)
        if m["stato"] == "finito" and self.registrazione_in_corso():
            self.registrazione_ferma()
        if m["stato"] == "in_corso" and m["punteggio"]["fonte"] == "gsi_cs2" and self._ricevitore is None:
            self._avvia_ricevitore()
        if m["stato"] == "finito":
            self._ferma_ricevitore()

    # ------------------------------------------------ registrazione
    def registrazione_in_corso(self) -> bool:
        return self._registrazione is not None and self._registrazione.attiva()

    def registrazione_avvia(self, match: dict, microfono_accettato: bool = False) -> None:
        """
        Parte la registrazione del match: prima lo dice al servizio (che dà le date), poi ffmpeg. Il microfono solo se il regolamento
        lo chiede E la persona l'ha accettato. Errori: `registrazione_spenta`, `ffmpeg_mancante`, `solo_windows`, `spazio_insufficiente`,
        `tetto_registrazioni`.
        """
        if not self.moduli.acceso("registrazione"):
            raise ErroreModulo("registrazione_spenta")
        reg, i = match["registrazione"], self.p.imp.clip()
        usa_microfono = bool(reg["microfono"] and microfono_accettato and i["microfono"])
        strumenti = self.p.clip_strumenti()
        codificatore = clip.scegli_codificatore(strumenti.codificatori(), i["codificatore"])
        audio_pc = i["audio_pc"] or None
        consenso = self.moduli.intestazione("registrazione")
        risposta = self._servizio().registrazione_avvia(match["id"], consenso, {
            "qualita": f"{tornei_registrazione.ALTEZZA}p{tornei_registrazione.FPS}", "kbps": tornei_registrazione.KBPS,
            "tracce": [t for t, usata in (("gioco", bool(audio_pc)), ("microfono", usa_microfono)) if usata],
        })
        riga = risposta if isinstance(risposta, dict) else {}
        finestra = riga.get("finestra_fino") if isinstance(riga.get("finestra_fino"), (int, float)) else reg["finestra_fino"]
        entro = riga.get("carica_entro") if isinstance(riga.get("carica_entro"), (int, float)) else reg["carica_entro"]
        if finestra is None:
            raise _non_valida()  # senza la fine della finestra di revisione non si sa quanto tenere i pezzi
        if self._registrazione is None:
            self._registrazione = Registrazione(self.archivio(), strumenti.ffmpeg, spazio=self.p._spazio_libero, ora=self._ora)
        self._registrazione.avvia(
            match["id"], self.torneo["torneo"]["id"] if self.torneo else "", codificatore, reg["durata_massima_s"], float(finestra), entro,
            audio_pc, i["microfono"] or None if usa_microfono else None, i["fonte"], i["monitor"], None, self.p.imp.tornei()["tetto_gb"],
        )

    def registrazione_ferma(self) -> None:
        if self._registrazione is not None and self._registrazione.match_id:
            match_id = self._registrazione.match_id
            self._registrazione.ferma()
            self._manda_impronte(match_id)

    def _manda_impronte(self, match_id: str) -> None:
        consenso = self.moduli.consenso_id("registrazione")
        if consenso:
            tornei_registrazione.invia_impronte(self.archivio(), match_id, self._servizio(), consenso)

    def tick(self) -> None:
        """Ogni pochi secondi: chiude i pezzi finiti, ne manda le impronte, chiede se un moderatore vuole la registrazione."""
        if self._registrazione is not None and self._registrazione.match_id:
            self._registrazione.tick()
            self._manda_impronte(self._registrazione.match_id)
        if self.match and self.moduli.acceso("registrazione") and self._ora() - self._ultima_richiesta >= INTERVALLO_RICHIESTA_S:
            self._ultima_richiesta = self._ora()
            self.controlla_richiesta(self.match["id"])

    def controlla_richiesta(self, match_id: str) -> dict | None:
        """Un moderatore ha chiesto la registrazione? Si ricorda nel manifesto (con la scadenza di caricamento). Ritorna la richiesta."""
        archivio = self.archivio()
        manifesto = archivio.leggi(match_id)
        if manifesto is None:
            return None
        r = self._servizio().registrazione_richiesta(match_id, self.moduli.intestazione("registrazione")).get("richiesta")
        if isinstance(r, dict) and _ID.match(str(r.get("id", ""))) and isinstance(r.get("scadenza"), (int, float)):
            richiesta = {"id": str(r["id"]), "scadenza": float(r["scadenza"]), "motivo": str(r.get("motivo") or "")[:200]}
            if not manifesto.get("richiesta") or manifesto["richiesta"].get("id") != richiesta["id"]:
                archivio.segna(match_id, richiesta=richiesta)
            return richiesta
        if manifesto.get("richiesta") is None and self.match.get("registrazione", {}).get("carica_sempre") and manifesto.get("stato") == "chiusa":
            fine = manifesto.get("carica_entro") or self._ora() + 24 * 3600
            archivio.segna(match_id, richiesta={"id": "fase", "scadenza": float(fine), "motivo": ""})  # la fase lo vuole sempre
            return archivio.leggi(match_id)["richiesta"]
        return manifesto.get("richiesta")

    def carica(self, match_id: str, avanzamento=None, fermati=None) -> dict:
        """Carica i pezzi della registrazione (solo con una richiesta aperta). Errori: `registrazione_spenta`, `nessuna_richiesta`, quelli di `carica`."""
        archivio = self.archivio()
        manifesto = archivio.leggi(match_id)
        if manifesto is None or not manifesto.get("richiesta"):
            raise ErroreClip("nessuna_richiesta")
        return tornei_registrazione.carica(archivio, match_id, self._servizio(), self.moduli.intestazione("registrazione"), avanzamento, fermati)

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
        """Errori: `registrazione_protetta` (prima della fine della finestra di revisione)."""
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

    def _punteggio_ufficiale(self, dati: dict) -> None:
        """Dal ricevitore (un altro filo): il gioco dice che la partita è finita; il servizio riceve il punteggio."""
        if not self.match or not self.moduli.acceso("tornei"):
            return
        try:
            self._servizio().punteggio_ufficiale(self.match["id"], self.moduli.intestazione("tornei"), dati)
            self.punteggio_inviato = dati
        except (ErroreServizio, ErroreModulo) as errore:
            self.errore_punteggio = errore.codice

    def punteggio_manuale(self, mio, avversario, screenshot: str) -> dict:
        """Il capitano scrive il punteggio e allega la schermata; l'avversario poi conferma. Errori: `punteggio_non_valido`, `nessun_match`."""
        if not self.match:
            raise ErroreModulo("nessun_match")
        a, b = tornei_punteggio.punteggio_valido(mio, avversario)
        esito = self._servizio().punteggio_manuale(self.match["id"], self.moduli.intestazione("tornei"), a, b, screenshot)
        self.punteggio_inviato = {"fonte": "manuale", "mio": a, "avversario": b}
        return esito

    def punteggio_conferma(self, esito: str) -> dict:
        if not self.match:
            raise ErroreModulo("nessun_match")
        return self._servizio().punteggio_conferma(self.match["id"], self.moduli.intestazione("tornei"), esito)
