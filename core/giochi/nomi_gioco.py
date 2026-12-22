"""
core/giochi/nomi_gioco.py
=========================
Nomi di gioco (colture, mobili) come chiavi tradotte (D177): nel database si salva la chiave («zucca», «letto»), chi
guarda vede il nome nella sua lingua. Un nome che non è una chiave nota (per esempio uno scritto da un admin) si
mostra com'è. Un solo punto per i nomi; i moduli premium hanno `PremiumModule.nome_in` e `descrizione_in`.
Funzioni coperte: SPEC §23 (D177, #180)
Dipende da: core/base/i18n.py
"""

from __future__ import annotations

from core import i18n

# categoria -> prefisso della chiave nel catalogo
PREFISSI = {"coltura": "mon_colt_", "mobile": "mon_casa_m_"}


def e_chiave(categoria: str, valore: str) -> bool:
    """Vero se `valore` è una chiave di gioco con il suo nome nel catalogo italiano."""
    prefisso = PREFISSI.get(categoria)
    return bool(prefisso) and f"{prefisso}{valore}" in (i18n.carica_catalogo().get(i18n.DEFAULT_LANGUAGE) or {})


def nome_gioco(categoria: str, valore: str, lingua: str | None = None) -> str:
    """Il nome di `valore` nella lingua; se non è una chiave nota torna `valore` così com'è."""
    if not e_chiave(categoria, valore):
        return valore
    return i18n.t(f"{PREFISSI[categoria]}{valore}", lingua)
