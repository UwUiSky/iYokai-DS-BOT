"""
core/immagini/immagini_pipeline.py
==================================
Percorso unico di un'immagine scaricata dal bot (D61, D62): controlli sui byte (nessun decoder) ->
libreria delle impronte -> quarantena -> coda -> sandbox -> esito {pulita, sospetta, malevola} con la
copia ricodificata. Il verdetto di una stessa immagine si ricorda per SHA-256 (24 ore): in un raid
si analizza una volta sola. La libreria per SHA-256 si guarda sempre prima, e un cambio della libreria
(owner, nuova condivisa) rende vecchia la cache. Coda piena o sandbox ferma: i controlli sui byte e la libreria girano
comunque, il resto e' «non analizzata». Niente Discord qui: lo fa il cog.
Per ogni altro allegato `esamina_allegato` applica la decisione unica di `allegati_tipo_logic` (D74): mai l'originale;
PDF, audio, video e testo tornano solo come copia convertita nel processo a parte (`core/log/allegati_copia.py`).
Funzioni coperte: SPEC §6 (D61, D62, D74)
"""

from __future__ import annotations

import logging
import time
from collections import OrderedDict
from dataclasses import dataclass, field, replace

from core import allegati_copia, allegati_tipo_logic
from core import immagini_qr_logic as qr_logic
from core import immagini_quarantena as quarantena
from core import immagini_sandbox as sandbox
from core.bounded_cache import BoundedCache
from core.immagini_byte_logic import MALEVOLA, PULITA, SOSPETTA, controlla_byte
from core.immagini_coda import CodaPiena, coda_immagini
from core.immagini_trappola_logic import verdetto_di
from core.immagini_trappola_service import libreria_immagini

logger = logging.getLogger("iyokai.immagini.pipeline")

SECONDI_CACHE = 24 * 3600
MAX_VERDETTI_IN_CACHE = 50_000
MAX_BYTE_PNG_IN_CACHE = 64 * 1024 * 1024  # tetto di memoria per le copie rifatte tenute in cache
MOTIVI_SANDBOX_MALEVOLI = ("ucciso", "ucciso_tempo", "uscita_enorme")

NON_ANALIZZATA_GRANDE = "troppo_grande"
NON_ANALIZZATA_CODA = "coda_piena"
NON_ANALIZZATA_SANDBOX = "sandbox_ferma"


@dataclass(frozen=True)
class EsitoImmagine:
    verdetto: str = PULITA
    sha256: str = ""
    motivi: tuple[str, ...] = ()
    dhash: int | None = None
    qr: tuple[str, ...] = ()
    png: bytes = b""
    non_analizzata: str | None = None
    modo_sandbox: str | None = None
    da_libreria: bool = False
    png_in_cache: bool = False  # interno: la copia rifatta sta a parte nella cache
    solo_avviso: bool = False  # «simile» a una trappola: si avvisa lo staff, non si agisce
    note: tuple[str, ...] = field(default=())

    @property
    def da_segnalare(self) -> bool:
        """Solo le malevole nuove vanno in libreria: una sospetta condivisa da 3 server diventerebbe malevola ovunque."""
        return self.verdetto == MALEVOLA and not self.da_libreria and not self.solo_avviso and self.non_analizzata is None


_cache: BoundedCache[tuple[int, str], tuple[float, int, EsitoImmagine]] = BoundedCache(MAX_VERDETTI_IN_CACHE)
# Le copie rifatte (PNG) stanno a parte, con un tetto di byte: sono uguali per ogni server, quindi la chiave e' lo SHA-256.
_png_cache: OrderedDict[str, tuple[float, bytes]] = OrderedDict()
_png_byte = 0


def byte_png_in_cache() -> int:
    return _png_byte


def svuota_cache() -> None:
    global _png_byte
    _cache._data.clear()
    _png_cache.clear()
    _png_byte = 0


def _togli_png(sha: str) -> None:
    global _png_byte
    voce = _png_cache.pop(sha, None)
    if voce is not None:
        _png_byte -= len(voce[1])


def _tieni_png(sha: str, png: bytes, scade: float) -> bool:
    """Tiene la copia rifatta senza superare il tetto di byte (si scarta la meno usata). Falso se da sola non ci sta."""
    global _png_byte
    _togli_png(sha)
    if len(png) > MAX_BYTE_PNG_IN_CACHE:
        return False
    while _png_cache and _png_byte + len(png) > MAX_BYTE_PNG_IN_CACHE:
        _togli_png(next(iter(_png_cache)))
    _png_cache[sha] = (scade, png)
    _png_byte += len(png)
    return True


def _png_dalla_cache(sha: str) -> bytes | None:
    voce = _png_cache.get(sha)
    if voce is None:
        return None
    if time.monotonic() >= voce[0]:
        _togli_png(sha)
        return None
    _png_cache.move_to_end(sha)
    return voce[1]


