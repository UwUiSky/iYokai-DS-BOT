"""
core/pannello/web_panel_rilasci.py
==================================
I rilasci di iYokai Desktop ospitati dal pannello (AG, D163, #108): `GET /api/desktop/versione?canale=` serve il manifesto
firmato così com'è, `GET /scarica/<percorso>` serve i file dell'elenco ammesso dal manifesto (installatore, ffmpeg e il
suo sorgente) con `Content-Length`, `ETag` (lo SHA-256), `Range` per riprendere il download e un limite per indirizzo.
Dal client arriva solo il percorso: mai un nome di file preso com'è, mai `..`, e il file deve pesare quanto dice il manifesto.
Funzioni coperte: SPEC D.16 (#108)
Dipende da: core/base/rilasci.py, core/pannello/web_panel_logic.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from aiohttp import web
from aiohttp.web_fileresponse import FileResponse

from core import rilasci
from core.web_panel_logic import LimiteFrequenza


def _json(dati, stato: int = 200, **intestazioni) -> web.Response:
    return web.Response(
        text=json.dumps(dati, ensure_ascii=False), status=stato, content_type="application/json", headers=intestazioni
    )


def registra_rotte(app: web.Application, *, ip, archivio: rilasci.Archivio) -> None:
    limite_versione = LimiteFrequenza(30, 60)
    limite_scarica = LimiteFrequenza(20, 60)  # una ripresa del download conta come una richiesta

    async def versione(request: web.Request) -> web.Response:
        if not limite_versione.consenti(ip(request)):
            return _json({"errore": "troppe_richieste"}, 429)
        canale = request.query.get("canale", "stabile")
        if canale not in rilasci.CANALI:
            return _json({"errore": "canale_non_valido"}, 400)
        rilascio = (await archivio.stato()).correnti.get(canale)
        if rilascio is None:
            return _json({"errore": "nessun_rilascio"}, 404)
        etag = '"' + hashlib.sha256(rilascio.grezzo + rilascio.firma.encode()).hexdigest()[:32] + '"'
        if request.headers.get("If-None-Match") == etag:
            return web.Response(status=304, headers={"ETag": etag})
        return _json({"manifesto": rilascio.manifesto, "firma": rilascio.firma}, 200, ETag=etag, **{"Cache-Control": "public, max-age=60"})

    versione.ambito = None  # nessun token: serve anche a chi deve aggiornarsi per poter entrare

    async def scarica(request: web.Request) -> web.StreamResponse:
        if not limite_scarica.consenti(ip(request)):
            return web.Response(status=429, text="troppe_richieste")
        percorso = request.match_info["percorso"]
        voce = (await archivio.stato()).scaricabili.get(percorso) if rilasci.PERCORSO_DOWNLOAD.match(percorso) and not any(p.startswith(".") for p in percorso.split("/")) else None
        if voce is None:
            return web.Response(status=404, text="non_trovato")
        radice = archivio.radice.resolve()
        file = (radice / percorso).resolve()
        try:
            file.relative_to(radice)
            peso = file.stat().st_size if file.is_file() else -1
        except (ValueError, OSError):
            peso = -1
        if peso != voce["dimensione"]:  # il file non c'è o non è quello del manifesto: meglio niente che quello sbagliato
            return web.Response(status=404, text="non_trovato")
        risposta = FileResponse(file, chunk_size=256 * 1024)
        risposta.headers.update({
            "Content-Type": "application/octet-stream",
            "Content-Disposition": f'attachment; filename="{file.name}"',
            "Cache-Control": "public, max-age=3600",
            "X-Content-Type-Options": "nosniff",
            "X-Iyokai-Sha256": voce["sha256"],
        })
        return risposta

    scarica.ambito = None
    app.router.add_get("/api/desktop/versione", versione)
    app.router.add_get(r"/scarica/{percorso:[A-Za-z0-9._\-]{1,120}(?:/[A-Za-z0-9._\-]{1,120}){1,2}}", scarica)
