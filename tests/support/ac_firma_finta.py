"""
tests/support/ac_firma_finta.py
===============================
Un PC finto che firma i rapporti di iYokai AC come fa il servizio (ECDSA P-256, r||s, sul testo grezzo) e un aiuto che prende un
nonce vero dal server. Serve ai test che hanno bisogno di un rapporto firmato.
"""

import copy
import json

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

from core import iyokai_ac_servizio as S


class PcFinto:
    def __init__(self):
        self.privata = ec.generate_private_key(ec.SECP256R1())
        punto = self.privata.public_key().public_numbers()
        self.chiave = (punto.x.to_bytes(32, "big") + punto.y.to_bytes(32, "big")).hex()

    def risposta(self, rapporto: dict, tpm: bool = True) -> str:
        """Le 4 righe del comando RAPPORTO, con la firma sul testo della prima riga."""
        testo = json.dumps(rapporto, separators=(",", ":")).encode("ascii")
        r, s = decode_dss_signature(self.privata.sign(testo, ec.ECDSA(hashes.SHA256())))
        firma = (r.to_bytes(32, "big") + s.to_bytes(32, "big")).hex()
        return f"{testo.decode('ascii')}\nFIRMA {firma}\nCHIAVE {self.chiave}\nFORNITORE {'tpm' if tpm else 'software'}\n"


PC = PcFinto()


async def firmato(match_id: int, rapporto: dict, utente: int = 11, pc: PcFinto | None = None, **extra) -> dict:
    """Il corpo di `POST /api/ac/rapporto` con un rapporto firmato dal PC (nonce nuovo dal server)."""
    nonce = (await S.emetti_nonce(utente))["nonce"]
    r = copy.deepcopy(rapporto)
    r["nonce"] = nonce
    return {"match": match_id, "risposta": (pc or PC).risposta(r)} | extra
