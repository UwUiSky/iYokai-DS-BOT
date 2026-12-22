"""
desktop/iyokai_desktop/ambiente_pulito.py
=========================================
Toglie dall'ambiente le variabili che farebbero caricare al programma codice o certificati di altri. Su Windows un virus
senza permessi le può scrivere per l'utente e aspettare che iYokai parta da amministratore (modalità torneo). Si chiama
prima di importare Qt e `ssl`.
Funzioni coperte: SPEC D.1
"""

from __future__ import annotations

import os
import sys

# Cartelle di plugin e moduli Qt, argomenti del browser interno, chiavi TLS scritte su file, certificati fidati aggiunti.
PERICOLOSE = (
    "QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "QT_QPA_GENERIC_PLUGINS", "QML_IMPORT_PATH", "QML2_IMPORT_PATH",
    "QT_LOGGING_CONF", "QTWEBENGINEPROCESS_PATH", "QTWEBENGINE_CHROMIUM_FLAGS", "QTWEBENGINE_REMOTE_DEBUGGING",
    "WEBVIEW2_BROWSER_EXECUTABLE_FOLDER", "WEBVIEW2_USER_DATA_FOLDER", "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS",
    "SSLKEYLOGFILE", "SSL_CERT_FILE", "SSL_CERT_DIR", "OPENSSL_CONF", "OPENSSL_MODULES", "BROWSER",
)


def pulisci(ambiente=None, piattaforma: str | None = None) -> list[str]:
    """Toglie le variabili pericolose (solo su Windows: altrove servono a chi sviluppa). Ritorna quelle tolte."""
    ambiente = os.environ if ambiente is None else ambiente
    if not (piattaforma or sys.platform).startswith("win"):
        return []
    trovate = [nome for nome in list(ambiente) if nome.upper() in PERICOLOSE]
    for nome in trovate:
        del ambiente[nome]
    return trovate
