"""
tests/support/ac_firma_finta.py
===============================
Un servizio iYokai AC finto che firma i rapporti come quello vero (ECDSA P-256, r||s, sul testo grezzo) con la chiave del torneo
(D197), e gli aiuti che preparano il percorso vero del server: variante del driver attestata, build firmata dall'owner, chiave del
torneo registrata con il segreto della build, nonce dal server. Serve ai test che hanno bisogno di un rapporto firmato.
"""

import base64
import copy
import hashlib
import json
from datetime import date, datetime, timezone

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

from core import ac_build_logic as BL
from core import ac_build_servizio as B
from core import iyokai_ac_servizio as S
from core import rilasci


def _firma_ecdsa(privata, testo: bytes) -> str:
    r, s = decode_dss_signature(privata.sign(testo, ec.ECDSA(hashes.SHA256())))
    return (r.to_bytes(32, "big") + s.to_bytes(32, "big")).hex()


def _pubblica(privata) -> str:
    punto = privata.public_key().public_numbers()
    return (punto.x.to_bytes(32, "big") + punto.y.to_bytes(32, "big")).hex()


class PcFinto:
    """La chiave del torneo nata nel servizio (in memoria): firma i rapporti."""

    def __init__(self):
        self.privata = ec.generate_private_key(ec.SECP256R1())
        self.chiave = _pubblica(self.privata)

    def risposta(self, rapporto: dict, tpm: bool = True) -> str:
        """Le 4 righe del comando RAPPORTO, con la firma sul testo della prima riga."""
        testo = json.dumps(rapporto, separators=(",", ":")).encode("ascii")
        return f"{testo.decode('ascii')}\nFIRMA {_firma_ecdsa(self.privata, testo)}\nCHIAVE {self.chiave}\nFORNITORE {'tpm' if tpm else 'software'}\n"


PC = PcFinto()

