"""
desktop/iyokai_desktop/gui/incolla.py
=====================================
«Incolla in Discord» (acceso di base, la persona lo spegne dalle Impostazioni: D182): porta in primo piano la finestra del programma Discord e
preme Ctrl+V con l'input di Windows. Il testo è già negli appunti (lo mette `Programma.incolla_in_discord`). Regole fisse:
si preme SOLO Ctrl+V (mai Invio, mai testo scritto tasto per tasto: la persona rilegge e invia da sé), e solo se Discord
è davvero in primo piano; se non lo è, non si preme niente. Nessun accesso all'account: si guarda solo quali finestre ci sono.
Solo Windows: altrove `porta_e_incolla` dice `solo_windows`.
Funzioni coperte: SPEC D.15
Dipende da: clip_windows.py (e_windows)
"""

from __future__ import annotations

import ctypes
import time

from .. import nativo
from ..clip_windows import e_windows

NOMI_PROCESSO_DISCORD = ("discord.exe", "discordptb.exe", "discordcanary.exe", "discorddevelopment.exe")
VK_CONTROL, VK_V = 0x11, 0x56
TASTO_INPUT = 1  # INPUT_KEYBOARD
TASTO_SU = 0x0002  # KEYEVENTF_KEYUP
PROCESSO_LIMITATO = 0x1000  # PROCESS_QUERY_LIMITED_INFORMATION
RIPRISTINA = 9  # SW_RESTORE
TENTATIVI_PRIMO_PIANO = 6
PAUSA_PRIMO_PIANO = 0.1


class ErroreIncolla(Exception):
    """`codice`: `solo_windows`, `discord_non_trovato`, `discord_non_in_primo_piano` (chiave `err_<codice>` della finestra)."""

    def __init__(self, codice: str) -> None:
        super().__init__(codice)
        self.codice = codice


class _TastoInput(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort), ("dwFlags", ctypes.c_uint32), ("time", ctypes.c_uint32), ("dwExtraInfo", ctypes.c_size_t)]


class _Unione(ctypes.Union):
    # Stessa misura del vero INPUT di Windows (la parte più grande è un'altra struttura che qui non serve).
    _fields_ = [("tasto", _TastoInput), ("misura", ctypes.c_ubyte * (32 if ctypes.sizeof(ctypes.c_size_t) == 8 else 24))]


class Input(ctypes.Structure):
    _fields_ = [("tipo", ctypes.c_uint32), ("dati", _Unione)]


def _evento(codice: int, su: bool) -> Input:
    return Input(TASTO_INPUT, _Unione(tasto=_TastoInput(codice, 0, TASTO_SU if su else 0, 0, 0)))


class ApiWindows:
    """Le chiamate vere a Windows. Si sostituisce con un finto nelle prove (`user32`, `kernel32`, `invia`)."""

    def __init__(self, user32=None, kernel32=None, invia=None) -> None:
        self._u, self._k, self._invia = user32, kernel32, invia

    def _user32(self):
        if self._u is None:
            self._u = ctypes.windll.user32
        return self._u

    def _kernel32(self):
        if self._k is None:
            self._k = ctypes.windll.kernel32
        return self._k

    def _nome_processo(self, numero: int) -> str:
        k = self._kernel32()
        maniglia = k.OpenProcess(PROCESSO_LIMITATO, False, numero)
        if not maniglia:
            return ""
        try:
            spazio = ctypes.create_unicode_buffer(1024)
            lunghezza = ctypes.c_uint32(1024)
            if not k.QueryFullProcessImageNameW(maniglia, 0, spazio, ctypes.byref(lunghezza)):
                return ""
            return spazio.value.replace("\\", "/").rsplit("/", 1)[-1].lower()
        finally:
            k.CloseHandle(maniglia)

    def finestre_discord(self) -> list[int]:
        """Le finestre visibili e con un titolo del programma Discord, dalla più in alto."""
        u, trovate = self._user32(), []

        @ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
        def ogni(finestra, _):
            if u.IsWindowVisible(finestra) and u.GetWindowTextLengthW(finestra) > 0:
                numero = ctypes.c_uint32(0)
                u.GetWindowThreadProcessId(finestra, ctypes.byref(numero))
                if self._nome_processo(numero.value) in NOMI_PROCESSO_DISCORD:
                    trovate.append(finestra)
            return 1

        u.EnumWindows(ogni, 0)
        return trovate

    def porta_in_primo_piano(self, finestra: int) -> None:
        u = self._user32()
        if u.IsIconic(finestra):
            u.ShowWindow(finestra, RIPRISTINA)
        u.SetForegroundWindow(finestra)

    def in_primo_piano(self) -> int:
        return int(self._user32().GetForegroundWindow() or 0)

    def premi_ctrl_v(self) -> None:
        """Ctrl giù, V giù, V su, Ctrl su: quattro eventi, nient'altro."""
        eventi = (Input * 4)(_evento(VK_CONTROL, False), _evento(VK_V, False), _evento(VK_V, True), _evento(VK_CONTROL, True))
        invia = self._invia or self._user32().SendInput
        if invia(4, eventi, ctypes.sizeof(Input)) != 4:
            raise ErroreIncolla("discord_non_in_primo_piano")  # Windows non ha accettato l'input (altra finestra con più diritti)


class IncollaInDiscord:
    def __init__(self, api=None, attendi=time.sleep, e_win: bool | None = None) -> None:
        self._api = api
        self._attendi = attendi
        self._e_win = e_windows() if e_win is None else e_win

    def porta_e_incolla(self) -> None:
        """Discord in primo piano, poi Ctrl+V. Se Discord non c'è o non viene in primo piano non si preme niente."""
        if not self._e_win:
            raise ErroreIncolla("solo_windows")
        api = self._api or ApiWindows()
        finestre = api.finestre_discord()
        if not finestre:
            raise ErroreIncolla("discord_non_trovato")
        api.porta_in_primo_piano(finestre[0])
        for _ in range(TENTATIVI_PRIMO_PIANO):
            self._attendi(PAUSA_PRIMO_PIANO)
            if api.in_primo_piano() in finestre:
                api.premi_ctrl_v()
                return
        raise ErroreIncolla("discord_non_in_primo_piano")


nativo.usa_su_windows(globals(), "ApiWindows", errore=ErroreIncolla)
