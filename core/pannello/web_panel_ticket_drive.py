"""
core/pannello/web_panel_ticket_drive.py
=======================================
«Collega Google Drive» e «Scollega» della pagina «Ticket: impostazioni» (TKT-073, #157, D16) e il ritorno da Google
(`/ticket/drive/callback`). Tutto passa da `core/ticket/ticket_archivio_drive.py`, lo stesso punto del comando. Solo admin del
server; ogni scrittura con CSRF e Origin; lo stato di 10 minuti è legato alla sessione del pannello e al server, e al
ritorno si ricontrolla che la persona sia ancora admin. Senza le chiavi di Google le rotte rispondono con l'esito
«spento» e la pagina dice cosa manca. Nell'indirizzo va solo un codice di esito, mai un testo né un token.
Funzioni coperte: SPEC §13.22 (TKT-073)
Dipende da: core/ticket/ticket_archivio_drive.py, core/web/panel_bridge.py
"""

from __future__ import annotations

from aiohttp import web

from core import panel_bridge, ticket_archivio_drive as drive, web_panel_accesso as accesso, web_panel_logic as regole


def registra_rotte(app: web.Application, *, bot, errore, server, scrittura, chiave_utente, chiave_token) -> None:
    limite = regole.LimiteFrequenza(10, 60)  # per persona: ogni collegamento scrive nel database

    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    def pagina_server(guild_id: int, esito: str) -> str:
        return f"/server/{guild_id}/ticket/impostazioni?e={esito}"

    async def collega(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        _, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        utente = request[chiave_utente]
        if not drive.acceso():
            return vai(pagina_server(guild.id, "drive_spento"))
        if not drive.cifratura_pronta():
            return vai(pagina_server(guild.id, "drive_senza_cifratura"))
        if not limite.consenti(f"drive:{utente}"):
            return errore(request, 429, "pw_err_troppi_tentativi", "pw_err_aspetta_un_minuto_e_riprova")
        try:
            segreto = await drive.crea_stato(guild.id, utente, regole.impronta(request[chiave_token]))
        except (drive.DriveSpento, drive.CollegamentoFallito):
            return vai(pagina_server(guild.id, "drive_fallito"))
        return vai(drive.url_collegamento(segreto))

    async def scollega(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        _, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        return vai(pagina_server(guild.id, "ok_drive_tolto" if await drive.scollega(guild.id) else "drive_niente"))

    async def ritorno(request: web.Request) -> web.StreamResponse:
        utente = request.get(chiave_utente)
        if utente is None:
            return vai("/accedi")
        if not drive.acceso():
            raise web.HTTPNotFound()
        segreto = str(request.query.get("state", ""))[:200]
        sessione = regole.impronta(request[chiave_token])
        if request.query.get("error"):  # la persona ha detto no a Google
            guild_id = await drive.annulla_collegamento(segreto, sessione)
            return vai(pagina_server(guild_id, "drive_annullato") if guild_id else "/")

        async def ammesso(guild_id: int, user_id: int) -> bool:
            return user_id == utente and await panel_bridge.server_gestibile(bot, guild_id, user_id, richiesto=accesso.ADMIN) is not None

        try:
            guild_id, _ = await drive.completa_collegamento(
                segreto, str(request.query.get("code", ""))[:512], sessione, ammesso=ammesso
            )
        except drive.CollegamentoFallito as exc:
            return vai(pagina_server(exc.guild_id, "drive_fallito") if exc.guild_id else "/")
        return vai(pagina_server(guild_id, "ok_drive"))

    app.router.add_post(r"/server/{guild_id:\d{1,20}}/ticket/drive/collega", collega)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/ticket/drive/scollega", scollega)
    app.router.add_get("/ticket/drive/callback", ritorno)