def _dalla_cache(guild_id: int, sha: str) -> EsitoImmagine | None:
    voce = _cache.get((guild_id, sha))
    if not voce or time.monotonic() >= voce[0] or voce[1] != libreria_immagini.versione:
        return None
    esito = voce[2]
    if esito.verdetto == PULITA and esito.png_in_cache:
        png = _png_dalla_cache(sha)
        if png is None:
            return None  # la copia e' stata scartata per il tetto: si rifa, cosi' non esce solo la scheda
        return replace(esito, png=png)
    return esito


def _ricorda(guild_id: int, esito: EsitoImmagine) -> EsitoImmagine:
    scade = time.monotonic() + SECONDI_CACHE
    con_png = bool(esito.png) and _tieni_png(esito.sha256, esito.png, scade)
    if esito.png and not con_png:
        return esito  # la copia non ci sta nel tetto: niente verdetto in cache, la prossima volta si rifa
    _cache.set((guild_id, esito.sha256), (scade, libreria_immagini.versione, replace(esito, png=b"", png_in_cache=con_png)))
    return esito


def _peggiore(a: str, b: str) -> str:
    ordine = {PULITA: 0, SOSPETTA: 1, MALEVOLA: 2}
    return a if ordine[a] >= ordine[b] else b


async def _libreria_per_sha(sha: str, guild_id: int) -> EsitoImmagine | None:
    voce = await libreria_immagini.cerca_sha(sha, guild_id)
    if voce is None:
        return None
    verdetto = verdetto_di(voce.stato)
    if verdetto is None:
        return None
    return EsitoImmagine(verdetto, sha, (f"libreria_{voce.stato}",), voce.dhash, da_libreria=True)


async def analizza_immagine(dati: bytes, nome_file: str, content_type: str | None, guild_id: int) -> EsitoImmagine:
    """Giudica un allegato. Non solleva mai: ogni imprevisto e' «non analizzata» o «sospetta»."""
    byte = controlla_byte(dati, nome_file, content_type)
    if byte.troppo_grande:
        return EsitoImmagine(PULITA, byte.sha256, non_analizzata=NON_ANALIZZATA_GRANDE)
    trovata = await _libreria_per_sha(byte.sha256, guild_id)
    if trovata is not None:
        return trovata
    nota = _dalla_cache(guild_id, byte.sha256)
    if nota is not None:
        return nota
    motivi = tuple(m.codice for m in byte.motivi)
    if byte.verdetto != PULITA:
        # Un file gia' strano dai byte non si decodifica: il decoder e' proprio cio' che l'attacco cerca.
        await _conserva(dati, guild_id, byte.sha256)
        return _ricorda(guild_id, EsitoImmagine(byte.verdetto, byte.sha256, motivi, note=byte.note))
    return await _con_sandbox(dati, byte, guild_id)


async def esamina_allegato(
    dati: bytes, nome_file: str, content_type: str | None, guild_id: int, *, con_video: bool = False,
) -> tuple[tuple[str, bytes] | None, allegati_tipo_logic.Decisione]:
    """
    La decisione unica su un allegato (D74) e la copia da ricaricare, mai l'originale: per un'immagine vera e pulita
    la copia PNG ricodificata; per PDF, audio, testo (e video se `con_video`) la copia convertita nel processo a parte.
    Ogni altro file (scheda senza conversione o rifiuto) non da' copia. Non solleva.
    """
    d = allegati_tipo_logic.decidi(dati, nome_file, content_type)
    if d.azione == allegati_tipo_logic.SCHEDA:
        return await allegati_copia.copia_sicura(dati, d, guild_id, con_video=con_video), d
    if d.azione != allegati_tipo_logic.IMMAGINE:
        return None, d
    try:
        esito = await analizza_immagine(dati, nome_file, content_type, guild_id)
    except Exception:  # noqa: BLE001 - un allegato storto non ferma la copia
        logger.warning("Allegato non analizzato, non copiato", exc_info=True)
        return None, d
    if esito.verdetto != PULITA or esito.non_analizzata is not None or not esito.png:
        return None, d
    stem = d.nome.rsplit(".", 1)[0] or "immagine"
    return (f"{stem}.png", esito.png), d


async def copia_ricaricabile(
    dati: bytes, nome_file: str, content_type: str | None, guild_id: int, *, con_video: bool = False,
) -> tuple[str, bytes] | None:
    """
    Cosa si puo' ricaricare di un allegato in un backup o in un archivio (D61, D62, D74). Il tipo lo dicono i
    byte: un'immagine vera pulita ricodificata in PNG, oppure la copia convertita di PDF, audio, testo (e video).
    Sospetta, non analizzata, travestito, eseguibile, Office e archivi danno None: resta la scheda o l'avviso.
    """
    return (await esamina_allegato(dati, nome_file, content_type, guild_id, con_video=con_video))[0]


