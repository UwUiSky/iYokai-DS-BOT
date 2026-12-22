"""
core/pannello/web_panel_altre.py
================================
Pagina «Altre impostazioni» del pannello (D16, #91): pacchetti delle carte, canale del telefono, eventi casuali, citazioni e link corti, risposte globali,
eventi della voce AI, azioni di un filtro AutoMod, testo di un avviso, istanza NSFW e nome di un codice invito. Le stesse funzioni dei comandi:
`core/base/altre_impostazioni_servizio.py` (e `nsfw_servizio.imposta_autopost`). Solo admin; ogni scrittura con CSRF e Origin (da `scrittura`).
Funzioni coperte: SPEC §24.15 (WP1, #91)
Dipende da: core/base/altre_impostazioni_servizio.py
"""

from __future__ import annotations

from aiohttp import web

from core import altre_impostazioni_servizio as servizio
from core import nsfw_servizio
from core.i18n import ErroreTesto
from core.voce_eventi_logic import EVENTI

ERRORI = (
    "carte_serve_uno", "telefono_permessi", "neg_canale_no", "feedalerts_formato_id_non_valido_usa_2", "feedalerts_nessuna_sottoscrizione_trovata_con_quest",
    "alertgest_nessun_modello_di_fine", "nsfw_ricerca_avviso_attiva", "invites_codice_sconosciuto", "invites_ruolo_non_valido",
    "invites_ruolo_troppo_alto_per_il_bot", "invites_ruolo_troppo_alto_per_te", "invites_troppe_etichette",
)
ESITI = {"ok": ("pw_rmenu_ok", False), "non_valido": ("pw_rmenu_non_valido", True), **{c: (c, True) for c in ERRORI}}


def _id(testo: object) -> int | None:
    testo = str(testo or "").strip()
    return int(testo) if testo.isascii() and testo.isdigit() and len(testo) <= 19 and 0 < int(testo) < 2**63 else None


def registra_rotte(app: web.Application, *, pagina, server, scrittura, chiave_utente) -> None:
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        canali = sorted(guild.text_channels, key=lambda c: c.position)[:1000]
        ruoli = sorted((r for r in guild.roles if r.id != guild.id and not r.managed), key=lambda r: -r.position)[:1000]
        return pagina(
            request, "altre.html", guild=guild, canali=[(c.id, c.name) for c in canali], ruoli=[(r.id, r.name) for r in ruoli],
            eventi=EVENTI, filtri=servizio.FILTRI, azioni=servizio.AZIONI_FILTRO, esito_al=ESITI.get(request.query.get("e", "")),
        )

    async def salva(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/altre?e="
        utente = request[chiave_utente]
        azione = str(form.get("azione", ""))
        si = lambda nome: form.get(nome) == "1"  # noqa: E731
        try:
            if azione == "carte":
                await servizio.imposta_pacchetti_carte(guild.id, base=si("base"), nerd=si("nerd"), gamer=si("gamer"), adulti=si("adulti"))
            elif azione == "telefono":
                canale = _id(form.get("canale"))
                if canale is None:
                    return vai(indietro + "non_valido")
                await servizio.imposta_canale_telefono(guild, canale)
            elif azione == "eventi":
                canale = _id(form.get("canale"))
                if canale is None:
                    return vai(indietro + "non_valido")
                await servizio.imposta_eventi_casuali(guild, canale, si("attivi"))
            elif azione == "messaggi":
                await servizio.imposta_messaggi_automatici(guild.id, citazioni=si("citazioni"), accorcia=si("accorcia"))
            elif azione == "globali":
                await servizio.imposta_risposte_globali(guild.id, si("accese"))
            elif azione == "voce":
                await servizio.imposta_evento_voce(guild.id, str(form.get("evento", "")), si("acceso"))
            elif azione == "filtro":
                scelte = tuple(a for a in servizio.AZIONI_FILTRO if si(a))
                await servizio.imposta_azioni_del_filtro(guild.id, str(form.get("filtro", "")), scelte, utente)
            elif azione == "avviso":
                await servizio.imposta_testo_avviso(guild.id, str(form.get("id_avviso", ""))[:20], str(form.get("testo", ""))[:500], str(form.get("quale", "inizio")))
            elif azione == "nsfw":
                await servizio.imposta_istanza_nsfw(guild.id, si("attivo"), si("conferma"), utente)
            elif azione == "nsfw_autopost":
                canale, minuti = guild.get_channel(_id(form.get("canale")) or 0), str(form.get("minuti", "")).strip()
                if canale is None or not (minuti.isascii() and minuti.isdigit() and 30 <= int(minuti) <= 1440):
                    return vai(indietro + "non_valido")
                tag = str(form.get("tag", "")).strip()[:32] or None
                if tag is not None and len(tag) < 2:
                    return vai(indietro + "non_valido")
                ok, _testo = await nsfw_servizio.imposta_autopost(guild.id, canale, tag, int(minuti), utente)
                if not ok:
                    return vai(indietro + "non_valido")
            elif azione == "invito":
                autore, ruolo_id = guild.get_member(utente), _id(form.get("ruolo"))
                ruolo = guild.get_role(ruolo_id) if ruolo_id else None
                codice, testo = str(form.get("codice", "")).strip()[:64], str(form.get("testo", "")).strip()[:50]
                if autore is None or len(codice) < 2 or not testo or (ruolo_id and ruolo is None):
                    return vai(indietro + "non_valido")
                await servizio.imposta_etichetta_invito(guild, autore, codice, testo, ruolo)
            else:
                return vai(indietro + "non_valido")
        except ErroreTesto as errore:
            return vai(indietro + (errore.chiave if errore.chiave in ERRORI else "non_valido"))
        return vai(indietro + "ok")

    app.router.add_get(r"/server/{guild_id:\d{1,20}}/altre", mostra)
    app.router.add_post(r"/server/{guild_id:\d{1,20}}/altre", salva)
