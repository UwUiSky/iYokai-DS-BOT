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

from .ac_avvio import ErroreAc

RIAVVIO_FINESTRA_S = 600  # il riavvio forzato si chiede da T-5 fino a 10 minuti dopo: oltre, la sessione non vale e non si riavvia più nulla


class Flusso:
    def __init__(self, ac, ora=time.time, gestiti=None, segna=None, seguiti=None, segna_seguiti=None, servizio_di=None, build_di=None,
                 togli_build=None) -> None:
        self.ac = ac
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
                nuovi.append({"tipo": "escluso", "torneo": e["torneo"], "nome": e["nome"], "con_la_squadra": e["con_la_squadra"]})
        for c in chiusi:
            if c["id"] not in self._gestiti and not any(x["tipo"] == "fine" and x["torneo"] == c["id"] for x in self.eventi):
                nuovi.append({"tipo": "fine", "torneo": c["id"], "nome": c["nome"]})
        self.eventi.extend(nuovi)
        return nuovi

    def _sessione(self, torneo: dict) -> list[dict]:
        """A ogni avvio del PC, con il driver già partito, la chiave del torneo si registra sul bot (D197: nasce a ogni torneo, mai fissa)."""
        if torneo["id"] not in self.seguiti or torneo["id"] in self._sessioni or not self.ac.disponibile:
            return []
        copertura = (self.ac.stato() or {}).get("copertura") or {}
        if not (copertura.get("torneo_aperto") and copertura.get("partito_con_windows")):
            return []
        try:
            self.ac.registra_sessione(self._servizio_di(), torneo["id"])
        except ErroreAc as errore:
            return [{"tipo": "sessione_errore", "torneo": torneo["id"], "nome": torneo["nome"], "codice": errore.codice}]
        self._sessioni.add(torneo["id"])
        return []

    def _riavvio(self, torneo: dict) -> dict | None:
        """A T-5, se il driver non è già partito con Windows, il servizio riavvia il PC con un avviso: lo dice qui `scade_tra_s`."""
        inizio, quando = torneo.get("inizio_previsto"), torneo.get("riavvio_alle")
        if not torneo.get("ac_richiesto") or quando is None or inizio is None or torneo["id"] in self._riavvii or not self.ac.disponibile:
            return None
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
            chiedi()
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
        il torneo non si segna: la persona può riprovare.
        """
        fatti: list[str] = []
        if self.ac.disponibile:
            pulisci = getattr(self.ac, "invia_pulizia", None)
            if pulisci is None:
                raise ErroreAc("pulizia_non_disponibile")
            esito = pulisci(self._servizio_di(), torneo, self._build_di(torneo))
            self.ultima_pulizia = dict(getattr(esito, "pulizia", None) or {}) or None
            self._togli_build(torneo)
            fatti.append("pulizia")
        self._gestiti.add(torneo)
        self._segna(torneo)
        self.seguiti.discard(torneo)
        self._segna_seguiti(self.seguiti)
        self.eventi = [e for e in self.eventi if not (e["tipo"] == "fine" and e["torneo"] == torneo)]
        if self.ac.disponibile:
            self.ac.riavvio_ora()
            fatti.append("riavvio")
        return fatti

    def prendi_eventi(self) -> list[dict]:
        """Gli eventi per la finestra: quelli di una sola volta escono, il popup di fine resta finché non è confermato."""
        fuori = list(self.eventi)
        self.eventi = [e for e in self.eventi if e["tipo"] == "fine"]
        return fuori
