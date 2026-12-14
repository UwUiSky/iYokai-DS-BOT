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
FILE_CL3 = [PACCHETTO / n for n in ("clip_editor.py", "clip_sessioni.py", "gui/pagine/editor_clip.py")]  # CL3: editor, sessioni congelate, finestra dell'editor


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
    assert all(p.exists() for p in FILE_CLIP + FILE_CL3)


def test_la_logica_pura_non_ha_effetti():
    assert _importati(PACCHETTO / "clip.py") <= {"__future__", "math", "re", "dataclasses"}
    assert _importati(PACCHETTO / "clip_editor.py") <= {"__future__", "math", "dataclasses"}  # CL3: le selezioni sono solo calcoli


def test_le_sessioni_non_lanciano_processi_ne_toccano_windows():
    """CL3: i segmenti si congelano con hard link da `clip_sessioni.py`, che non ha processi, rete né Qt."""
    assert not (_importati(PACCHETTO / "clip_sessioni.py") & {"subprocess", "PySide6", "urllib", "socket", "ctypes", "winreg"})


def test_nessun_modulo_non_grafico_delle_clip_usa_qt():
    for p in [*FILE_CLIP[:4], *FILE_CL3[:2]]:
        assert "PySide6" not in _importati(p), p.name


def test_i_processi_solo_dal_registratore_e_senza_shell():
    for p in FILE_CLIP + FILE_CL3 + [PACCHETTO / "libreria.py", PACCHETTO / "servizio.py"]:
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
        if p.name in ("clip_windows.py", "windows.py", "incolla.py", "impronta_pc.py", "tornei_elevazione.py", "aggiornamenti.py", "vecchia_installazione.py"):  # vecchia_installazione.py: voce HKCU della vecchia installazione per utente (D198); aggiornamenti.py: ShellExecute runas dell'installatore (D198); incolla.py: SendInput (D160); impronta_pc.py: MachineGuid (D183); tornei_elevazione.py: modalità torneo (D197)
            continue
        testo = p.read_text(encoding="utf-8")
        assert "windll" not in testo and "winreg" not in testo, p.name


def test_la_clip_passa_solo_dall_api_del_bot_mai_dal_cdn_ne_dal_token():
    vietato = re.compile(r"cdn\.discordapp|media\.discordapp|discord\.com/api|attachments/|authorization.*token", re.IGNORECASE)
    for p in sorted(PACCHETTO.rglob("*.py")):
        for n in ast.walk(_albero(p)):
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                if p.name == "servizio.py" and n.value in ("cdn.discordapp.com", "media.discordapp.net"):
                    continue  # i tornei: il programma controlla solo che l'indirizzo della schermata sia un allegato di Discord, non lo scarica né lo carica
                assert not vietato.search(n.value), f"{p.name}:{n.lineno}"


def test_il_programma_non_manda_mai_nulla_a_nome_della_persona():
    """Le uniche rotte delle clip sono quelle del bot sotto /api/desktop/clip."""
    testo = (PACCHETTO / "servizio.py").read_text(encoding="utf-8")
    rotte = set(re.findall(r'"(/api/[^"]*clip[^"]*)"', testo)) | set(re.findall(r'f"(/api/[^"]*clip[^"]*)"', testo))
    assert rotte and all(r.startswith("/api/desktop/clip") for r in rotte), rotte


def test_ogni_errore_delle_clip_ha_il_suo_testo():
    it = json.loads((PACCHETTO / "lingue" / "it.json").read_text(encoding="utf-8"))
    codici = set()
    for nome in ("clip.py", "clip_galleria.py", "clip_registratore.py", "libreria.py", "servizio.py", "clip_editor.py", "clip_sessioni.py"):
        for n in ast.walk(_albero(PACCHETTO / nome)):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("ErroreClip", "ErroreServizio") and n.args:
                if isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
                    codici.add(n.args[0].value)
    clip_codici = {c for c in codici if c in {
        "clip_troppo_grande", "clip_formato_non_valido", "file_mancante", "ffmpeg_mancante", "solo_windows", "durata_non_valida", "gia_attivo", "dispositivo_non_valido",
        "non_attivo", "buffer_vuoto", "codifica_fallita", "clip_vuota", "taglio_non_valido", "titolo_non_valido", "file_fuori_dalla_cartella", "oltre_limite",
        "spazio_insufficiente", "sessione_non_trovata", "nessuna_selezione", "troppe_selezioni"}}
    assert len(clip_codici) == 20, f"un codice non si trova più nel codice: {sorted(clip_codici)}"
    mancanti = sorted(c for c in clip_codici if f"err_{c}" not in it)
    assert not mancanti, mancanti
    for dal_bot in ("clip_spenta", "clip_limite", "permesso_negato", "impostazione_clip_non_valida"):
        assert f"err_{dal_bot}" in it


def test_il_limite_di_100_mb_e_uno_solo():
    from desktop.iyokai_desktop import clip, servizio

    assert clip.LIMITE_BYTE == servizio.MAX_CLIP_BYTE == 100 * 1024 * 1024
    assert clip.INVIO_BYTE < clip.LIMITE_BYTE and clip.OBIETTIVO_BYTE < clip.INVIO_BYTE


# ------------------------------------------------------------ CL3: buffer lungo, due tasti, editor
def test_il_buffer_non_sta_mai_in_memoria_e_la_cartella_e_sempre_una_nostra():
    """Il buffer si cancella con `rmtree`: il disco scelto dalla persona non si passa mai direttamente, solo una sottocartella nostra."""
    testo = (PACCHETTO / "libreria.py").read_text(encoding="utf-8")
    assert 'clip_base_buffer() / "clip_buffer"' in testo and 'clip_base_buffer() / "clip_sessioni"' in testo
    registratore = (PACCHETTO / "clip_registratore.py").read_text(encoding="utf-8")
    assert "BytesIO" not in registratore and "bytearray" not in registratore


def test_i_tasti_f_da_soli_sono_ammessi_solo_ai_tasti_delle_clip():
    gui = (PACCHETTO / "gui" / "windows.py").read_text(encoding="utf-8")
    assert 'TASTI_CLIP = ("clip", "salienti")' in gui and "RegisterHotKey" in gui
    finestra = (PACCHETTO / "gui" / "finestra.py").read_text(encoding="utf-8")
    assert "clip_attiva()" in finestra and "TASTI_CLIP" in finestra  # si registrano solo a buffer acceso


def test_il_programma_non_apre_l_editor_da_solo_sopra_un_gioco():
    """`apri_editor` decide: «auto» non apre mai l'editor con un gioco a schermo intero (non si ruba lo schermo a chi gioca)."""
    from desktop.iyokai_desktop import clip

    assert clip.apri_editor("auto", True) is False and clip.apri_editor("segna", False) is False
