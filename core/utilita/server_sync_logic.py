"""
core/utilita/server_sync_logic.py
=================================
Sincronia tra due server dello stesso proprietario: cosa copiare quando
cambiano i ban o i ruoli di un membro. I ruoli passano per nome; quelli gestiti
da un'integrazione o sopra il ruolo del bot non si toccano.
Funzioni coperte: SPEC §11.16, §23 (NF-39)
"""

from __future__ import annotations

MAX_SINCRONIE_PER_SERVER = 5
MAX_MOTIVO = 512


def coppia(a: int, b: int) -> tuple[int, int]:
    """La coppia in ordine (guild_a < guild_b): una sola riga per due server."""
    return (a, b) if a < b else (b, a)


def stesso_proprietario(utente_id: int, *proprietari: int) -> bool:
    """Solo chi possiede entrambi i server può legarli."""
    return all(p == utente_id for p in proprietari)


def differenza_ruoli(prima: set[str], dopo: set[str]) -> tuple[set[str], set[str]]:
    """(aggiunti, tolti), per nome."""
    return dopo - prima, prima - dopo


def ruoli_applicabili(nomi: set[str], ruoli_destinazione, ruolo_alto_del_bot, permessi_sorgente=None) -> list:
    """
    I ruoli della destinazione con quei nomi che il bot può dare o togliere.
    Con `permessi_sorgente` (nome -> valore dei permessi nel server d'origine) un
    ruolo passa solo se non ha permessi in più di quello omonimo d'origine: un
    ruolo «Admin» creato senza permessi in un server non dà l'«Admin» vero dell'altro.
    """
    return [
        r for r in ruoli_destinazione
        if r.name in nomi and not r.is_default() and not r.managed and r < ruolo_alto_del_bot
        and (permessi_sorgente is None or r.permissions.value & ~permessi_sorgente.get(r.name, 0) == 0)
    ]


def motivo(nome_server: str, motivo_originale: str | None) -> str:
    testo = f"Sincronia da {nome_server}"
    if motivo_originale:
        testo += f": {motivo_originale}"
    return testo[:MAX_MOTIVO]


# ----------------------------------------------------------------------
# Ban e sban tra server: chi li copia e a chi (SC5-1)
# ----------------------------------------------------------------------
PREFISSO_BAN = "iyokai-sync"
SILENZIO = "silenzio"


def motivo_ban(id_origine: int, nome_server: str) -> str:
    """Motivo dei ban copiati: la chiave in testa dice che il ban è nato dalla sincronia con quel server."""
    return f"[{PREFISSO_BAN}:{id_origine}] Sincronia da {nome_server}"[:MAX_MOTIVO]


def ban_nato_dalla_sincronia(motivo_del_ban: str | None, id_origine: int) -> bool:
    return bool(motivo_del_ban) and motivo_del_ban.startswith(f"[{PREFISSO_BAN}:{id_origine}] ")


def perche_non_copiare_ban(
    *, autore_noto: bool, autore_staff: bool, autore_e_proprietario: bool, bersaglio_membro: bool,
    bersaglio_e_proprietario: bool, bersaglio_sotto_bot: bool, bersaglio_sotto_autore: bool,
) -> str | None:
    """None se il ban si può copiare; altrimenti la sigla del motivo (chiave `backup_sync_salto_<sigla>`)."""
    if not autore_noto:
        return "autore_ignoto"
    if not autore_staff:
        return "autore_non_staff"
    if bersaglio_e_proprietario:
        return "bersaglio_proprietario"
    if bersaglio_membro:
        if not bersaglio_sotto_bot:
            return "bersaglio_sopra_bot"
        if not autore_e_proprietario and not bersaglio_sotto_autore:
            return "bersaglio_sopra_autore"
    return None


def perche_non_copiare_sban(*, autore_noto: bool, autore_staff: bool, ban_nato_da_sincronia: bool) -> str | None:
    """Lo sban si copia solo se il ban nell'altro server è nato dalla sincronia e l'autore è staff anche lì."""
    if not ban_nato_da_sincronia:
        return SILENZIO
    if not autore_noto:
        return "autore_ignoto"
    if not autore_staff:
        return "autore_non_staff"
    return None
