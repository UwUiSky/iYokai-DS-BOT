"""
core/pannello/web_panel_editor_immagini.py
==========================================
Gli editor con anteprima dell'immagine di benvenuto e della rank card del server (SPEC §24.5). L'anteprima è il PNG vero,
disegnato dallo stesso codice del bot con dati d'esempio: si vede prima di salvare. Le regole stanno nei punti unici (D16)
`core/utilita/benvenuto_immagine.py` e `core/economia/card_server.py`, gli stessi dei comandi.
Funzioni coperte: SPEC §24.5 (#91), NF-11, LIV-053, LIV-055, LIV-056, LIV-057
Dipende da: core/pannello/web_panel_immagini.py (caricamento), core/immagini/safe_image.py (sandbox)
"""

from __future__ import annotations

import dataclasses
import logging
from urllib.parse import urlencode

from aiohttp import web

from core import benvenuto_immagine as benvenuto
from core import card_server, web_editor
from core import web_panel_immagini as immagini
from core import welcome_image as disegno
from core.database import db
from core.i18n import ErroreTesto
from core.rank_card_image import COLORE_DI_BASE, DatiRankCard, render_rank_card
from core.repositories.greetings_repo import greetings_repo
from core.repositories.leveling_repo import leveling_repo
from core.repositories.leveling_settings_repo import leveling_settings_repo
from core.safe_image import SandboxNonDisponibile, run_image_task
from core.sfondi_pronti import SFONDI_PRONTI
from core.web_panel_lingua import lingua_di
from core.web_panel_logic import LimiteFrequenza

logger = logging.getLogger("iyokai.pannello")

CAMPI_TESTO = ("modello", "forma", "colore", "titolo", "testo", "ordine", "allineamento", "colore_nome")
CAMPI_NUMERO = ("opacita", "larghezza", "altezza")
ANTEPRIME_AL_MINUTO = 30  # ogni anteprima è un disegno: lavoro vero
NOME_ESEMPIO = "iYokai"
# valore salvato -> chiave del testo che lo descrive
NOMI = {
    "tondo": "pw_edimg_tondo", "quadrato": "pw_edimg_quadrato", "insieme": "pw_edimg_insieme",
    "immagine_prima": "pw_edimg_immagine_prima", "solo_immagine": "pw_edimg_solo_immagine",
    "sinistra": "pw_edimg_sinistra", "centro": "pw_edimg_centro", "destra": "pw_edimg_destra",
}


def campi_benvenuto(form) -> dict:
    """I campi del modulo (o dell'indirizzo dell'anteprima) per il punto unico; un numero storto è `ErroreTesto`."""
    campi: dict = {c: str(form[c]).strip()[:200] for c in CAMPI_TESTO if c in form}
    campi["testo"] = campi.get("testo") or benvenuto.TOGLI  # la casella vuota toglie il testo
    campi["titolo"] = campi.get("titolo") or None
    for c in CAMPI_NUMERO:
        valore = str(form.get(c, "")).strip()
        if valore and not (valore.isascii() and valore.isdigit() and len(valore) <= 4):
            raise ErroreTesto("pw_rmenu_non_valido")
        campi[c] = int(valore) if valore else None
    campi["trasparente"] = form.get("trasparente") == "1"
    return campi


def _valori_benvenuto(dati, ordine: str, attiva: bool) -> dict:
    """I valori da mostrare nel modulo e da mettere nell'indirizzo dell'anteprima."""
    return {
        "attiva": attiva, "modello": dati.modello, "forma": dati.forma, "colore": dati.colore_testo, "titolo": dati.titolo,
        "opacita": dati.opacita, "testo": dati.testo, "ordine": ordine, "allineamento": dati.allineamento,
        "colore_nome": dati.colore_nome, "larghezza": dati.larghezza, "altezza": dati.altezza, "trasparente": dati.trasparente,
    }


def _indirizzo(base: str, valori: dict) -> str:
    return base + "?" + urlencode({k: ("1" if v is True else v) for k, v in valori.items() if v is not None and v is not False})


