"""
scripts/prepara_env.py
======================
Prepara il file .env per scripts/installa.sh (AU, D161): lo crea da .env.example con i segreti che sono solo nostri già
generati (password del database, del Lavalink, chiavi del pannello e di cifratura); se c'è già, non cambia MAI una riga: aggiunge
in fondo solo le variabili nuove che mancano. Non stampa mai un valore segreto: solo i nomi.
Uso:  python3 scripts/prepara_env.py prepara [--env .env] [--esempio .env.example]
      python3 scripts/prepara_env.py mancanti [--env .env]       (nomi delle variabili da compilare a mano)
      python3 scripts/prepara_env.py db-password [--env .env]      (la password dentro DATABASE_URL, per il solo shell)
Valori che l'owner dà: variabili d'ambiente IYOKAI_IN_<NOME> (es. IYOKAI_IN_YOKAI_BOT_TOKEN), usate solo per un .env nuovo
o per variabili appena aggiunte.
Funzioni coperte: SPEC D.14 (AU, #108)
"""

from __future__ import annotations

import argparse
import base64
import os
import re
import secrets
import sys
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

RIGA_VARIABILE = re.compile(r"^([A-Z][A-Z0-9_]*)=(.*)$")
SEGNAPOSTO = "CAMBIAMI"
# Da compilare a mano: solo l'owner li ha.
# Sono quelli senza cui `core/base/config.py` ferma il bot: un test confronta i due elenchi.
DA_COMPILARE = (
    "YOKAI_BOT_TOKEN", "YOKAI_CREATOR_TOKEN", *(f"MUSIC_TOKEN_{i}" for i in range(1, 6)), "OWNER_ID", "MAIN_GUILD_ID",
)
# Chiavi a 32 byte in base64 (AES-256-GCM) e password: generate da noi.
CHIAVI_CIFRATURA = ("OAUTH_ENCRYPTION_KEY", "VERIFY_IP_ENCRYPTION_KEY", "TICKET_TRASCRIZIONI_KEY", "LOG_TESTI_KEY")
SEGRETI_TESTO = {"LAVALINK_PASSWORD": 24, "WEB_PANEL_SECRET_KEY": 48, "COPIE_DB_CHIAVE": 48, "AC_CONFRONTI_CHIAVE": 48}
NOME_DATABASE = "iyokai_bot"
UTENTE_DATABASE = "iyokai"


def genera_valore(nome: str) -> str | None:
    """Il segreto nuovo per una variabile che è solo nostra, altrimenti None."""
    if nome in CHIAVI_CIFRATURA:
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
    if nome in SEGRETI_TESTO:
        return secrets.token_urlsafe(SEGRETI_TESTO[nome])
    return None


def url_database(password: str) -> str:
    return f"postgresql://{UTENTE_DATABASE}:{quote(password, safe='')}@127.0.0.1:5432/{NOME_DATABASE}"


def variabili(testo: str) -> dict[str, str]:
    """Le variabili non commentate (l'ultima vince, come python-dotenv)."""
    trovate: dict[str, str] = {}
    for riga in testo.splitlines():
        m = RIGA_VARIABILE.match(riga)
        if m:
            trovate[m.group(1)] = m.group(2)
    return trovate


def valore_nuovo(nome: str, valore_esempio: str, dati: dict[str, str], password_db: str) -> str:
    """Cosa scrivere per una variabile nuova: il valore dell'owner, quello generato, o l'esempio."""
    if dati.get(nome):
        return dati[nome]
    if nome == "DATABASE_URL" and SEGNAPOSTO in valore_esempio:
        return url_database(password_db)
    if valore_esempio.strip() in ("", SEGNAPOSTO):
        generato = genera_valore(nome)
        if generato:
            return generato
    return valore_esempio


def unisci_env(esempio: str, esistente: str | None, dati: dict[str, str] | None = None, password_db: str | None = None) -> tuple[str, list[str]]:
    """(nuovo testo, nomi delle variabili aggiunte). Le righe che ci sono già non si toccano."""
    dati = dati or {}
    password_db = password_db or secrets.token_urlsafe(24)
    if esistente is None:
        righe = []
        aggiunte = []
        for riga in esempio.splitlines():
            m = RIGA_VARIABILE.match(riga)
            if m:
                riga = f"{m.group(1)}={valore_nuovo(m.group(1), m.group(2), dati, password_db)}"
                aggiunte.append(m.group(1))
            righe.append(riga)
        return "\n".join(righe) + "\n", aggiunte
    presenti = variabili(esistente)
    nuove = [(m.group(1), m.group(2)) for m in map(RIGA_VARIABILE.match, esempio.splitlines()) if m and m.group(1) not in presenti]
    if not nuove:
        return esistente, []
    testo = esistente if esistente.endswith("\n") or not esistente else esistente + "\n"
    testo += "\n# --- Aggiunte da scripts/installa.sh (variabili nuove) ---\n"
    for nome, esempio_valore in nuove:
        testo += f"{nome}={valore_nuovo(nome, esempio_valore, dati, password_db)}\n"
    return testo, [n for n, _ in nuove]


def mancanti(testo: str) -> list[str]:
    """Nomi delle variabili da compilare a mano che sono vuote o segnaposto."""
    dati = variabili(testo)
    return [n for n in DA_COMPILARE if dati.get(n, "").strip() in ("", "0", SEGNAPOSTO)]


def password_database(testo: str) -> str | None:
    """La password in DATABASE_URL, o None se manca o è il segnaposto."""
    url = variabili(testo).get("DATABASE_URL", "").strip().strip("\"'")
    if not url:
        return None
    password = unquote(urlsplit(url).password or "")
    return None if password in ("", SEGNAPOSTO) else password


def scrivi_riservato(percorso: Path, testo: str) -> None:
    """Scrive il file con permessi 600 fin dalla creazione, in due tempi."""
    tmp = percorso.with_name(percorso.name + ".nuovo")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(testo)
    os.chmod(tmp, 0o600)
    os.replace(tmp, percorso)


def dati_dall_ambiente() -> dict[str, str]:
    prefisso = "IYOKAI_IN_"
    return {k[len(prefisso):]: v.strip() for k, v in os.environ.items() if k.startswith(prefisso) and v.strip()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("comando", choices=("prepara", "mancanti", "db-password"))
    ap.add_argument("--env", default=".env")
    ap.add_argument("--esempio", default=".env.example")
    a = ap.parse_args(argv)
    env = Path(a.env)
    if a.comando == "prepara":
        esempio = Path(a.esempio).read_text(encoding="utf-8")
        esistente = env.read_text(encoding="utf-8") if env.exists() else None
        testo, aggiunte = unisci_env(esempio, esistente, dati_dall_ambiente())
        if esistente is None:
            scrivi_riservato(env, testo)
            print(f"creato {env} con {len(aggiunte)} variabili")
        elif aggiunte:
            scrivi_riservato(env, testo)
            print("aggiunte: " + ", ".join(aggiunte))
        else:
            os.chmod(env, 0o600)
            print("nessuna variabile nuova")
        return 0
    testo = env.read_text(encoding="utf-8") if env.exists() else ""
    if a.comando == "mancanti":
        print("\n".join(mancanti(testo)))
        return 0
    password = password_database(testo)
    if password is None:
        return 1
    sys.stdout.write(password)  # solo per la sostituzione di comando dello shell, mai a video
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
