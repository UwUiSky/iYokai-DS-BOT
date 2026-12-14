"""
desktop/iyokai_desktop/tornei_rapporti.py
=========================================
I rapporti finali firmati della PULIZIA (D197) che il bot non ha ricevuto: si salvano e si rimandano più tardi, anche dopo il riavvio. Il rapporto è
già firmato con la chiave del torneo (cancellata subito dopo): il servizio AC non c'è più e non si rifà. Da elevati il file va nella cartella sicura
del programma (solo SYSTEM e Administrators, `cartella_sicura.cartella_dati`), mai in una cartella che l'utente può scrivere; da utente normale
nella cartella delle impostazioni. Senza disco (prove, fuori da Windows) resta in memoria.
Funzioni coperte: SPEC D.19 (#179, D197)
Dipende da: cartella_sicura.py, impostazioni.py
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from .servizio import MAX_RAPPORTO_INVIO

_NOME = re.compile(r"(\d{1,12})\.rapporto")


def cartella_predefinita() -> Path | None:
    """Elevati: cartella sicura; utente normale: `<impostazioni>\\rapporti_ac`; fuori da Windows: nessuna (solo memoria)."""
    if not sys.platform.startswith("win"):
        return None
    from . import cartella_sicura, tornei_elevazione
    from .impostazioni import cartella_config

    if tornei_elevazione.e_amministratore():
        return cartella_sicura.cartella_dati("rapporti")
    cartella = Path(cartella_config()) / "rapporti_ac"
    cartella.mkdir(parents=True, exist_ok=True)
    return cartella


class Archivio:
    def __init__(self, cartella=None) -> None:
        self._cartella = cartella or cartella_predefinita
        self._memoria: dict[int, str] = {}

    def _dir(self) -> Path | None:
        try:
            return self._cartella()
        except Exception:  # noqa: BLE001 - un disco che non va non deve fermare la fine del torneo: resta in memoria
            return None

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
        """Quelli in memoria più quelli su disco (da un avvio precedente)."""
        trovati = dict(self._memoria)
        cartella = self._dir()
        if cartella is not None:
            try:
                for f in cartella.iterdir():
                    m = _NOME.fullmatch(f.name)
                    if m and int(m.group(1)) not in trovati and f.is_file() and not f.is_symlink() and f.stat().st_size <= MAX_RAPPORTO_INVIO:
                        trovati[int(m.group(1))] = f.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                pass
        return trovati

    def togli(self, torneo: int) -> None:
        self._memoria.pop(torneo, None)
        cartella = self._dir()
        if cartella is not None:
            try:
                (cartella / f"{torneo}.rapporto").unlink(missing_ok=True)
            except OSError:
                pass
