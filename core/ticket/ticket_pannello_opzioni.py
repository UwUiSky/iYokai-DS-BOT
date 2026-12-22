"""
core/ticket/ticket_pannello_opzioni.py
======================================
I punti unici (D16) delle opzioni di un pannello di ticket: aspetto (TKT-004, TKT-005, TKT-036), chiusura automatica, voto con questionario (TKT-066),
risposte standard, sollecito e modulo di domande (NF-13). Li usano i comandi `/admin-ticket-pannelli aspetto|modulo-aggiungi|modulo-togli`, `/admin-ticket chiusura-auto|voto|standard|sollecito`
e la pagina «Pannelli dei ticket» del sito. Errori: `ErroreTesto` con la chiave del testo.
Funzioni coperte: TKT-004, TKT-005, TKT-036, TKT-066, SPEC §24.15 (WP1, #91)
Dipende da: core/repositories/ticket_form_repo.py, core/ticket/ticket_form_logic.py, core/ticket/ticket_standard_logic.py
"""

from __future__ import annotations

from core import ticket_form_logic as form
from core import ticket_standard_logic as logica
from core.i18n import ErroreTesto
from core.repositories.ticket_opzioni_repo import TroppeRegole, ticket_opzioni_repo
from core.ticket_opzioni_logic import MAX_REGOLE_ACCESSO
from core.repositories.ai_ticket_repo import ai_ticket_repo
from core.repositories.saved_embed_repo import saved_embed_repo
from core.repositories.ticket_form_repo import DomandaModulo, PannelloTicket, TroppeDomande, ticket_form_repo

NESSUNO = "nessuno"


async def pannello_del_server(guild_id: int, panel_id: int) -> PannelloTicket:
    """Il pannello `panel_id` se è di questo server; se no `ErroreTesto`."""
    panel = await ticket_form_repo.pannello_per_id(panel_id)
    if panel is None or panel.guild_id != guild_id:
        raise ErroreTesto("tickets_nessun_pannello_chiamato_vedi_admin", v1=str(panel_id)[:100])
    return panel


async def imposta_aspetto_pannello(
    guild_id: int, panel: PannelloTicket, *, colore: str | None = None, segnaposto: str | None = None, embed: str | None = None,
) -> None:
    """Cambia solo i valori dati. `embed` «nessuno» toglie il messaggio di apertura; un embed che non esiste è rifiutato."""
    togli = embed is not None and embed.strip().lower() == NESSUNO
    nome = None if embed is None or togli else embed.strip().lower()
    if nome is not None and await saved_embed_repo.get(guild_id, nome) is None:
        raise ErroreTesto("tickets_embed_non_trovato", v1=nome[:32])
    stile = form.stile_bottone(colore) if colore else None
    await ticket_form_repo.imposta_aspetto(
        panel.id, button_style=stile, menu_segnaposto=(segnaposto or "").strip()[:150] or None,
        embed_apertura=nome, azzera_embed=togli,
    )


async def imposta_chiusura_pannello(panel: PannelloTicket, minuti: int) -> int | None:
    """Chiude i ticket fermi da `minuti` (0 = spenta). Ritorna i minuti validi o None."""
    valore = form.minuti_chiusura_validi(minuti)
    await ticket_form_repo.imposta_chiusura_automatica(panel.id, valore)
    return valore


async def imposta_voto_pannello(panel: PannelloTicket, attivo: bool, questionario: str | None = None) -> None:
    """Accende o spegne il voto. `questionario`: la domanda dopo il voto («nessuno» o vuoto la toglie; None non la tocca)."""
    await ticket_form_repo.imposta_voto(panel.id, attivo)
    if questionario is not None:
        pulita = " ".join(questionario.split())[: form.MAX_ETICHETTA_DOMANDA]
        await ticket_form_repo.imposta_questionario(panel.id, None if pulita.lower() == NESSUNO else pulita or None)


