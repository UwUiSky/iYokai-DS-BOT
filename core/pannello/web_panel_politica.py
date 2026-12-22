"""
core/pannello/web_panel_politica.py
===================================
Pagina «Politica dei comandi» del pannello (D16, CFG-012): comandi spenti, canali dove il bot risponde o non risponde, ruoli e utenti ignorati,
ruoli richiesti per un comando. Le stesse funzioni di `/admin-bot politica comando|canali|ignora|ruolo-richiesto` (`command_policy.modifica_elenco`,
`modifica_ruolo_richiesto`): il pannello non ha una logica sua. Gli elenchi lunghi sono un controllo a selezione multipla con tetto
(`MAX_VOCI`): la pagina confronta la scelta con l'elenco salvato e chiama la funzione una volta per ogni voce che cambia. Solo admin; CSRF e Origin.
Funzioni coperte: SPEC §24.15 (WP1, #91), CFG-012
Dipende da: core/comandi/command_policy.py
"""

from __future__ import annotations

from aiohttp import web

from core import command_policy as pol

# Elenco della pagina -> (chiave della politica, tipo dell'id).
ELENCHI = {
    "canali_ok": pol.CHIAVE_CANALI_OK, "canali_no": pol.CHIAVE_CANALI_NO,
    "ruoli_ignorati": pol.CHIAVE_RUOLI_IGNORATI, "utenti_ignorati": pol.CHIAVE_UTENTI_IGNORATI,
}
ESITI = {
    "ok": ("pw_pol_ok", False), "niente": ("pw_pol_niente", False), "non_valido": ("pw_pol_non_valido", True),
    "pol_sempre_aperto": ("pol_sempre_aperto", True), "pieno": ("pol_elenco_pieno", True),
}


def differenze(attuali: set, scelti: set) -> tuple[list, list]:
    """(da aggiungere, da togliere), in ordine stabile."""
    return sorted(scelti - attuali), sorted(attuali - scelti)


def ids_dal_modulo(valori: list[str], validi: set[int]) -> set[int] | None:
    """Gli id scelti, o None se uno non è un numero o non è tra quelli offerti dalla pagina."""
    risultato: set[int] = set()
    for v in valori:
        if not (v.isascii() and v.isdigit() and len(v) <= 20) or int(v) not in validi:
            return None
        risultato.add(int(v))
    return risultato


def ids_dal_testo(testo: str) -> set[int] | None:
    """Gli id di utente scritti nel campo (separati da spazi, virgole o a capo); None se uno non è un numero."""
    pezzi = testo.replace(",", " ").split()
    if not all(p.isascii() and p.isdigit() and 15 <= len(p) <= 20 for p in pezzi):
        return None
    return {int(p) for p in pezzi}


