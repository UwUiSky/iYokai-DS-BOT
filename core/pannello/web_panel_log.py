"""
core/pannello/web_panel_log.py
==============================
Pagina «Log personalizzati» del pannello (D16): per ogni evento il canale tutto suo (LOG-016) e il testo scritto dal server (LOG-026); i due
forum delle viste. Le stesse funzioni di `/admin-log rotta|formato|vista-forum` (`log_personalizza_servizio.imposta_rotta|imposta_formato|imposta_forum`).
Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91), LOG-016, LOG-026
Dipende da: core/log/log_personalizza_servizio.py
"""

from __future__ import annotations

from aiohttp import web

from core import log_forum_service, log_personalizza_servizio as servizio
from core.i18n import ErroreTesto
from core.log_eventi_logic import INTERRUTTORI
from core.log_personalizza_logic import FORMATI_DATA, FORMATO_DATA_BASE, FORMATO_MAX
from core.repositories.log_personalizza_repo import log_personalizza_repo

ERRORI = (
    "logpers_evento_sconosciuto", "logpers_rotta_canale_no", "logpers_rotta_serve_canale_log", "logpers_rotta_permessi",
    "log_config_nel_forum_mi_mancano_dei",
)
ESITI = {"ok": ("pw_logp_ok", False), "niente": ("pw_logp_niente", False), "non_valido": ("pw_logp_non_valido", True), **{c: (c, True) for c in ERRORI}}


def registra_rotte(app: web.Application, *, bot, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        pers = await log_personalizza_repo.carica(guild.id)
        forum = await log_forum_service.log_forum_repo.forum_del_server(guild.id)
        righe = [
            (chiave, voce[0], pers.rotte.get(chiave), (pers.formati.get(chiave) or ("", FORMATO_DATA_BASE))[0], (pers.formati.get(chiave) or ("", FORMATO_DATA_BASE))[1])
            for chiave, voce in INTERRUTTORI.items()
        ]
        canali = [(c.id, c.name) for c in sorted(guild.text_channels, key=lambda c: c.position)][:1000]
        forums = [(c.id, c.name) for c in sorted(getattr(guild, "forums", []), key=lambda c: c.position)][:200]
        return pagina(
            request, "log_personalizzati.html", guild=guild, righe=righe, canali=canali, forums=forums, forum_scelti=forum,
            dimensioni=servizio.DIMENSIONI, formati=[(k, v) for k, v in FORMATI_DATA.items()], formato_max=FORMATO_MAX,
            esito_logp=ESITI.get(request.query.get("e", "")),
        )

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/log-personalizzati?e="
        pers = await log_personalizza_repo.carica(guild.id)
        forum_attuali = await log_forum_service.log_forum_repo.forum_del_server(guild.id)
        cambiato = False
        try:
            for chiave in INTERRUTTORI:
                canale_testo = str(form.get(f"canale_{chiave}", "")).strip()
                if not (canale_testo == "" or (canale_testo.isascii() and canale_testo.isdigit() and len(canale_testo) <= 20)):
                    return vai(indietro + "non_valido")
                canale_id = int(canale_testo) if canale_testo else None
                if canale_id != pers.rotte.get(chiave):
                    canale = guild.get_channel(canale_id) if canale_id else None
                    if canale_id and canale is None:
                        return vai(indietro + "non_valido")
                    await servizio.imposta_rotta(guild, chiave, canale)
                    cambiato = True
                testo = str(form.get(f"testo_{chiave}", "")).strip()[: FORMATO_MAX + 1]
                data = str(form.get(f"data_{chiave}", FORMATO_DATA_BASE))
                attuale = pers.formati.get(chiave)
                if len(testo) > FORMATO_MAX or data not in FORMATI_DATA:
                    return vai(indietro + "non_valido")
                if (testo, data if testo else FORMATO_DATA_BASE) != ((attuale[0], attuale[1]) if attuale else ("", FORMATO_DATA_BASE)):
                    if await servizio.imposta_formato(guild.id, chiave, testo or None, data):
                        cambiato = True
            for dimensione in servizio.DIMENSIONI:
                testo = str(form.get(f"forum_{dimensione}", "")).strip()
                if not (testo == "" or (testo.isascii() and testo.isdigit() and len(testo) <= 20)):
                    return vai(indietro + "non_valido")
                forum_id = int(testo) if testo else None
                if forum_id != forum_attuali.get(dimensione):
                    forum = guild.get_channel(forum_id) if forum_id else None
                    if forum_id and forum is None:
                        return vai(indietro + "non_valido")
                    await servizio.imposta_forum(guild, dimensione, forum)
                    cambiato = True
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ERRORI else "non_valido"))
        return vai(indietro + ("ok" if cambiato else "niente"))

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/log-personalizzati", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/log-personalizzati", salva)