async def imposta_standard_pannello(panel: PannelloTicket, attive: bool) -> None:
    await ticket_form_repo.imposta_standard(panel.id, attive)


async def imposta_sollecito_pannello(panel: PannelloTicket, minuti: int, ruolo_id: int | None, everyone_id: int) -> int | None:
    """Sollecito dopo `minuti` senza staff (0 = spento). @everyone non si può chiamare. Ritorna i minuti validi o None."""
    if ruolo_id is not None and ruolo_id == everyone_id:
        raise ErroreTesto("risposte_everyone_non_si_puo_chiamare")
    valore = logica.minuti_sollecito_validi(minuti)
    await ticket_form_repo.imposta_sollecito(panel.id, valore, ruolo_id if (ruolo_id and valore) else None)
    return valore


async def imposta_accesso_pannello(panel: PannelloTicket, *, solo_admin: bool | None = None) -> None:
    """TKT-020: se il ticket nasce visibile solo agli admin dei ticket (None non cambia)."""
    if solo_admin is not None:
        await ticket_opzioni_repo.imposta(panel.id, solo_admin=solo_admin)


async def imposta_regola_accesso(panel: PannelloTicket, ruolo_id: int, permetti: bool | None) -> list[tuple[int, bool]]:
    """TKT-020: permetti (True), nega (False) o togli (None) la regola di un ruolo. Ritorna le regole, in ordine; troppe regole = errore."""
    try:
        return await ticket_opzioni_repo.imposta_regola(panel.id, ruolo_id, permetti)
    except TroppeRegole:
        raise ErroreTesto("opzioni_il_pannello_ha_gia_regole", v1=MAX_REGOLE_ACCESSO) from None


async def imposta_ai_pannello(guild_id: int, panel: PannelloTicket, *, prima_risposta: bool | None = None, riassunto: bool | None = None) -> None:
    """AI nei ticket del pannello: prima risposta all'apertura e riassunto nel log alla chiusura (None non cambia)."""
    if prima_risposta is not None:
        await ai_ticket_repo.imposta_prima_risposta(guild_id, panel.id, prima_risposta)
    if riassunto is not None:
        await ai_ticket_repo.imposta_riassunto(guild_id, panel.id, riassunto)


# ---------------------------------------------------------------- modulo di domande (NF-13, TKT-011, TKT-012)
async def aggiungi_domanda(
    panel: PannelloTicket, domanda: str, *, suggerimento: str | None = None, obbligatoria: bool = True, lunga: bool = False,
    minimo: int | None = None, massimo: int | None = None, tipo: str = "testo", voci: str | None = None, scelte_max: int = 1,
) -> DomandaModulo:
    """Una domanda in più nel modulo del pannello (al massimo 5), con tutti i controlli del comando."""
    if tipo not in form.TIPI_CAMPO:
        raise ErroreTesto("pw_rmenu_non_valido")
    etichetta, segnaposto = form.domanda_valida(domanda, suggerimento)
    minimo, massimo = form.limiti_testo(minimo, massimo) if tipo == "testo" else (None, None)
    opzioni = form.opzioni_scelta(voci) if tipo == "scelta" else ()
    if not 1 <= scelte_max <= form.MAX_OPZIONI_SCELTA or (tipo == "scelta" and scelte_max > len(opzioni)):
        raise ErroreTesto("ticket_form_scelta_troppe")
    try:
        return await ticket_form_repo.aggiungi_domanda(
            panel.id, etichetta, segnaposto, obbligatoria, lunga, min_length=minimo, max_length=massimo,
            tipo=tipo, opzioni=opzioni, max_valori=scelte_max if tipo != "testo" else 1,
        )
    except TroppeDomande as errore:
        raise ErroreTesto("tickets_il_modulo_ha_gia_domande", v1=form.MAX_DOMANDE) from errore


async def togli_domanda(panel: PannelloTicket, numero: int) -> bool:
    """Falso se il modulo non ha quella domanda."""
    return await ticket_form_repo.rimuovi_domanda(panel.id, numero)