# La chiave dell'owner che firma i manifesti delle build (nei test: nuova a ogni giro).
OWNER = Ed25519PrivateKey.generate()
AMB_BUILD = {"RILASCI_CHIAVE_PUBBLICA": base64.b64encode(
    OWNER.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()}

# variante -> (sha del driver, sha del servizio); (variante, torneo, utente) -> segreto della build (uno per build, come il costruttore)
VARIANTI_PROVA: dict[str, tuple[str, str]] = {}
_SEGRETI: dict[tuple[str, int, int], object] = {}


def _segreto(variante: str, torneo_id: int, utente: int):
    return _SEGRETI.setdefault((variante, torneo_id, utente), ec.generate_private_key(ec.SECP256R1()))


def variante_di_prova(n: int) -> str:
    """Una variante con i suoi SHA e il suo segreto: le build dei test si fanno da qui."""
    d = hashlib.sha256(f"driver-{n}".encode()).hexdigest()
    s = hashlib.sha256(f"servizio-{n}".encode()).hexdigest()
    v = BL.variante(d, s)
    if v not in VARIANTI_PROVA:
        VARIANTI_PROVA[v] = (d, s)
    return v


PREDEFINITA = variante_di_prova(0)


def manifesto_build(torneo_id: int, utente: int, variante: str) -> tuple[dict, str]:
    """Il manifesto della build come lo fa il costruttore, firmato dall'owner."""
    d, s = VARIANTI_PROVA[variante]
    segreto = _segreto(variante, torneo_id, utente)
    installati = {"iyac.sys": d, "iyac_servizio.exe": s}
    numero = segreto.private_numbers().private_value.to_bytes(32, "big")
    m = {"tipo": BL.TIPO_MANIFESTO, "schema": BL.SCHEMA, "torneo": torneo_id, "utente": str(utente), "data": date.today().isoformat(),
         "driver": d, "servizio": s, "variante": variante, "build": rilasci.build_dei_file_installati(installati),
         "segreto": hashlib.sha256(numero + str(torneo_id).encode() + str(utente).encode()).hexdigest(),
         "chiave_build": _pubblica(segreto), "installati": installati, "contenuto": {**installati, "installa.ps1": "cd" * 32},
         "file": [{"nome": "iyac-ac.zip", "percorso": f"ac/{torneo_id}/iyac-ac.zip", "sha256": "ab" * 32, "dimensione": 1000}]}
    return m, base64.b64encode(OWNER.sign(rilasci.canonico(m))).decode()


def firma_sessione(variante: str, torneo_id: int, sfida: str, chiave: str, fornitore: str = "tpm", utente: int = 11) -> str:
    """Quello che fa il servizio con il segreto della build."""
    return _firma_ecdsa(_segreto(variante, torneo_id, utente), BL.messaggio_sessione(torneo_id, sfida, chiave, fornitore, variante))


def firma_domanda(variante: str, torneo_id: int, sfida: str, utente: int = 11) -> str:
    """Quello che fa il servizio alla domanda a sorpresa (D187)."""
    return _firma_ecdsa(_segreto(variante, torneo_id, utente), BL.messaggio_domanda(torneo_id, sfida, variante))


async def prepara_build(torneo_id: int, utente: int, variante: str = PREDEFINITA) -> int:
    """
    Il torneo chiede l'AC, la persona è iscritta, il driver è nella riserva, il download ha chiesto la build con quel driver, il
    costruttore l'ha registrata e il Desktop l'ha scaricata (percorso vero del server, tranne la scelta a caso del driver).
    """
    tornei_repo = S.repo  # quello del test (le fixture lo cambiano)
    await tornei_repo._pool.execute("UPDATE tornei SET ac_richiesto = TRUE WHERE id = $1", torneo_id)  # l'impostazione del torneo (scheda TR1)
    if not await tornei_repo.e_iscritto(torneo_id, utente):
        await tornei_repo.iscrivi(torneo_id, utente)
    d = VARIANTI_PROVA[variante][0]
    await B.registra_variante_driver(d, "2026-12", datetime.now(timezone.utc))
    esistente = await tornei_repo.build_per_variante(torneo_id, utente, variante)
    if esistente is not None:
        return esistente["id"]
    # Il costruttore ha già fatto la richiesta di ricambio in coda (D187) con il suo driver: qui si chiede quella del test.
    await tornei_repo._pool.execute("UPDATE ac_richieste_build SET stato = 'fatta' WHERE torneo_id = $1 AND user_id = $2 AND stato = 'in_coda' "
                                    "AND sha_driver <> $3", torneo_id, utente, d)
    await tornei_repo.chiedi_build(torneo_id, utente, d)
    m, f = manifesto_build(torneo_id, utente, variante)
    build_id = await B.registra_build(m, f, AMB_BUILD)
    assert (await tornei_repo.prendi_build_da_scaricare(torneo_id, utente))["id"] == build_id
    return build_id


async def prepara_sessione(torneo_id: int, utente: int, pc: PcFinto | None = None, variante: str = PREDEFINITA) -> None:
    """La chiave del torneo del PC registrata con la sfida del server e la firma del segreto della build."""
    pc = pc or PC
    await prepara_build(torneo_id, utente, variante)
    sfida = (await S.emetti_nonce(utente))["nonce"]
    await B.registra_sessione(utente, {"torneo": torneo_id, "sfida": sfida, "chiave": pc.chiave, "fornitore": "tpm", "build": variante,
                                       "firma_build": firma_sessione(variante, torneo_id, sfida, pc.chiave, utente=utente)})


async def firmato(match_id: int, rapporto: dict, utente: int = 11, pc: PcFinto | None = None, **extra) -> dict:
    """
    Il corpo di `POST /api/ac/rapporto` con un rapporto firmato dalla chiave del torneo (nonce nuovo dal server). Se il rapporto non
    dice la variante si usa quella predefinita; una variante di `variante_di_prova` ha la sua build; un'altra resta senza build.
    """
    r = copy.deepcopy(rapporto)
    driver = r.setdefault("driver", {})
    if driver.get("variante") is None:
        driver["variante"] = PREDEFINITA
    match = await S.repo.match(match_id)
    if match is not None:
        variante = driver["variante"] if driver["variante"] in VARIANTI_PROVA else PREDEFINITA
        await prepara_sessione(match["torneo_id"], utente, pc, variante)
    r["nonce"] = (await S.emetti_nonce(utente))["nonce"]
    return {"match": match_id, "risposta": (pc or PC).risposta(r)} | extra
