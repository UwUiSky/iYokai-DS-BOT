"""
desktop/iyokai_desktop/tornei_rapporti.py
=========================================
I rapporti finali firmati della PULIZIA (D197) che il bot non ha ricevuto: si salvano e si rimandano più tardi, anche dopo il riavvio. Il rapporto è
già firmato con la chiave del torneo (cancellata subito dopo): il servizio AC non c'è più e non si rifà. Non è un segreto, ma non deve poterlo
cambiare l'utente: il programma elevato lo scrive in `%ProgramData%\\iYokai\\AC\\rapporti\\<SID>` (SYSTEM e Administrators controllo completo,
l'utente interattivo solo lettura e cancellazione, `cartella_sicura.cartella_rapporti`); il programma normale lo legge da un handle senza seguire
collegamenti, con un tetto di dimensione, lo rimanda e lo cancella. Da elevati non si legge mai la cartella delle impostazioni. Senza disco
(prove, fuori da Windows) resta in memoria.
Funzioni coperte: SPEC D.19 (#179, D197, D199)
Dipende da: cartella_sicura.py, impostazioni.py
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from . import cartella_sicura
from .servizio import MAX_RAPPORTO_INVIO

_NOME = re.compile(r"(\d{1,12})\.rapporto")


def _vecchia_cartella() -> Path:
    from .impostazioni import cartella_config

    cartella = Path(cartella_config()) / "rapporti_ac"
    cartella.mkdir(parents=True, exist_ok=True)
    return cartella


def cartella_predefinita() -> Path | None:
    """Dove si SCRIVE. Elevati: la cartella dei rapporti (ProgramData); utente normale: `<impostazioni>\\rapporti_ac`; fuori da Windows: nessuna (solo memoria)."""
    if not sys.platform.startswith("win"):
        return None
    from . import cartella_sicura, tornei_elevazione

    if tornei_elevazione.e_amministratore():
        return cartella_sicura.cartella_rapporti(crea=True)
    return _vecchia_cartella()


def cartelle_di_lettura() -> list[Path]:
    """Dove si LEGGE: la cartella dei rapporti dell'utente (se c'è) e, da utente normale, anche la vecchia. Da elevati mai quella dell'utente."""
    if not sys.platform.startswith("win"):
        return []
    from . import cartella_sicura, tornei_elevazione

    if tornei_elevazione.e_amministratore():
        return [cartella_sicura.cartella_rapporti(crea=True)]
    trovate = []
    try:
        trovate.append(cartella_sicura.cartella_rapporti(crea=False))
    except Exception:  # noqa: BLE001 - non c'è ancora (nessun rapporto scritto da elevati) o non torna: si salta
        pass
    trovate.append(_vecchia_cartella())
    return trovate


class Archivio:
    def __init__(self, cartella=None, cartelle_lettura=None, leggi=None) -> None:
        self._cartella = cartella or cartella_predefinita
        self._lettura = cartelle_lettura or (lambda: [self._cartella()] if cartella else cartelle_di_lettura())
        self._leggi = leggi or (lambda f: cartella_sicura.leggi_file_sicuro(f, MAX_RAPPORTO_INVIO))
        self._memoria: dict[int, str] = {}

    def _dir(self) -> Path | None:
        try:
            return self._cartella()
        except Exception:  # noqa: BLE001 - un disco che non va non deve fermare la fine del torneo: resta in memoria
            return None

    def _dirs(self) -> list[Path]:
        try:
            return [c for c in self._lettura() if c is not None]
        except Exception:  # noqa: BLE001
            return []

    def salva(self, torneo: int, grezzo: str) -> None:
        self._memoria[torneo] = grezzo
        cartella = self._dir()
        if cartella is None or len(grezzo.encode("utf-8")) > MAX_RAPPORTO_INVIO:
            return
        try:
            tmp = cartella / f"{torneo}.rapporto.tmp"
            tmp.write_text(grezzo, encoding="utf-8")
            os.replace(tmp, cartella / f"{torneo}.rapporto")
        except OSError:
            pass

    def pendenti(self) -> dict[int, str]:
        """Quelli in memoria più quelli su disco (da un avvio precedente, anche scritti dal programma elevato)."""
        trovati = dict(self._memoria)
        for cartella in self._dirs():
            try:
                for f in cartella.iterdir():
                    m = _NOME.fullmatch(f.name)
                    if m and int(m.group(1)) not in trovati:
                        try:
                            trovati[int(m.group(1))] = self._leggi(f).decode("utf-8")
                        except (OSError, UnicodeDecodeError):
                            continue
            except OSError:
                pass
        return trovati

    def togli(self, torneo: int) -> None:
        self._memoria.pop(torneo, None)
        for cartella in self._dirs():
            try:
                (cartella / f"{torneo}.rapporto").unlink(missing_ok=True)   # su un collegamento toglie il collegamento, non il bersaglio
            except OSError:
                pass
