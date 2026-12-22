"""
core/musica/music_owner_servizio.py
===================================
I punti unici (D16) delle scelte globali del proprietario sulla musica: una fonte accesa, spenta o come da ambiente (MUS-011), le parole vietate
nei titoli (MUS-063) e il paese delle ricerche. Li usano `/owner-radio sorgente|blocca-parola|paese` e la pagina del proprietario.
Funzioni coperte: MUS-011, MUS-063, SPEC §24.15 (WP1, #91)
Dipende da: core/musica/music_sources.py, repository della musica
"""

from __future__ import annotations

from core import music_sources as fonti_musicali
from core.i18n import ErroreTesto
from core.music_owner_logic import parola_globale_valida
from core.music_paese_logic import imposta_paese_globale, paese_valido
from core.repositories.music_cartella_repo import CHIAVE_PAESE, music_cartella_repo
from core.repositories.music_owner_repo import music_owner_repo
from core.music_settings_logic import imposta_parole_globali

STATI_FONTE = ("acceso", "spento", "predefinito")
AZIONI_PAROLA = ("aggiungi", "togli")


async def imposta_stato_fonte(fonte: str, stato: str, user_id: int) -> None:
    """Accende, spegne o rimette «come da ambiente» una fonte. `ErroreTesto("music_owner_fonte_ignota")` se non esiste."""
    if fonte not in fonti_musicali.FONTI or stato not in STATI_FONTE:
        raise ErroreTesto("music_owner_fonte_ignota")
    if stato == "predefinito":
        await music_owner_repo.togli_override(fonte)
    else:
        await music_owner_repo.imposta_fonte(fonte, stato == "acceso", user_id)
    fonti_musicali.imposta_override(await music_owner_repo.override_fonti())


async def cambia_parola(azione: str, parola: str, user_id: int) -> tuple[str, str]:
    """Aggiunge o toglie una parola vietata nei titoli. Ritorna (esito, parola pulita), con esito `tolta`, `manca` o quello dell'aggiunta."""
    pulita = parola_globale_valida(parola)
    if pulita is None or azione not in AZIONI_PAROLA:
        raise ErroreTesto("music_owner_parola_non_valida")
    pulita = pulita.lower()
    if azione == "togli":
        esito = "tolta" if await music_owner_repo.togli_parola(pulita) else "manca"
    else:
        esito = await music_owner_repo.aggiungi_parola(pulita, user_id)
    imposta_parole_globali(await music_owner_repo.parole())
    return esito, pulita


async def imposta_paese(codice: str, user_id: int) -> str | None:
    """Paese delle ricerche: 2 lettere, «-» toglie il limite. Ritorna il paese salvato (None se tolto)."""
    if codice.strip() == "-":
        await music_cartella_repo.scrivi_impostazione(CHIAVE_PAESE, None, user_id)
        imposta_paese_globale(None)
        return None
    pulito = paese_valido(codice)
    if pulito is None:
        raise ErroreTesto("music_paese_non_valido")
    await music_cartella_repo.scrivi_impostazione(CHIAVE_PAESE, pulito, user_id)
    imposta_paese_globale(pulito)
    return pulito