async def _conserva(dati: bytes, guild_id: int, sha: str) -> None:
    """L'originale sospetto resta in quarantena 72 ore (D62); se non si puo', pazienza."""
    try:
        await quarantena.salva(dati, guild_id, sha)
    except Exception:
        logger.warning("Quarantena non scritta", exc_info=True)


async def _prolunga(nome: str) -> None:
    try:
        await quarantena.prolunga(nome)
    except Exception:
        logger.warning("Quarantena: scadenza non allungata", exc_info=True)


async def _con_sandbox(dati: bytes, byte, guild_id: int) -> EsitoImmagine:
    try:
        voce = await quarantena.salva(dati, guild_id, byte.sha256, ore=quarantena.ORE_PULITA)
    except Exception:
        logger.warning("Quarantena non scritta", exc_info=True)
        return EsitoImmagine(PULITA, byte.sha256, non_analizzata=NON_ANALIZZATA_SANDBOX)
    tenere = False
    try:
        try:
            risultato = await coda_immagini.esegui(guild_id, lambda: sandbox.analizza(voce.nome))
        except CodaPiena:
            return EsitoImmagine(PULITA, byte.sha256, non_analizzata=NON_ANALIZZATA_CODA)
        except Exception:
            logger.exception("Sandbox: errore imprevisto")
            return EsitoImmagine(PULITA, byte.sha256, non_analizzata=NON_ANALIZZATA_SANDBOX)
        if risultato.esito in ("non_disponibile", "non_isolata"):
            return EsitoImmagine(PULITA, byte.sha256, non_analizzata=NON_ANALIZZATA_SANDBOX)
        esito = await _esito_da_sandbox(risultato, byte.sha256, guild_id)
        tenere = esito.verdetto != PULITA
        if tenere:
            await _prolunga(voce.nome)
        return _ricorda(guild_id, esito)
    finally:
        if not tenere:
            try:
                await quarantena.cancella(voce.nome)
            except Exception:
                logger.warning("Quarantena: file non cancellato", exc_info=True)


async def _esito_da_sandbox(r: sandbox.RisultatoSandbox, sha: str, guild_id: int) -> EsitoImmagine:
    if r.esito in MOTIVI_SANDBOX_MALEVOLI:
        return EsitoImmagine(MALEVOLA, sha, (f"sandbox_{r.esito}",), modo_sandbox=r.modo)
    if not r.riuscita:
        return EsitoImmagine(SOSPETTA, sha, (f"sandbox_{r.info.get('motivo', 'errore')}",), modo_sandbox=r.modo)
    motivi = [str(m) for m in r.info.get("motivi", [])]
    verdetto = SOSPETTA if motivi else PULITA
    qr = tuple(str(t) for t in r.info.get("qr", []))
    motivo_qr = qr_logic.giudica_qr_lista(list(qr))
    if motivo_qr:
        motivi.append(motivo_qr)
        verdetto = MALEVOLA
    dhash = int(r.info["dhash"], 16) if r.info.get("dhash") else None
    solo_avviso = False
    if dhash is not None:
        trovata = await libreria_immagini.cerca_impronta(dhash, guild_id)
        if trovata is not None:
            v = verdetto_di(trovata.voce.stato)
            if trovata.tipo == "uguale" and v:
                motivi.append(f"libreria_{trovata.voce.stato}_impronta")
                verdetto = _peggiore(verdetto, v)
            elif trovata.tipo == "simile":
                motivi.append("libreria_simile")
                solo_avviso = verdetto == PULITA
                verdetto = _peggiore(verdetto, SOSPETTA)
    return EsitoImmagine(
        verdetto, sha, tuple(motivi), dhash, qr, r.png if verdetto == PULITA else b"", modo_sandbox=r.modo,
        da_libreria=any(m.startswith("libreria_") for m in motivi) and not motivo_qr, solo_avviso=solo_avviso,
    )


async def impronte(dati: bytes) -> tuple[str, int | None]:
    """SHA-256 e dHash di un'immagine (per le aggiunte dell'owner). dHash None se la sandbox non risponde."""
    byte = controlla_byte(dati)
    if byte.troppo_grande or byte.tipo is None:
        return byte.sha256, None
    try:
        voce = await quarantena.salva(dati, 0, byte.sha256, ore=quarantena.ORE_PULITA)
    except Exception:
        return byte.sha256, None
    try:
        r = await coda_immagini.esegui(0, lambda: sandbox.analizza(voce.nome))
        return byte.sha256, (int(r.info["dhash"], 16) if r.riuscita and r.info.get("dhash") else None)
    except Exception:
        return byte.sha256, None
    finally:
        await quarantena.cancella(voce.nome)
