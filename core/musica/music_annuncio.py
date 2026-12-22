"""
core/musica/music_annuncio.py
=============================
L'annuncio vocale «Ora in onda: …» prima di ogni brano dei player musicali (D203). L'annuncio è un elemento della coda
segnato come annuncio (`music_queue_logic.e_annuncio`), non un brano: sta in attesa dentro `CodaConAnnunci`, è
visibile in `/music coda mostra`, suona prima del brano a cui appartiene e non si può saltare (salvo piano a pagamento).
Per tutto il resto (posizioni, conteggi, mescola, coda equa, coda salvata, cronologia) la coda lo ignora: non entra
mai in `len`, `iter`, indici né nella cronologia. Lo stesso tipo di elemento servirà per gli annunci di sponsor
(`TIPO_ANNUNCIO_SPONSOR`, non ancora in uso): sui server gratuiti sono obbligatori (nessun interruttore, non si
saltano); solo i piani a pagamento li saltano e li spengono (D203, D206).
Il clip è un file nella cartella locale letta da Lavalink: l'annuncio c'è solo se il player sta sul nodo locale.
Interruttore: evento `annunci` della voce AI del server (spento di base); ogni server, anche gratuito, lo accende e lo
spegne (D206). Da acceso non si salta sui server gratuiti; i piani a pagamento possono saltarlo.
Con gli annunci accesi il player nuovo si collega di preferenza al nodo locale, se pronto (`music_logic.scegli_nodo_player`).
Funzioni coperte: SPEC §9 (D203, #142)
Dipende da: core/musica/voce_radio.py, core/musica/music_queue_logic.py, core/comandi/piani.py
"""

from __future__ import annotations

import asyncio
import logging

import wavelink

from core.i18n import lingua_risposta
from core.music_logic import LOCAL_NODE_BASE, local_path_from_identifier
from core.music_queue_logic import e_annuncio, segna_annuncio
from core.voce_radio import voce_degli_annunci
from core.voce_radio_logic import frase_annuncio

logger = logging.getLogger("iyokai.music.annuncio")

ATTESA_CLIP = 6.0  # secondi al massimo per preparare il clip: oltre, il brano parte senza annuncio


class CodaConAnnunci(wavelink.Queue):
    """La coda di wavelink con un annuncio in attesa nascosto: parte prima del brano a cui appartiene."""

    def __init__(self, *, history: bool = True) -> None:
        super().__init__(history=history)
        if history:
            self._history = CodaConAnnunci(history=False)  # anche la cronologia ignora gli annunci
        self._annuncio: tuple[object, object] | None = None  # (brano a cui appartiene, traccia dell'annuncio)

    def annuncio_in_attesa(self):
        """L'annuncio del prossimo brano, se c'è ed è ancora valido (il brano è ancora il primo della coda)."""
        if self._annuncio is None:
            return None
        brano, annuncio = self._annuncio
        if not self._items or self._items[0] is not brano:
            self._annuncio = None
            return None
        return annuncio

    def imposta_annuncio(self, brano, annuncio) -> bool:
        """Mette in attesa l'annuncio di `brano`, che deve essere il primo della coda. False se non lo è."""
        if not self._items or self._items[0] is not brano or not e_annuncio(annuncio):
            return False
        self._annuncio = (brano, annuncio)
        return True

    def get(self):
        if self._loaded is not None and e_annuncio(self._loaded):
            self._loaded = None  # l'annuncio non si ripete mai, nemmeno con «ripeti brano»
        annuncio = self.annuncio_in_attesa()
        if annuncio is not None and self.mode is not wavelink.QueueMode.loop:
            self._annuncio = None
            self._loaded = annuncio
            return annuncio
        return super().get()

    def put(self, item, /, *, atomic: bool = True) -> int:
        if e_annuncio(item):
            return 0  # un annuncio non entra mai tra i brani (né nella cronologia)
        return super().put(item, atomic=atomic)

    def clear(self) -> None:
        self._annuncio = None
        super().clear()


async def server_puo_saltare(guild_id: int) -> bool:
    """Un server con un piano a pagamento (punto unico dei livelli, D59) può saltare e spegnere gli annunci."""
    try:
        from core import piani

        return await piani.livello_server(guild_id, piani._bot_registrato) != piani.GRATUITO
    except Exception:  # noqa: BLE001 - nel dubbio l'annuncio non si salta
        logger.warning("Piano del server %s non letto: annuncio non saltabile.", guild_id, exc_info=True)
        return False


async def annunci_accesi(guild_id: int) -> bool:
    """L'interruttore `annunci` del server (voce AI accesa e evento acceso). Nel dubbio: spento, la scelta del nodo non cambia."""
    try:
        from core.repositories.ai_voce_repo import ai_voce_repo

        return (await ai_voce_repo.config(guild_id)).evento_acceso("annunci")
    except Exception:  # noqa: BLE001
        logger.info("Interruttore annunci del server %s non letto: spento.", guild_id, exc_info=True)
        return False


def nodo_locale(player) -> bool:
    """Il clip è un file di questa macchina: lo suona solo un player sul nodo locale."""
    return str(getattr(getattr(player, "node", None), "identifier", "")).startswith(f"{LOCAL_NODE_BASE}@")


def _serve_annuncio(player) -> object | None:
    """Il brano che aspetta l'annuncio, o None se non serve (radio, gioco, ripetizione, annuncio già pronto o in onda)."""
    from core.music_indovina_logic import in_gioco

    coda = getattr(player, "queue", None)
    guild = getattr(player, "guild", None)
    if not isinstance(coda, CodaConAnnunci) or guild is None or not coda._items:
        return None
    if getattr(player, "is_radio", False) or getattr(player, "is_nonstop", False) or in_gioco(guild.id):
        return None
    if coda.mode is wavelink.QueueMode.loop or e_annuncio(getattr(player, "current", None)):
        return None
    if coda.annuncio_in_attesa() is not None or not nodo_locale(player):
        return None
    return coda._items[0]


async def prepara_annuncio(player, cartella: str, radice_nodo: str) -> bool:
    """Prepara l'annuncio del prossimo brano e lo mette in attesa. True se l'ha messo. Mai un errore: un annuncio in meno."""
    brano = _serve_annuncio(player)
    if brano is None:
        return False
    try:
        return await asyncio.wait_for(_prepara(player, brano, cartella, radice_nodo), ATTESA_CLIP)
    except Exception:  # noqa: BLE001 - l'annuncio è un di più: la musica parte lo stesso (anche TimeoutError)
        logger.info("Annuncio non preparato (%s).", getattr(player.guild, "id", 0), exc_info=True)
        return False


async def _prepara(player, brano, cartella: str, radice_nodo: str) -> bool:
    guild = player.guild
    lingua = await lingua_risposta(guild.id, pubblica=True)
    voce = await voce_degli_annunci(guild.id, cartella, radice_nodo, lingua)
    if voce is None:
        return False
    frase = frase_annuncio(getattr(brano, "title", None), voce.lingua)
    if frase is None:
        return False
    identificatori = await voce.identificatori_prima_di(1, getattr(brano, "title", None) or "")
    percorso = local_path_from_identifier(identificatori[-1]) if identificatori else None
    if percorso is None:
        return False
    risultati = await wavelink.Pool.fetch_tracks(percorso, node=player.node)
    if not risultati or isinstance(risultati, wavelink.Playlist):
        return False
    annuncio = segna_annuncio(risultati[0], frase)
    return player.queue.imposta_annuncio(brano, annuncio)  # dopo gli await: il brano deve essere ancora il primo