def registra_rotte(app: web.Application, *, pagina, server, scrittura, caricamento, chiave_utente) -> None:  # noqa: C901 (contiene le rotte: ognuna è una funzione a sé)
    limite = LimiteFrequenza(ANTEPRIME_AL_MINUTO, 60)

    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    def png(dati: bytes) -> web.Response:
        return web.Response(body=dati, content_type="image/png", headers={"Cache-Control": "no-store"})

    async def segna(guild, request: web.Request, cosa: str) -> None:
        await db._record_config_change(guild.id, request[chiave_utente], "setting", cosa, None, "pannello")

    async def disegna(request: web.Request, funzione, *argomenti) -> web.Response:
        if not limite.consenti(f"u:{request[chiave_utente]}"):
            return web.Response(status=429)
        try:
            return png(await run_image_task(funzione, *argomenti))
        except SandboxNonDisponibile:
            logger.warning("Anteprima dell'editor: sandbox ferma.")
            return web.Response(status=503)
        except Exception:  # noqa: BLE001 - sfondo rotto: l'editor resta usabile
            logger.warning("Anteprima dell'editor non disegnata.", exc_info=True)
            return web.Response(status=503)

    async def file_caricato(request: web.Request) -> tuple[bytes | None, web.StreamResponse | None]:
        """I byte di un'immagine dal modulo di caricamento, già controllati nel tipo e nei pixel dichiarati."""
        campi, rifiuto = await caricamento(request)
        if rifiuto is not None:
            return None, rifiuto
        dati = campi.get(immagini.CAMPO_FILE) or b""
        try:
            immagini.controlla_byte_immagine(dati)
        except immagini.ImmagineRifiutata as errore:
            raise ErroreTesto(errore.chiave) from errore
        return dati, None

    # ------------------------------------------------ immagine di benvenuto
    async def mostra_benvenuto(request, guild, valori: dict, *, errore=None, salvato=False, codice=200):
        attuale = await greetings_repo.get_config(guild.id)
        return pagina(
            request, "editor_benvenuto_immagine.html", codice, guild=guild, v=valori, errore_testo=errore, salvato=salvato,
            anteprima=_indirizzo(f"/server/{guild.id}/editor/benvenuto/anteprima.png", valori) if errore is None else None,
            ha_sfondo=attuale.welcome_image_has_background, benvenuto_spento=not attuale.welcome_enabled,
            modelli=tuple(disegno.MODELLI), forme=disegno.FORME, ordini=benvenuto.ORDINI, allineamenti=disegno.ALLINEAMENTI,
            limiti=disegno, nomi=NOMI,
        )

    async def salvati(guild) -> dict:
        c = await greetings_repo.get_config(guild.id)
        return _valori_benvenuto(*benvenuto.scelta(c), c.welcome_image_enabled)

    async def pagina_benvenuto(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request)
        if rifiuto is not None:
            return rifiuto
        return await mostra_benvenuto(request, guild, await salvati(guild), salvato=request.query.get("e") == "ok")

    async def azione_benvenuto(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        if form.get("azione") == "togli_sfondo":
            await greetings_repo.clear_welcome_background(guild.id)
            await segna(guild, request, "benvenuto")
            return vai(f"/server/{guild.id}/editor/benvenuto/immagine?e=ok")
        attiva = form.get("attiva") == "1"
        try:
            campi = campi_benvenuto(form)
            dati, ordine = benvenuto.scelta(await greetings_repo.get_config(guild.id), **campi)
        except ErroreTesto as errore:
            return await mostra_benvenuto(request, guild, await salvati(guild), errore=errore.testo(lingua_di(request)), codice=400)
        if form.get("azione") != "salva":
            return await mostra_benvenuto(request, guild, _valori_benvenuto(dati, ordine, attiva))
        await benvenuto.salva(guild.id, attiva, **campi)
        await segna(guild, request, "benvenuto")
        return vai(f"/server/{guild.id}/editor/benvenuto/immagine?e=ok")

    async def sfondo_benvenuto(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request)
        if rifiuto is not None:
            return rifiuto
        try:
            dati, rifiuto = await file_caricato(request)
            if rifiuto is not None:
                return rifiuto
            await greetings_repo.set_welcome_background(guild.id, await benvenuto.sfondo_da_byte(dati))
        except ErroreTesto as errore:
            return await mostra_benvenuto(request, guild, await salvati(guild), errore=errore.testo(lingua_di(request)), codice=400)
        await segna(guild, request, "benvenuto")
        return vai(f"/server/{guild.id}/editor/benvenuto/immagine?e=ok")

    async def anteprima_benvenuto(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request)
        if rifiuto is not None:
            return rifiuto
        attuale = await greetings_repo.get_config(guild.id)
        try:
            dati, _ = benvenuto.scelta(attuale, **campi_benvenuto(request.query))
        except ErroreTesto:
            return web.Response(status=400)
        dati = dataclasses.replace(
            dati, nome=NOME_ESEMPIO, numero=guild.member_count or 0, testo=web_editor.anteprima_benvenuto(guild, dati.testo) if dati.testo else "",
        )
        sfondo = await greetings_repo.get_welcome_background(guild.id) if attuale.welcome_image_has_background else None
        return await disegna(request, disegno.render_welcome_image, dati, None, sfondo)

    # ------------------------------------------------ rank card del server
    async def mostra_card(request, guild, *, colore=None, sfondi=None, errore=None, salvato=False, codice=200):
        c = (await leveling_settings_repo.get_config(guild.id, fresco=True)).impostazioni
        colore, sfondi = c.card_colore if colore is None else colore, c.card_images if sfondi is None else sfondi
        return pagina(
            request, "editor_card.html", codice, guild=guild, colore=colore, sfondi=sfondi, errore_testo=errore, salvato=salvato,
            ha_sfondo=await leveling_repo.get_sfondo_server(guild.id) is not None, pronti=SFONDI_PRONTI,
            anteprima=_indirizzo(f"/server/{guild.id}/editor/card/anteprima.png", {"colore": colore, "sfondi": sfondi}),
        )

    async def pagina_card(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        return await mostra_card(request, guild, salvato=request.query.get("e") == "ok")

    async def azione_card(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        try:
            if form.get("azione") == "togli_sfondo":
                await card_server.salva(guild.id, togli_sfondo=True)
            elif form.get("azione") == "pronto":
                await card_server.salva(guild.id, sfondo=await card_server.sfondo_dal_catalogo(str(form.get("pronto", ""))[:20]))
            else:
                colore, sfondi = card_server.colore_card(str(form.get("colore", ""))[:7]), form.get("sfondi") == "1"
                if form.get("azione") != "salva":
                    return await mostra_card(request, guild, colore=colore, sfondi=sfondi)
                await card_server.salva(guild.id, colore=colore, sfondi=sfondi)
        except ErroreTesto as errore:
            return await mostra_card(request, guild, errore=errore.testo(lingua_di(request)), codice=400)
        await segna(guild, request, "rank_card")
        return vai(f"/server/{guild.id}/editor/card?e=ok")

    async def sfondo_card(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        try:
            dati, rifiuto = await file_caricato(request)
            if rifiuto is not None:
                return rifiuto
            await card_server.salva(guild.id, sfondo=await card_server.sfondo_da_byte(dati))
        except ErroreTesto as errore:
            return await mostra_card(request, guild, errore=errore.testo(lingua_di(request)), codice=400)
        await segna(guild, request, "rank_card")
        return vai(f"/server/{guild.id}/editor/card?e=ok")

    async def anteprima_card(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        try:
            colore = card_server.colore_card(request.query.get("colore", "")[:7])
        except ErroreTesto:
            return web.Response(status=400)
        dati = DatiRankCard(
            nome=NOME_ESEMPIO, livello=12, xp_nel_livello=640, xp_richiesti=1000, xp_totale=12640, posizione=3, coin=2500,
            colore=colore if colore.startswith("#") else COLORE_DI_BASE,
        )
        sfondo = await leveling_repo.get_sfondo_server(guild.id) if request.query.get("sfondi") == "1" else None
        return await disegna(request, render_rank_card, dati, None, sfondo)

    base = r"/server/{guild_id:\d{1,20}}/editor"
    app.router.add_get(base + "/benvenuto/immagine", pagina_benvenuto)
    app.router.add_post(base + "/benvenuto/immagine", azione_benvenuto)
    app.router.add_post(base + "/benvenuto/sfondo", sfondo_benvenuto)
    app.router.add_get(base + "/benvenuto/anteprima.png", anteprima_benvenuto)
    app.router.add_get(base + "/card", pagina_card)
    app.router.add_post(base + "/card", azione_card)
    app.router.add_post(base + "/card/sfondo", sfondo_card)
    app.router.add_get(base + "/card/anteprima.png", anteprima_card)
