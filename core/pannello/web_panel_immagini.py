"""
core/pannello/web_panel_immagini.py
===================================
Caricamento sicuro e comune delle immagini del pannello (WP2, #91): il modulo con il file si legge a pezzi con un tetto di byte (mai tutto in memoria),
accetta solo i campi attesi, il tipo si decide dai primi byte (PNG, JPEG, WebP, GIF) e mai dal nome o dal content-type, i pixel dichiarati hanno un tetto
prima di ogni decodifica. Il nome del file non si usa mai: niente va su disco. CSRF e limite di frequenza li mette la funzione di scrittura del server
(`_modulo_caricamento` in core/pannello/web_panel_server.py). La copia senza metadati la rifa `core/ruoli/ruoli_immagini.py` (sandbox).
Funzioni coperte: SPEC §24.15 (WP2, #91), RUO-053, CFG-030
Dipende da: core/immagini/immagini_byte_logic.py, core/immagini/safe_image.py
"""

from __future__ import annotations

from aiohttp import BodyPartReader, MultipartReader, web

from core.immagini_byte_logic import controlla_byte
from core.safe_image import MAX_IMAGE_BYTES, MAX_PIXELS

MAX_BYTE = MAX_IMAGE_BYTES
MARGINE_MODULO = 64 * 1024  # intestazioni delle parti e campi di testo
DIMENSIONE_MASSIMA_CARICAMENTO = MAX_BYTE + MARGINE_MODULO
FORMATI = ("png", "jpeg", "webp", "gif")
MAX_CAMPO_TESTO = 256
CAMPO_FILE = "immagine"
_PEZZO = 64 * 1024


class CaricamentoRifiutato(Exception):
    """Il modulo non si legge: `stato` HTTP, `chiave` del titolo e `messaggio` della pagina di errore."""

    def __init__(self, stato: int, chiave: str, messaggio: str) -> None:
        super().__init__(chiave)
        self.stato, self.chiave, self.messaggio = stato, chiave, messaggio


class ImmagineRifiutata(Exception):
    """L'immagine non si può usare: `chiave` è il testo per chi la carica."""

    def __init__(self, chiave: str) -> None:
        super().__init__(chiave)
        self.chiave = chiave


def _troppo_grande() -> CaricamentoRifiutato:
    return CaricamentoRifiutato(413, "pw_err_file_troppo_grande", "pw_err_l_immagine_puo_essere_al_massimo")


def _non_valido() -> CaricamentoRifiutato:
    return CaricamentoRifiutato(400, "pw_err_richiesta_non_valida", "pw_err_il_modulo_non_e_valido_ricarica")


async def _leggi_parte(parte: BodyPartReader, massimo: int) -> bytes:
    """I byte di una parte, a pezzi: oltre `massimo` si smette di leggere."""
    dati = bytearray()
    while True:
        pezzo = await parte.read_chunk(_PEZZO)
        if not pezzo:
            return bytes(dati)
        dati += pezzo
        if len(dati) > massimo:
            raise _troppo_grande()


async def leggi_caricamento(request: web.Request, testi: tuple[str, ...] = ()) -> dict:
    """
    Le parti del modulo: `csrf`, i campi di testo in `testi` (tagliati a 256 caratteri) e il file `immagine` (byte). Ogni altra parte è rifiutata.
    Solleva CaricamentoRifiutato (413 troppo grande, 400 modulo non valido).
    """
    if request.content_length is None or request.content_length > DIMENSIONE_MASSIMA_CARICAMENTO:
        raise _troppo_grande()
    ammessi = {"csrf", CAMPO_FILE, *testi}
    campi: dict = {}
    try:
        # Non `request.multipart()`: aiohttp applicherebbe a ogni parte `client_max_size` (8 KB).
        lettore = MultipartReader(
            request.headers, request.content,
            client_max_size=DIMENSIONE_MASSIMA_CARICAMENTO, max_size_error_cls=web.HTTPRequestEntityTooLarge,
        )
        async for parte in lettore:
            if not isinstance(parte, BodyPartReader) or parte.name not in ammessi or parte.name in campi:
                raise _non_valido()
            if parte.name == CAMPO_FILE:
                campi[CAMPO_FILE] = await _leggi_parte(parte, MAX_BYTE)
            else:
                testo = await _leggi_parte(parte, MAX_CAMPO_TESTO * 4)
                campi[parte.name] = testo.decode("utf-8", "replace")[:MAX_CAMPO_TESTO]
    except (CaricamentoRifiutato, web.HTTPRequestEntityTooLarge) as errore:
        if isinstance(errore, web.HTTPRequestEntityTooLarge):
            raise _troppo_grande() from errore
        raise
    except (ValueError, AssertionError, KeyError, AttributeError) as errore:
        raise _non_valido() from errore
    return campi


def controlla_byte_immagine(dati: bytes) -> str:
    """
    Il tipo vero (`png`, `jpeg`, `webp` o `gif`) letto dai primi byte, dopo il tetto di byte e di pixel dichiarati: senza decodificare niente.
    Solleva ImmagineRifiutata con `pw_img_troppo_grande`, `pw_img_tipo_non_ammesso` o `pw_img_troppi_pixel`.
    """
    if len(dati) > MAX_BYTE:
        raise ImmagineRifiutata("pw_img_troppo_grande")
    esito = controlla_byte(dati)
    if esito.tipo not in FORMATI:
        raise ImmagineRifiutata("pw_img_tipo_non_ammesso")
    if esito.larghezza is not None and esito.altezza is not None and esito.larghezza * esito.altezza > MAX_PIXELS:  # senza misure decide la sandbox
        raise ImmagineRifiutata("pw_img_troppi_pixel")
    return esito.tipo
