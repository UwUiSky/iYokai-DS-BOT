"""
desktop/iyokai_desktop/chiave_rilasci.py
========================================
La chiave PUBBLICA con cui il programma controlla i rilasci e i file installati (AG, D163, #108). La scrive l'owner dopo
`scripts/firma_rilascio.py genera-chiavi --scrivi-pubblica`. Una chiave pubblica non è un segreto; la privata non sta mai qui.
Vuota: il programma non può controllare niente (solo prove e sviluppo); `costruisci.ps1` si ferma se è vuota.
Funzioni coperte: SPEC D.16
"""

CHIAVE_PUBBLICA = ""
