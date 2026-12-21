"""
tests/test_cancello_cricchetto.py
=================================
Cricchetto del cancello dei download (#69): ogni scaricamento di byte di un file degli utenti (`await x.read()`,
`.save(`, `.to_file(`) nel codice di produzione sta dentro `async with <cancello>.posto(...)`, cioe' passa da
`core/log/allegati_cancello.py` (tetti condivisi da tutto il bot), oppure e' nell'elenco ESENTI con il motivo.
Un nuovo scaricamento non gestito fa fallire il test: o si passa dal cancello (`leggi_allegato`) o si motiva qui.
Funzioni coperte: SPEC §8.16 (D74); SICUREZZA.md §7
"""

import ast
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
CARTELLE = ("cogs", "core")

# (file, testo del ricevente) -> motivo. Elenco chiuso: non si allarga per far passare un test.
ESENTI: dict[tuple[str, str], str] = {
    ("core/backup/backup_clone_logic.py", "emoji"): "emoji del server (max 256 KiB), una alla volta, non e' un file di un utente",
    ("core/backup/backup_clone_logic.py", "sticker"): "sticker del server (max 512 KiB), uno alla volta, non e' un file di un utente",
    ("core/backup/backup_clone_logic.py", "suono"): "suono del server (max 512 KiB), uno alla volta, non e' un file di un utente",
    ("core/backup/backup_clone_logic.py", "avatar"): "avatar del webhook del server (piccolo), uno alla volta",
    ("core/app/clip_esterna.py", "risposta.content"): "risposta JSON dell'API di caricamento della piattaforma (YouTube, X), con tetto proprio (MAX_RISPOSTA)",
    ("core/base/hot_patch.py", "risposta.content"): "download dell'aggiornamento dell'owner da un indirizzo fisso, con tetto proprio",
    ("core/anticheat/iyokai_ac_servizio.py", "risposta.content"): "risposta del partner AC a indirizzo scelto dall'owner, con tetto proprio (MAX_RISPOSTA)",
    ("core/immagini/immagini_sandbox.py", "proc.stdout"): "uscita del processo della sandbox, non un file di un utente",
    ("core/musica/music_spotify_mercati.py", "risposta.content"): "risposta JSON di un'API fissa, con tetto proprio",
    ("core/web/patreon_server.py", "request"): "corpo di una richiesta web in arrivo (webhook), limitato dal server web",
    ("core/ruoli/ruoli_collegati_rete.py", "risposta.content"): "risposta JSON di un'API fissa, con tetto proprio",
    ("core/ticket/ticket_archivio_drive.py", "r.content"): "risposta JSON dell'API di Google Drive a indirizzo fisso, con tetto proprio (MAX_RISPOSTA)",
    ("core/web/voto_server.py", "request"): "corpo di una richiesta web in arrivo (webhook), limitato dal server web",
    ("core/web/web_servizi_logic.py", "r.content"): "risposta di un servizio a indirizzo fisso, con tetto proprio",
}
# Risorse di Discord (non file caricati dagli utenti): avatar, icone del server, emoji. Piccole e gia' limitate da Discord.
RISORSE_DISCORD = ("display_avatar", ".icon", "PartialEmoji")


def _ricevente(n: ast.Call) -> str:
    return ast.unparse(n.func.value)


def _sotto_posto(antenati: list[ast.AST]) -> bool:
    for a in antenati:
        if isinstance(a, ast.AsyncWith):
            for voce in a.items:
                c = voce.context_expr
                if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == "posto":
                    return True
    return False


def _scaricamenti_scoperti() -> list[str]:
    scoperti = []
    for cartella in CARTELLE:
        for percorso in sorted((RADICE / cartella).rglob("*.py")):
            albero = ast.parse(percorso.read_text(encoding="utf-8"))
            rel = percorso.relative_to(RADICE).as_posix()
            genitori: dict[ast.AST, ast.AST] = {}
            for padre in ast.walk(albero):
                for figlio in ast.iter_child_nodes(padre):
                    genitori[figlio] = padre
            for n in ast.walk(albero):
                if not (isinstance(n, ast.Await) and isinstance(n.value, ast.Call)):
                    continue
                call = n.value
                if not (isinstance(call.func, ast.Attribute) and call.func.attr in ("read", "save", "to_file")):
                    continue
                chi = _ricevente(call)
                if chi.endswith("_repo") or any(r in chi for r in RISORSE_DISCORD):
                    continue
                antenati, x = [], n
                while x in genitori:
                    x = genitori[x]
                    antenati.append(x)
                if _sotto_posto(antenati) or (rel, chi) in ESENTI:
                    continue
                scoperti.append(f"{rel}:{n.lineno} await {chi}.{call.func.attr}()")
    return scoperti


def test_ogni_scaricamento_di_file_degli_utenti_passa_dal_cancello():
    scoperti = _scaricamenti_scoperti()
    assert not scoperti, "Scaricamenti fuori dal cancello (usa `leggi_allegato` o `cancello.posto`):\n" + "\n".join(scoperti)


def test_gli_esenti_esistono_ancora():
    """Un'esenzione che non corrisponde piu' a nulla va tolta: l'elenco resta stretto."""
    presenti = set()
    for cartella in CARTELLE:
        for percorso in (RADICE / cartella).rglob("*.py"):
            rel = percorso.relative_to(RADICE).as_posix()
            for n in ast.walk(ast.parse(percorso.read_text(encoding="utf-8"))):
                if isinstance(n, ast.Await) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute):
                    presenti.add((rel, _ricevente(n.value)))
    assert not [e for e in ESENTI if e not in presenti]
