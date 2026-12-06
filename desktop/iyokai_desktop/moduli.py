"""
desktop/iyokai_desktop/moduli.py
================================
I moduli di iYokai Desktop (tornei, registrazione, anticheat): tutti SPENTI di base, mai accesi all'avvio e mai ricordati da un
avvio all'altro. Si accendono solo con un consenso dato dal servizio (id e scadenza), valgono per la durata scelta e poi si
spengono da soli. Ogni chiamata dei moduli porta l'id del consenso. L'anticheat non si accende e non installa niente finché il
driver non è firmato: il punto per farlo è qui sotto (`ANTICHEAT_DISPONIBILE`).
Funzioni coperte: SPEC D.17
Dipende da: niente (solo libreria standard)
"""

from __future__ import annotations

import re
import time

MODULI = ("tornei", "registrazione", "anticheat")
ANTICHEAT_DISPONIBILE = False  # sarà vero solo con il driver firmato (D165); allora avrà EULA e privacy suoi e si installerà da solo
DURATE_S = (1800, 3600, 7200, 14400, 28800)  # le scelte della persona: da mezz'ora a otto ore
DURATA_MASSIMA_S = 12 * 3600
_ID_CONSENSO = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
SCADENZA_TOLLERANZA_S = 120  # il servizio può arrotondare la scadenza: non si accetta più di così oltre quanto chiesto


class ErroreModulo(Exception):
    """`codice`: la parola fissa (`err_<codice>` in lingue/*.json)."""

    def __init__(self, codice: str) -> None:
        super().__init__(codice)
        self.codice, self.extra, self.stato = codice, {}, 0


class GestoreModuli:
    """Lo stato dei moduli: `spento`, `acceso` o `scaduto` (si è spento da solo e la persona non l'ha ancora visto)."""

    def __init__(self, ora=time.time) -> None:
        self._ora = ora
        self._consensi: dict[str, dict] = {}
        self._scaduti: set[str] = set()
        self._osservatori: list = []

    # ------------------------------------------------ stato
    def stato(self, modulo: str) -> str:
        assert modulo in MODULI, modulo
        consenso = self._consensi.get(modulo)
        if consenso is not None:
            return "scaduto" if self._ora() >= consenso["scadenza"] else "acceso"
        return "scaduto" if modulo in self._scaduti else "spento"

    def acceso(self, modulo: str) -> bool:
        return self.stato(modulo) == "acceso"

    def attivi(self) -> list[str]:
        return [m for m in MODULI if self.acceso(m)]

    def scadenza(self, modulo: str) -> float | None:
        consenso = self._consensi.get(modulo)
        return consenso["scadenza"] if consenso and self.acceso(modulo) else None

    def restante(self, modulo: str) -> int:
        """I secondi che mancano allo spegnimento (0 se spento)."""
        scadenza = self.scadenza(modulo)
        return max(0, int(scadenza - self._ora())) if scadenza else 0

    def consenso_id(self, modulo: str) -> str | None:
        consenso = self._consensi.get(modulo)
        return consenso["id"] if consenso and self.acceso(modulo) else None

    def intestazione(self, modulo: str) -> str:
        """L'id del consenso da mandare nelle chiamate del modulo. Errore: `modulo_spento`."""
        trovato = self.consenso_id(modulo)
        if trovato is None:
            raise ErroreModulo("modulo_spento")
        return trovato

    # ------------------------------------------------ accendere e spegnere
    def osserva(self, funzione) -> None:
        """`funzione(modulo, motivo)` quando un modulo si spegne (`motivo`: `persona`, `scaduto`, `dipendenza`)."""
        self._osservatori.append(funzione)

    def accendi(self, modulo: str, consenso: dict, durata_s: int) -> None:
        """
        Accende (o rinnova) il modulo con il consenso del servizio: `{consenso_id, scadenza}`. Errori: `anticheat_in_arrivo`,
        `registrazione_senza_tornei`, `consenso_non_valido`.
        """
        assert modulo in MODULI, modulo
        if modulo == "anticheat" and not ANTICHEAT_DISPONIBILE:
            raise ErroreModulo("anticheat_in_arrivo")
        if modulo == "registrazione" and not self.acceso("tornei"):
            raise ErroreModulo("registrazione_senza_tornei")
        identificativo = consenso.get("consenso_id") if isinstance(consenso, dict) else None
        scadenza = consenso.get("scadenza") if isinstance(consenso, dict) else None
        ora = self._ora()
        if not isinstance(identificativo, str) or not _ID_CONSENSO.match(identificativo) or isinstance(scadenza, bool) or not isinstance(scadenza, (int, float)):
            raise ErroreModulo("consenso_non_valido")
        if not ora < scadenza <= ora + min(int(durata_s), DURATA_MASSIMA_S) + SCADENZA_TOLLERANZA_S:
            raise ErroreModulo("consenso_non_valido")
        self._consensi[modulo] = {"id": identificativo, "scadenza": float(scadenza)}
        self._scaduti.discard(modulo)

    def spegni(self, modulo: str, motivo: str = "persona") -> bool:
        """Spegne il modulo (e quelli che ne dipendono). Ritorna se era acceso."""
        assert modulo in MODULI, modulo
        era = modulo in self._consensi
        self._consensi.pop(modulo, None)
        self._scaduti.discard(modulo)
        if era:
            self._avvisa(modulo, motivo)
        if modulo == "tornei":
            for altro in ("registrazione",):
                self.spegni(altro, "dipendenza")
        return era

    def spegni_tutto(self) -> None:
        for modulo in MODULI:
            self.spegni(modulo)

    def controlla(self) -> list[str]:
        """Da chiamare ogni secondo o due: spegne i moduli scaduti. Ritorna quali si sono spenti ora."""
        ora = self._ora()
        scaduti = [m for m, c in self._consensi.items() if ora >= c["scadenza"]]
        for modulo in scaduti:
            self._consensi.pop(modulo, None)
            self._scaduti.add(modulo)
            self._avvisa(modulo, "scaduto")
        if "tornei" in scaduti:
            for altro in ("registrazione",):
                if altro in self._consensi:
                    self._consensi.pop(altro)
                    self._scaduti.add(altro)
                    scaduti.append(altro)
                    self._avvisa(altro, "dipendenza")
        return scaduti

    def visto(self, modulo: str) -> None:
        """La persona ha letto che il modulo è scaduto: torna «spento»."""
        self._scaduti.discard(modulo)

    def _avvisa(self, modulo: str, motivo: str) -> None:
        for funzione in list(self._osservatori):
            funzione(modulo, motivo)