def registra_rotte(app: web.Application, *, bot, pagina, server, scrittura, chiave_utente) -> None:  # noqa: C901 (contiene le rotte: ognuna è una funzione a sé)
    def vai(url: str) -> web.Response:
        return web.Response(status=302, headers={"Location": url})

    def percorsi() -> list[str]:
        return pol.percorsi_dei_comandi(bot.tree.get_commands())

    async def mostra(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        p = await pol.leggi_politica(guild.id)
        canali = [(c.id, c.name) for c in sorted(guild.channels, key=lambda c: c.position)[:pol.MAX_VOCI * 4]]
        ruoli = [(r.id, r.name) for r in sorted(guild.roles, key=lambda r: -r.position) if r.id != guild.id][:pol.MAX_VOCI * 4]
        nomi_ruoli = dict(ruoli)
        return pagina(
            request, "politica.html", guild=guild, politica=p, canali=canali, ruoli=ruoli, max_voci=pol.MAX_VOCI,
            comandi_spenti=sorted(p.comandi_off), utenti_testo=" ".join(str(u) for u in sorted(p.utenti_ignorati)),
            richiesti=[(c, [(r, nomi_ruoli.get(r, str(r))) for r in sorted(ids)]) for c, ids in sorted(p.ruoli_richiesti.items())],
            ok_canali=sorted(p.canali_ok), no_canali=sorted(p.canali_no), ruoli_ign=sorted(p.ruoli_ignorati),
            esito_pol=ESITI.get(request.query.get("e", "")),
        )

    async def salva_elenchi(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/politica?e="
        p = await pol.leggi_politica(guild.id)
        attuali = {
            "canali_ok": set(p.canali_ok), "canali_no": set(p.canali_no),
            "ruoli_ignorati": set(p.ruoli_ignorati), "utenti_ignorati": set(p.utenti_ignorati),
        }
        offerti = {
            "canali_ok": {c.id for c in guild.channels} | attuali["canali_ok"], "canali_no": {c.id for c in guild.channels} | attuali["canali_no"],
            "ruoli_ignorati": {r.id for r in guild.roles if r.id != guild.id} | attuali["ruoli_ignorati"],
        }
        cambi: list[tuple[str, list, list]] = []
        for nome, chiave in ELENCHI.items():
            if form.get(f"presente_{nome}") != "1":
                continue  # un elenco che il modulo non porta non si tocca
            if nome == "utenti_ignorati":
                scelti = ids_dal_testo(str(form.get(nome, ""))[:6000])
            else:
                scelti = ids_dal_modulo([str(v) for v in form.getall(nome, [])][: pol.MAX_VOCI + 1], offerti[nome])
            if scelti is None:
                return vai(indietro + "non_valido")
            if len(scelti) > pol.MAX_VOCI:
                return vai(indietro + "pieno")
            da_aggiungere, da_togliere = differenze(attuali[nome], scelti)
            if da_aggiungere or da_togliere:
                cambi.append((chiave, da_aggiungere, da_togliere))
        autore = request[chiave_utente]
        try:
            for chiave, da_aggiungere, da_togliere in cambi:
                for voce in da_togliere:  # prima si toglie: l'elenco non si riempie per niente
                    await pol.modifica_elenco(guild.id, chiave, voce, aggiungi=False, changed_by=autore)
                for voce in da_aggiungere:
                    await pol.modifica_elenco(guild.id, chiave, voce, aggiungi=True, changed_by=autore)
        except pol.ElencoPieno:
            return vai(indietro + "pieno")
        except pol.VoceNonValida:
            return vai(indietro + "non_valido")
        return vai(indietro + ("ok" if cambi else "niente"))

    async def comando(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/politica?e="
        voce = str(form.get("percorso", "")).strip().lstrip("/")[: pol.MAX_LUNGHEZZA_PERCORSO + 1]
        azione = form.get("azione")
        if azione not in ("spegni", "riaccendi"):
            return vai(indietro + "non_valido")
        if pol.sempre_aperto(voce):
            return vai(indietro + "pol_sempre_aperto")
        if azione == "spegni" and voce not in percorsi():
            return vai(indietro + "non_valido")
        try:
            cambiato = await pol.modifica_elenco(guild.id, pol.CHIAVE_COMANDI_OFF, voce, aggiungi=azione == "spegni", changed_by=request[chiave_utente])
        except pol.ElencoPieno:
            return vai(indietro + "pieno")
        except pol.VoceNonValida:
            return vai(indietro + "non_valido")
        return vai(indietro + ("ok" if cambiato else "niente"))

    async def richiesto(request: web.Request) -> web.StreamResponse:
        guild, rifiuto = await server(request, solo_admin=True)
        if rifiuto is not None:
            return rifiuto
        form, rifiuto = await scrittura(request)
        if rifiuto is not None:
            return rifiuto
        indietro = f"/server/{guild.id}/politica?e="
        voce = str(form.get("percorso", "")).strip().lstrip("/")[: pol.MAX_LUNGHEZZA_PERCORSO + 1]
        ruolo = str(form.get("ruolo", ""))
        azione = form.get("azione")
        if azione not in ("aggiungi", "togli") or not (ruolo.isascii() and ruolo.isdigit() and len(ruolo) <= 20):
            return vai(indietro + "non_valido")
        if pol.sempre_aperto(voce):
            return vai(indietro + "pol_sempre_aperto")
        ruolo_id = int(ruolo)
        if azione == "aggiungi" and (
            ruolo_id not in {r.id for r in guild.roles} or not any(p == voce or p.startswith(voce + " ") for p in percorsi())
        ):
            return vai(indietro + "non_valido")
        try:
            cambiato = await pol.modifica_ruolo_richiesto(guild.id, voce, ruolo_id, aggiungi=azione == "aggiungi", changed_by=request[chiave_utente])
        except pol.ElencoPieno:
            return vai(indietro + "pieno")
        except pol.VoceNonValida:
            return vai(indietro + "non_valido")
        return vai(indietro + ("ok" if cambiato else "niente"))

    base = r"/server/{guild_id:\d{1,20}}/politica"
    app.router.add_get(base, mostra)
    app.router.add_post(base + "/elenchi", salva_elenchi)
    app.router.add_post(base + "/comando", comando)
    app.router.add_post(base + "/richiesto", richiesto)
