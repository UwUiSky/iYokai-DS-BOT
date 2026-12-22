"""
core/moderazione/motivi_salvati.py
==================================
Testi liberi che il bot salva da solo (motivo predefinito, nota di un'azione esterna, chiusura di massa) e motivi
che scrive nel registro di Discord (`reason=`): si scrivono in italiano nei server italiani e in inglese in tutti
gli altri (D176). Chi legge li traduce con il bottone «Traduci». Un solo punto per scegliere la lingua dei dati
salvati (`testo_salvato`) e un solo punto per i motivi del registro (`motivo_registro`, chiavi `reg_*`, tetto 512).
Funzioni coperte: SPEC §5.13 (D176, #180)
Dipende da: core/base/i18n.py
"""

from __future__ import annotations

from core import i18n

LINGUA_DATI_ALTRE = "en-US"


def lingua_dati(lingua_server: str | None) -> str:
    """`it` per un server italiano, altrimenti la cartella inglese. Accetta il codice salvato (`it`, `en`, `de`...)."""
    return i18n.DEFAULT_LANGUAGE if i18n.normalizza_lingua(lingua_server) == i18n.DEFAULT_LANGUAGE else LINGUA_DATI_ALTRE


async def lingua_dati_server(guild_id: int | None) -> str:
    """La lingua dei dati salvati per un server (cartella: `it` o `en-US`)."""
    try:
        return lingua_dati(await i18n.lingua_server(guild_id))
    except Exception:  # noqa: BLE001 - database fermo: si scrive in italiano come prima
        return i18n.DEFAULT_LANGUAGE


async def testo_salvato(guild_id: int | None, chiave: str, **valori) -> str:
    """Il testo da salvare per `chiave`, nella lingua dei dati del server."""
    return i18n.t(chiave, await lingua_dati_server(guild_id), **valori)


MAX_MOTIVO_REGISTRO = 512  # limite di Discord per il motivo di una voce del registro


def _id_server(origine) -> int | None:
    """L'ID del server da un server, un ID o un oggetto di Discord che ne ha uno (membro, canale, ruolo, interazione, webhook)."""
    if isinstance(origine, int) and not isinstance(origine, bool):
        return origine
    for percorso in (("guild_id",), ("guild", "id"), ("id",)):
        valore = origine
        for nome in percorso:
            valore = getattr(valore, nome, None)
        if isinstance(valore, int) and not isinstance(valore, bool):
            return valore
    return None


async def motivo_registro(origine, chiave: str, /, **valori) -> str:
    """Il motivo fisso del bot per il registro di Discord (`reason=`), nella lingua dei dati del server, al massimo 512 caratteri.

    `origine`: il server (o il suo ID, o un oggetto che sa il suo server). I motivi scritti da una persona non passano da qui."""
    return i18n.t(chiave, await lingua_dati_server(_id_server(origine)), **valori)[:MAX_MOTIVO_REGISTRO]
