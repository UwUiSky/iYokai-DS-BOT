"""
desktop/iyokai_desktop/tornei_flusso.py
=======================================
Il flusso di un torneo con l'AC visto dal Desktop (D197): a 5 minuti dall'inizio il riavvio forzato (rimandabile una volta), l'uscita dal
torneo di chi non ha accettato l'AC e, quando lo staff chiude il torneo, il popup «Il torneo è finito», la pulizia e il riavvio finale.
Gli eventi per la finestra stanno in `eventi`; le azioni sul servizio AC passano da `ClientAc` (pipe `iyokai-ac`). Il tempo è quello del
bot (`ora_server`), non quello del PC.
Funzioni coperte: SPEC D.19 (#179, D197)
Dipende da: ac_avvio.py, tornei.py (che lo usa)
"""

from __future__ import annotations

import time

from .ac_avvio import ErroreAc, ErroreRapportoPulizia
from .servizio import ErroreServizio
from .tornei_rapporti import Archivio

RIMANDO_RAPPORTI_S = 30  # ogni quanto si riprova a mandare un rapporto di pulizia non arrivato
RIAVVIO_FINESTRA_S = 600  # il riavvio forzato si chiede da T-5 fino a 10 minuti dopo: oltre, la sessione non vale e non si riavvia più nulla


