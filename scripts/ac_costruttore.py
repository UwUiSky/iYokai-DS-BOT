#!/usr/bin/env python3
"""
scripts/ac_costruttore.py
=========================
Lato server delle build di iYokai AC (D197), per l'owner con accesso al server: niente rotte pubbliche nuove.
  coda                               le build chieste (torneo, persona, driver scelto a caso dalla riserva), in JSON
  registra MANIFESTO.json FIRMA.sig  registra una build fatta con ac_driver/strumenti/costruisci.py (firma dell'owner)
  riserva-registra LOTTO DATA SHA... varianti del driver attestate da Microsoft (DATA = AAAA-MM-GG dell'attestazione)
  riserva-stato                      quante varianti per lotto e stato (per decidere il lotto del mese dopo)
  riserva-ritira SHA MOTIVO          ritira subito una variante: nessun nuovo download la usa più
Il file zip del pacchetto va messo nella cartella dei rilasci al percorso scritto nel manifesto.
Funzioni coperte: SPEC D.18 (#179, D197)
"""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


async def esegui(argomenti: list[str]) -> int:
    from core import ac_build_servizio as build
    from core.database import db
    from core.iyokai_ac_logic import ErroreAC

    await db.connect()
    try:
        comando, resto = argomenti[0], argomenti[1:]
        if comando == "coda" and not resto:
            righe = await build.coda_richieste_build(100)
            print(json.dumps([{"torneo": r["torneo_id"], "utente": r["user_id"], "driver": r["sha_driver"]} for r in righe], indent=2))
        elif comando == "registra" and len(resto) == 2:
            manifesto = json.loads(Path(resto[0]).read_text(encoding="utf-8"))
            print("build registrata:", await build.registra_build(manifesto, Path(resto[1]).read_text(encoding="ascii").strip()))
        elif comando == "riserva-registra" and len(resto) >= 3:
            quando = datetime.fromisoformat(resto[1]).replace(tzinfo=timezone.utc)
            for sha in resto[2:]:
                print(sha, "nuova" if await build.registra_variante_driver(sha, resto[0], quando) else "già presente")
        elif comando == "riserva-stato" and not resto:
            for r in await build.riserva_driver():
                print(r["lotto"], r["stato"], r["quante"], r["ultima"])
        elif comando == "riserva-ritira" and len(resto) == 2:
            print("ritirata" if await build.ritira_variante_driver(resto[0], resto[1]) else "non trovata o già ritirata")
        else:
            print(__doc__)
            return 64
        return 0
    except ErroreAC as e:
        print("rifiutata:", e)
        return 1
    finally:
        await db.close()


def main() -> int:
    if not sys.argv[1:]:
        print(__doc__)
        return 64
    return asyncio.run(esegui(sys.argv[1:]))


if __name__ == "__main__":
    sys.exit(main())
