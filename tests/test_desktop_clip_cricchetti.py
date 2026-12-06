"""
tests/test_desktop_clip_cricchetti.py
=====================================
Blocco CL1 (#108): le regole delle clip di iYokai Desktop, come cricchetti (leggono i file, non servono PySide6).
1. La logica pura (`clip.py`) non fa rete, non lancia processi, non usa Qt né il disco.
2. I processi delle clip si lanciano solo da `clip_registratore.py`, sempre con una lista di argomenti: mai `shell=True`, `os.system`, `os.popen`.
3. Le chiamate di Windows (`ctypes.windll`) stanno solo in `clip_windows.py` e `gui/windows.py`.
4. Nessun indirizzo CDN di Discord e nessun token dell'account: la clip passa solo dall'API del bot.
5. Ogni codice di errore delle clip ha il suo testo nelle lingue.
6. Il limite di 100 MB è lo stesso in logica e servizio.
"""

import ast
import json
import re
from pathlib import Path

PACCHETTO = Path(__file__).resolve().parent.parent / "desktop" / "iyokai_desktop"
FILE_CLIP = [PACCHETTO / n for n in ("clip.py", "clip_galleria.py", "clip_registratore.py", "clip_windows.py", "gui/pagine/clip.py")]


def _albero(p: Path) -> ast.AST:
    return ast.parse(p.read_text(encoding="utf-8"))


def _importati(p: Path) -> set[str]:
    nomi = set()
    for n in ast.walk(_albero(p)):
        if isinstance(n, ast.Import):
            nomi |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            nomi.add(n.module.split(".")[0])
    return nomi


def test_i_file_delle_clip_esistono():
    assert all(p.exists() for p in FILE_CLIP)


def test_la_logica_pura_non_ha_effetti():
    assert _importati(PACCHETTO / "clip.py") <= {"__future__", "math", "re", "dataclasses"}


def test_nessun_modulo_non_grafico_delle_clip_usa_qt():
    for p in FILE_CLIP[:4]:
        assert "PySide6" not in _importati(p), p.name


def test_i_processi_solo_dal_registratore_e_senza_shell():
    for p in FILE_CLIP + [PACCHETTO / "libreria.py", PACCHETTO / "servizio.py"]:
        if p.name != "clip_registratore.py":
            assert "subprocess" not in _importati(p), f"{p.name} lancia processi"
    for p in sorted(PACCHETTO.rglob("*.py")):
        for n in ast.walk(_albero(p)):
            if isinstance(n, ast.keyword) and n.arg == "shell":
                raise AssertionError(f"{p.name}: shell=")
            if isinstance(n, ast.Attribute) and n.attr in ("system", "popen") and isinstance(n.value, ast.Name) and n.value.id == "os":
                raise AssertionError(f"{p.name}: os.{n.attr}")


def test_le_chiamate_di_windows_stanno_dove_devono():
    for p in sorted(PACCHETTO.rglob("*.py")):
        if p.name in ("clip_windows.py", "windows.py", "incolla.py"):  # incolla.py: SendInput (D160, cricchetto suo)
            continue
        testo = p.read_text(encoding="utf-8")
        assert "windll" not in testo and "winreg" not in testo, p.name


def test_la_clip_passa_solo_dall_api_del_bot_mai_dal_cdn_ne_dal_token():
    vietato = re.compile(r"cdn\.discordapp|media\.discordapp|discord\.com/api|attachments/|authorization.*token", re.IGNORECASE)
    for p in sorted(PACCHETTO.rglob("*.py")):
        for n in ast.walk(_albero(p)):
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                assert not vietato.search(n.value), f"{p.name}:{n.lineno}"


def test_il_programma_non_manda_mai_nulla_a_nome_della_persona():
    """Le uniche rotte delle clip sono quelle del bot sotto /api/desktop/clip."""
    testo = (PACCHETTO / "servizio.py").read_text(encoding="utf-8")
    rotte = set(re.findall(r'"(/api/[^"]*clip[^"]*)"', testo)) | set(re.findall(r'f"(/api/[^"]*clip[^"]*)"', testo))
    assert rotte and all(r.startswith("/api/desktop/clip") for r in rotte), rotte


def test_ogni_errore_delle_clip_ha_il_suo_testo():
    it = json.loads((PACCHETTO / "lingue" / "it.json").read_text(encoding="utf-8"))
    codici = set()
    for nome in ("clip.py", "clip_galleria.py", "clip_registratore.py", "libreria.py", "servizio.py"):
        for n in ast.walk(_albero(PACCHETTO / nome)):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("ErroreClip", "ErroreServizio") and n.args:
                if isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
                    codici.add(n.args[0].value)
    clip_codici = {c for c in codici if c in {
        "clip_troppo_grande", "clip_formato_non_valido", "file_mancante", "ffmpeg_mancante", "solo_windows", "durata_non_valida", "gia_attivo", "dispositivo_non_valido",
        "non_attivo", "buffer_vuoto", "codifica_fallita", "clip_vuota", "taglio_non_valido", "titolo_non_valido", "file_fuori_dalla_cartella", "oltre_limite"}}
    assert len(clip_codici) == 16, f"un codice non si trova più nel codice: {sorted(clip_codici)}"
    mancanti = sorted(c for c in clip_codici if f"err_{c}" not in it)
    assert not mancanti, mancanti
    for dal_bot in ("clip_spenta", "clip_limite", "permesso_negato", "impostazione_clip_non_valida"):
        assert f"err_{dal_bot}" in it


def test_il_limite_di_100_mb_e_uno_solo():
    from desktop.iyokai_desktop import clip, servizio

    assert clip.LIMITE_BYTE == servizio.MAX_CLIP_BYTE == 100 * 1024 * 1024
    assert clip.INVIO_BYTE < clip.LIMITE_BYTE and clip.OBIETTIVO_BYTE < clip.INVIO_BYTE
