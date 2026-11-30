"""
desktop/iyokai_desktop/gui/tema.py
==================================
Tema chiaro e scuro della finestra, con i colori del marchio iYokai (fondo quasi nero, cinabro solo per il punto che
conta, mai bianco puro). «Sistema» segue la scelta di Windows, macOS o del desktop.
Funzioni coperte: SPEC D.1
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication

SCURO = {"fondo": "#07070b", "superficie": "#2A2928", "testo": "#C8C4BC", "secondario": "#8A8680", "accento": "#C24A3A", "bordo": "#3a3837"}
CHIARO = {"fondo": "#ECE8E1", "superficie": "#DDD8CF", "testo": "#1d1c1a", "secondario": "#5d5a55", "accento": "#B03F30", "bordo": "#bdb7ab"}


def tema_effettivo(scelto: str) -> str:
    """«chiaro» o «scuro»: `sistema` guarda il tema del sistema (scuro se non si riesce a saperlo)."""
    if scelto in ("chiaro", "scuro"):
        return scelto
    try:
        return "chiaro" if QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Light else "scuro"
    except (AttributeError, RuntimeError):
        return "scuro"


def foglio_di_stile(effettivo: str) -> str:
    c = CHIARO if effettivo == "chiaro" else SCURO
    return f"""
QWidget {{ background-color: {c['fondo']}; color: {c['testo']}; font-size: 13px; }}
QLabel[ruolo="titolo"] {{ font-size: 22px; letter-spacing: -0.5px; }}
QLabel[ruolo="secondario"] {{ color: {c['secondario']}; }}
QLabel[ruolo="errore"] {{ color: {c['accento']}; }}
QLabel[ruolo="codice"] {{ font-size: 34px; letter-spacing: 4px; color: {c['accento']}; }}
QFrame[ruolo="scheda"], QGroupBox {{ background-color: {c['superficie']}; border: 1px solid {c['bordo']}; border-radius: 6px; }}
QGroupBox {{ margin-top: 14px; padding: 12px 8px 8px 8px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; color: {c['secondario']}; background: transparent; }}
QListWidget, QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QKeySequenceEdit {{
    background-color: {c['superficie']}; border: 1px solid {c['bordo']}; border-radius: 4px; padding: 4px; }}
QListWidget::item:selected {{ background-color: {c['accento']}; color: #ECE8E1; }}
QListWidget#navigazione {{ background-color: {c['fondo']}; border: none; border-right: 1px solid {c['bordo']}; font-size: 14px; }}
QListWidget#navigazione::item {{ padding: 10px 14px; }}
QPushButton {{ background-color: {c['superficie']}; border: 1px solid {c['bordo']}; border-radius: 4px; padding: 6px 14px; }}
QPushButton:hover {{ border-color: {c['accento']}; }}
QPushButton:disabled {{ color: {c['secondario']}; }}
QPushButton[ruolo="primario"] {{ background-color: {c['accento']}; color: #ECE8E1; border: none; }}
QStatusBar {{ color: {c['secondario']}; }}
"""
