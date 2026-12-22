"""
core/immagini/image_thumbnail.py
================================
Elaborazione VERA dei byte dell'immagine — a differenza di
core/immagini/image_thumbnail_logic.py (solo decisioni pure), questo modulo
usa Pillow per aprire, ridimensionare e ri-codificare un'immagine da
zero. Il punto centrale del perché questo esiste: il file
RIGENERATO non è mai il file originale ricaricato — viene decodificato
in memoria e ricreato pixel per pixel, il che elimina automaticamente
qualunque metadato originale (EXIF con posizione GPS, informazioni
del dispositivo, ecc.) senza doverlo ripulire esplicitamente.
L'apertura passa da core.safe_image.apri_in_sandbox (SEC-11): le
dimensioni dichiarate vengono controllate prima di decodificare i
pixel — usato per avatar e allegati del canale trappola, esposti a
chiunque scriva lì.
D61/D62: gli allegati e gli avatar non arrivano mai qui come byte dell'utente: qui entra solo la copia PNG
ricodificata dal processo a parte (`cogs/security/spam_trap.py::_miniatura_sicura`).
Funzioni coperte: REVIEW.md SEC-11, SEC-20, D61 (#152)
"""

from __future__ import annotations

import io
import logging

from PIL import Image

from core.image_thumbnail_logic import THUMBNAIL_MAX_DIMENSION
from core.safe_image import SandboxNonDisponibile, apri_in_sandbox

logger = logging.getLogger("iyokai.image_thumbnail")


def generate_thumbnail(image_bytes: bytes, max_dimension: int = THUMBNAIL_MAX_DIMENSION) -> bytes | None:
    """
    Apre l'immagine, la ridimensiona mantenendo le proporzioni (il
    lato più lungo non supera max_dimension), e la ri-codifica in
    WebP — formato compatto, adatto ad essere incorporato come data
    URI senza appesantire troppo il file HTML finale.

    Restituisce None (non solleva) se l'immagine non è apribile da
    Pillow: un file con estensione .png che in realtà non è
    un'immagine valida (o è corrotto) non deve far fallire l'intera
    generazione del transcript, solo saltare quella singola
    thumbnail.
    """
    try:
        # SEC-11: apri_in_sandbox controlla le dimensioni dichiarate
        # PRIMA di decodificare i pixel — un'immagine "bomba" solleva
        # un'eccezione qui, presa dal catch ampio sotto come
        # qualunque altra immagine non valida.
        # SEC-20: chiediamo subito un'immagine piccola (il doppio
        # della miniatura, per non perdere qualità nel passo LANCZOS
        # sotto): un JPEG viene così decodificato già ridotto.
        with apri_in_sandbox(image_bytes, max_side=max_dimension * 2) as img:
            # Le GIF animate e i PNG con trasparenza vanno convertiti
            # esplicitamente: RGBA per preservare la trasparenza dove
            # presente, altrimenti Pillow potrebbe sollevare in fase
            # di salvataggio WebP per certe modalità di origine (es.
            # palette "P" di una GIF).
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA")

            img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

            output = io.BytesIO()
            img.save(output, format="WEBP", quality=80)
            return output.getvalue()
    except (SandboxNonDisponibile, Exception):
        # Pillow può sollevare diversi tipi di eccezione a seconda di
        # COME il file è malformato (UnidentifiedImageError, OSError,
        # ecc.) — un catch ampio qui è intenzionale: qualunque sia il
        # motivo, il comportamento voluto è identico (salta questa
        # thumbnail, logga, continua con le altre).
        logger.warning("Impossibile generare la thumbnail per un allegato — saltato.")
        return None
