"""
core/anticheat/ac_ban_logic.py
==============================
Le regole del ban dell'hardware di iYokai AC, senza database: quali pezzi di un PC si ricordano, e cosa fare quando un altro
account gioca con i pezzi di un bannato. Un pezzo solo che si compra usato (disco, RAM, rete, monitor) non basta per bloccare:
avvisa il proprietario del bot. La scheda madre o il TPM bastano. Due pezzi diversi sono lo stesso PC.
Funzioni coperte: SPEC D.19 (#179, D232)
"""

from __future__ import annotations

# Gruppo -> i campi delle impronte (core/anticheat/ac_hwid_logic.py). Seriale e UUID della stessa scheda sono un pezzo solo.
GRUPPI = {"scheda": ("scheda_seriale", "uuid"), "tpm": ("ek",), "windows": ("machine_guid",),
          "dischi": ("dischi",), "mac": ("mac",), "ram": ("ram",), "monitor": ("monitor",)}
BASTA_DA_SOLO = frozenset({"scheda", "tpm"})
DEBOLI_IN_SALA = frozenset({"windows"})      # le sale copiano lo stesso Windows su tutti i PC, dietro la stessa rete
MIN_GRUPPI_STESSO_PC = 2
MIN_PERSONE_PC_CONDIVISO = 3      # sala LAN: il PC si blocca, ma il ban non passa a chi ci si siede

NIENTE, SOSPETTO, BLOCCO, COLLEGATO = "niente", "sospetto", "blocco", "collegato"


def pezzi(impronte: dict | None) -> set[tuple[str, str]]:
    """I pezzi del PC come coppie (gruppo, HMAC)."""
    trovati: set[tuple[str, str]] = set()
    for gruppo, campi in GRUPPI.items():
        for campo in campi:
            valore = (impronte or {}).get(campo)
            for v in valore if isinstance(valore, list) else [valore]:
                if isinstance(v, str) and v:
                    trovati.add((gruppo, v))
    return trovati


def decidi(gruppi: set[str], stessa_rete: bool, persone_sul_pc: int) -> str:
    """
    `gruppi`: i pezzi in comune con un bannato; `stessa_rete`: stesso indirizzo IP; `persone_sul_pc`: quante altre persone non
    bannate hanno giocato con questo PC. La sola rete uguale non blocca mai: può essere una famiglia o un operatore mobile (D184).
    """
    if len(gruppi) >= MIN_GRUPPI_STESSO_PC:
        return BLOCCO if persone_sul_pc >= MIN_PERSONE_PC_CONDIVISO else COLLEGATO
    if gruppi & BASTA_DA_SOLO or (gruppi - DEBOLI_IN_SALA and stessa_rete):
        return BLOCCO
    return SOSPETTO if gruppi or stessa_rete else NIENTE