class Flusso:
    def __init__(self, ac, ora=time.time, gestiti=None, segna=None, seguiti=None, segna_seguiti=None, servizio_di=None, build_di=None,
                 togli_build=None, rapporti=None) -> None:
        self.ac = ac
        self.rapporti = rapporti if rapporti is not None else Archivio()
        self._ultimo_rimando = 0.0
        self._servizio_di = servizio_di or (lambda: None)
        self._build_di = build_di or (lambda torneo: [])    # le impronte dei pacchetti ricevuti (per cercare le copie)
        self._togli_build = togli_build or (lambda torneo: None)
        self._sessioni: set[int] = set()                    # tornei con la chiave di sessione già registrata in questo avvio del PC
        self.ultima_pulizia: dict | None = None
        self._ora = ora
        self._offset = 0.0  # ora del bot meno ora del PC
        self._gestiti: set[int] = set(gestiti or ())
        self._segna = segna or (lambda torneo: None)
        self.seguiti: set[int] = set(seguiti or ())  # tornei con l'AC in corso: si guardano anche a moduli spenti e dopo il riavvio
        self._segna_seguiti = segna_seguiti or (lambda ids: None)
        self._riavvii: set[int] = set()
        self._esclusioni: set[int] = set()
        self.eventi: list[dict] = []

    def adesso(self) -> float:
        return self._ora() + self._offset

    # ---------------------------------------------------------------- giro
    def aggiorna(self, elenco: list[dict], esclusi: list[dict], chiusi: list[dict], ora_server: float | None) -> list[dict]:
        """Un giro con ciò che ha detto il bot. Ritorna gli eventi nuovi (restano anche in `eventi` finché la finestra non li prende)."""
        if ora_server is not None:
            self._offset = ora_server - self._ora()
        nuovi: list[dict] = []
        for torneo in elenco:
            nuovi.extend(self._sessione(torneo))
            evento = self._riavvio(torneo)
            if evento:
                nuovi.append(evento)
        for e in esclusi:
            if e["torneo"] not in self._esclusioni:
                self._esclusioni.add(e["torneo"])
                nuovi.append({"tipo": "escluso", "torneo": e["torneo"], "nome": e["nome"], "con_la_squadra": e["con_la_squadra"]}
                             if e.get("motivo") != "ban_ac" else {"tipo": "bannato", "torneo": e["torneo"], "nome": e["nome"]})
        for c in chiusi:
            if c["id"] not in self._gestiti and not any(x["tipo"] == "fine" and x["torneo"] == c["id"] for x in self.eventi):
                nuovi.append({"tipo": "fine", "torneo": c["id"], "nome": c["nome"]})
        self.eventi.extend(nuovi)
        self.rimanda_rapporti()
        return nuovi

    def rimanda_rapporti(self) -> int:
        """I rapporti di pulizia non arrivati si rimandano (al massimo uno ogni 30 secondi, anche dopo il riavvio). Ritorna quanti sono partiti. Non alza errori."""
        adesso = self.adesso()
        if adesso - self._ultimo_rimando < RIMANDO_RAPPORTI_S:
            return 0
        self._ultimo_rimando = adesso
        inviati = 0
        try:
            pendenti = self.rapporti.pendenti()
            servizio = self._servizio_di() if pendenti else None
            for torneo, grezzo in pendenti.items():
                try:
                    servizio._chiama("POST", "/api/ac/pulizia", corpo={"torneo": torneo, "risposta": grezzo})
                except ErroreServizio as e:
                    if e.codice == "rete_non_raggiungibile" or e.stato >= 500 or e.stato == 0:
                        break  # la rete non c'è: si riprova al prossimo giro
                    # rifiutato dal bot (nonce scaduto, torneo chiuso...): non si rimanda all'infinito
                self.rapporti.togli(torneo)
                inviati += 1
        except Exception:  # noqa: BLE001 - mai un errore dal giro del tick
            pass
        return inviati

    def _sessione(self, torneo: dict) -> list[dict]:
        """A ogni avvio del PC, con il driver già partito, la chiave del torneo si registra sul bot (D197: nasce a ogni torneo, mai fissa)."""
        if torneo["id"] not in self.seguiti or torneo["id"] in self._sessioni or not self.ac.disponibile:
            return []
        copertura = (self.ac.stato() or {}).get("copertura") or {}
        if not (copertura.get("torneo_aperto") and copertura.get("partito_con_windows")):
            return []
        try:
            servizio = self._servizio_di()
            self.ac.registra_sessione(servizio, torneo["id"])
            self.ac.controlla_pc(servizio, torneo["id"])
        except ErroreServizio as errore:
            if errore.codice != "ac_hardware_bannato":
                raise
            self._sessioni.add(torneo["id"])
            self._esclusioni.add(torneo["id"])      # l'uscita dal torneo si dice una volta sola, con il motivo giusto
            return [{"tipo": "bannato", "torneo": torneo["id"], "nome": torneo["nome"]}]
        except ErroreAc as errore:
            return [{"tipo": "sessione_errore", "torneo": torneo["id"], "nome": torneo["nome"], "codice": errore.codice}]
        self._sessioni.add(torneo["id"])
        return []

    def _riavvio(self, torneo: dict) -> dict | None:
        """A T-5, se il driver non è già partito con Windows, il servizio riavvia il PC con un avviso: lo dice qui `scade_tra_s`."""
        inizio, quando = torneo.get("inizio_previsto"), torneo.get("riavvio_alle")
        if not torneo.get("ac_richiesto") or quando is None or inizio is None or torneo["id"] in self._riavvii or not self.ac.disponibile:
            return None
        if torneo["id"] not in self.seguiti and not torneo.get("consenso_ac"):
            return None  # senza consenso all'AC il PC non si riavvia a forza: chi non ha accettato esce dal torneo (D197)
        adesso = self.adesso()
        if not quando <= adesso <= inizio + RIAVVIO_FINESTRA_S:
            return None
        self._riavvii.add(torneo["id"])
        if torneo["id"] not in self.seguiti:
            self.seguiti.add(torneo["id"])
            self._segna_seguiti(self.seguiti)
        try:
            copertura = (self.ac.stato() or {}).get("copertura") or {}
            if copertura.get("torneo_aperto") and copertura.get("partito_con_windows") and not copertura.get("riavvio_necessario"):
                return None  # già coperto dall'accensione (dopo il riavvio): niente da fare
            chiedi = getattr(self.ac, "riavvio_forzato", None) or self.ac.riavvio_tra_5_minuti
            chiedi(servizio=self._servizio_di(), torneo=torneo["id"])   # D210: il riavvio vuole la firma del bot
        except ErroreAc as errore:
            return {"tipo": "riavvio_errore", "torneo": torneo["id"], "nome": torneo["nome"], "codice": errore.codice}
        avviso = self.ac.avviso() or {}
        return {"tipo": "riavvio", "torneo": torneo["id"], "nome": torneo["nome"], "scade_tra_s": avviso.get("scade_tra_s"),
                "rimandabile": "rimanda" in (avviso.get("azioni") or [])}

    # ---------------------------------------------------------------- azioni della persona
    def rimanda_riavvio(self) -> dict | None:
        """Una volta sola (lo conta il servizio): errore `rinvio_gia_usato` la seconda."""
        return self.ac.rimanda_riavvio()

    def conferma_fine(self, torneo: int) -> list[str]:
        """
        Il torneo è finito: pulizia totale dell'AC (`PULIZIA`) e riavvio del PC. Ritorna i passi fatti. Se la pulizia non va il riavvio non parte e
        il torneo non si segna: la persona può riprovare. Se la pulizia va ma il rapporto non arriva al bot, il rapporto si salva e si rimanda più tardi,
        il torneo si chiude comunque (il servizio non c'è più, la pulizia non si rifà) e il riavvio parte; poi l'errore `rapporto_pulizia_non_inviato`.
        """
        if torneo in self._gestiti:
            return []
        fatti: list[str] = []
        mancato: ErroreRapportoPulizia | None = None
        if self.ac.disponibile:
            pulisci = getattr(self.ac, "invia_pulizia", None)
            if pulisci is None:
                raise ErroreAc("pulizia_non_disponibile")
            esito = None
            try:
                esito = pulisci(self._servizio_di(), torneo, self._build_di(torneo))
            except ErroreRapportoPulizia as e:
                mancato, esito = e, e.esito
                self.rapporti.salva(torneo, esito.firmato.grezzo)
            except ErroreAc as e:
                # il servizio non c'è più perché una prova di prima ha già fatto la pulizia: il torneo si chiude lo stesso
                if not (e.codice == "servizio_non_raggiungibile" and torneo in self.rapporti.pendenti()):
                    raise
            self.ultima_pulizia = dict(getattr(esito, "pulizia", None) or {}) or None
            self._togli_build(torneo)
            fatti.append("pulizia")
        self._gestiti.add(torneo)
        self._segna(torneo)
        self.seguiti.discard(torneo)
        self._segna_seguiti(self.seguiti)
        self.eventi = [e for e in self.eventi if not (e["tipo"] == "fine" and e["torneo"] == torneo)]
        if self.ac.disponibile:
            # dopo la PULIZIA il servizio è chiuso e la chiave del registro è tolta: il riavvio lo chiede il Desktop, non la pipe
            (getattr(self.ac, "riavvio_finale", None) or self.ac.riavvio_ora)()
            fatti.append("riavvio")
        if mancato is not None:
            raise mancato
        return fatti

    def prendi_eventi(self) -> list[dict]:
        """Gli eventi per la finestra: quelli di una sola volta escono, il popup di fine resta finché non è confermato."""
        fuori = list(self.eventi)
        self.eventi = [e for e in self.eventi if e["tipo"] == "fine"]
        return fuori
