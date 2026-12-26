"""
desktop/iyokai_desktop/clip.py
==============================
La logica pura delle clip (nessuna rete, nessun processo, nessun Qt): scelta del codificatore, comandi di ffmpeg come
liste di argomenti (mai una riga di shell), buffer a segmenti su disco (bitrate per qualità, stima dello spazio, controllo dello
spazio libero, pulizia delle sessioni congelate), taglio, miniatura, calcolo del bitrate per stare sotto
100 MB e decisione «invia / comprimi / oltre il limite», cartella e nome file per gioco.
Anche la cattura a segmenti con sincronia audio/video (`comando_a_segmenti`), usata dal buffer e dalle registrazioni dei tornei (D166).
Funzioni coperte: SPEC D.14, D.17
Dipende da: nativo.py
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from . import nativo

MIB = 1024 * 1024
LIMITE_BYTE = 100 * MIB  # limite di un file nel server del bot (livello 3)
INVIO_BYTE = 99 * MIB  # sotto questa dimensione il file parte com'è
OBIETTIVO_BYTE = 94 * MIB  # dopo la compressione si punta qui: margine per contenitore e imprecisioni
DURATE = (30, 60, 120, 300, 600, 900)  # secondi che il buffer su disco ricorda (da mezzo minuto a 15 minuti)
DURATE_RAPIDE = (30, 60, 120)  # secondi della «clip rapida» (il tasto F10)
DURATA_PREDEFINITA = 60
FPS_AMMESSI = (30, 60)
SEGMENTO = 2  # secondi per segmento del buffer
SEGMENTI_DI_MARGINE = 3
AUDIO_KBPS = 128
# kbit/s del video del buffer su disco per qualità (altezza, fotogrammi al secondo): alto di proposito, il buffer non si ricodifica.
BITRATE_QUALITA = {(1080, 60): 25000, (1080, 30): 15000, (720, 60): 12000, (720, 30): 8000}
ALTEZZA_BUFFER = 1080
GIB = 1024 ** 3
MARGINE_STIMA = 1.1  # un 10% in più di quanto dice il bitrate (picchi del codificatore, contenitore)
MARGINE_SPAZIO = 2  # per accendere serve il doppio della stima libero sul disco
MODI_SALIENTI = ("auto", "editor", "segna")
GIORNI_SESSIONI = (2, 3, 7, 14, 30)
TETTI_SESSIONI_GB = (10, 30, 60, 120)
CODIFICATORI = ("h264_nvenc", "h264_amf", "h264_qsv", "libx264")
FONTI = ("schermo", "finestra")
# Gradini di qualità per Discord, dal migliore al minimo accettabile: (altezza, fps, kbit/s di video minimi).
GRADINI = ((1080, 60, 8000), (1080, 30, 5000), (720, 60, 3500), (720, 30, 1500))
ALTERNATIVE = ("accorcia", "abbassa_qualita", "youtube")
PIATTAFORME_ESTERNE = ("youtube", "x")  # D181: solo quelle con caricamento ufficiale che restituiscono un link
NOMI_ESTERNE = {"youtube": "YouTube", "x": "X"}
CHI_ESTERNA = ("mio", "bot")  # l'account collegato dalla persona o quello del bot
GIOCO_PREDEFINITO = "Desktop"
IGNORATI = frozenset({
    "explorer", "iyokaidesktop", "python", "pythonw", "searchhost", "shellexperiencehost", "applicationframehost", "dwm",
    "textinputhost", "lockapp", "startmenuexperiencehost", "taskmgr",
})
_RISERVATI = frozenset({"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))})
_SEGMENTO = re.compile(r"seg_([0-9]{6})\.ts")
_DISPOSITIVO_VIETATO = re.compile(r"[\x00-\x1f\"]")


class ErroreClip(Exception):
    """`codice`: la parola fissa dell'errore (testo in lingue/*.json come `err_<codice>`); `extra`: dati per spiegarlo."""

    def __init__(self, codice: str, extra: dict | None = None) -> None:
        super().__init__(codice)
        self.codice, self.extra, self.stato = codice, extra or {}, 0


@dataclass(frozen=True)
class Decisione:
    """`azione`: `invia` (com'è), `comprimi` (con `kbps_video`, `altezza`, `fps`) oppure `oltre_limite` (con `alternative`)."""

    azione: str
    kbps_video: int = 0
    altezza: int = 0
    fps: int = 0
    durata_massima: int = 0  # secondi che starebbero al minimo accettabile
    alternative: tuple[str, ...] = field(default_factory=tuple)


# ---------------------------------------------------------------- codificatori
def codificatori_dal_testo(testo: str) -> set[str]:
    """I codificatori H.264 presenti nell'uscita di `ffmpeg -encoders` (riga come « V....D h264_nvenc  NVIDIA NVENC…»)."""
    trovati = set()
    for riga in (testo or "").splitlines():
        parti = riga.split()
        if len(parti) >= 2 and parti[0].startswith("V") and parti[1] in CODIFICATORI:
            trovati.add(parti[1])
    return trovati


def scegli_codificatore(disponibili: set[str], scelta: str = "auto", scartati: frozenset[str] | set[str] = frozenset()) -> str:
    """
    Hardware prima (NVENC, AMF, QSV), poi x264. Una scelta precisa vale se c'è; se manca o è scartata (provata e fallita) si
    ripiega sull'ordine di prima. x264 c'è sempre: se non risulta, si prova lo stesso (ffmpeg lo dirà).
    """
    if scelta in CODIFICATORI and scelta in disponibili and scelta not in scartati:
        return scelta
    for nome in CODIFICATORI:
        if nome in disponibili and nome not in scartati:
            return nome
    return "libx264"


def argomenti_video(codificatore: str, kbps: int, fps: int) -> list[str]:
    """Le opzioni del codificatore a bitrate `kbps`; GOP di un secondo (i tagli cadono su un fotogramma chiave)."""
    k = max(300, int(kbps))
    comuni = ["-b:v", f"{k}k", "-maxrate", f"{int(k * 1.15)}k", "-bufsize", f"{2 * k}k", "-g", str(int(fps)), "-keyint_min", str(int(fps)), "-pix_fmt", "yuv420p"]
    if codificatore == "h264_nvenc":
        return ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", *comuni]
    if codificatore == "h264_amf":
        return ["-c:v", "h264_amf", "-usage", "transcoding", "-quality", "balanced", "-rc", "vbr_peak", *comuni]
    if codificatore == "h264_qsv":
        return ["-c:v", "h264_qsv", "-preset", "medium", *comuni]
    return ["-c:v", "libx264", "-preset", "veryfast", "-sc_threshold", "0", *comuni]  # GOP fisso: niente fotogramma chiave a sorpresa


def dispositivo_valido(nome: str | None) -> str:
    """Il nome di un dispositivo audio (come lo dice Windows): da 1 a 200 caratteri, senza virgolette né controlli."""
    pulito = (nome or "").strip()
    if not 0 < len(pulito) <= 200 or _DISPOSITIVO_VIETATO.search(pulito):
        raise ErroreClip("dispositivo_non_valido")
    return pulito


def dispositivi_audio_dal_testo(testo: str) -> list[str]:
    """I dispositivi audio nell'uscita di `ffmpeg -list_devices true -f dshow -i dummy` (righe con «(audio)»)."""
    nomi = []
    for riga in (testo or "").splitlines():
        trovato = re.search(r'"([^"]+)"\s*\(audio\)', riga)
        if trovato and trovato.group(1) not in nomi:
            nomi.append(trovato.group(1))
    return nomi


# ---------------------------------------------------------------- buffer a segmenti: spazio e scrittura sul disco
def kbps_buffer(fps: int, altezza: int = ALTEZZA_BUFFER) -> int:
    """I kbit/s di video del buffer per la qualità più vicina (non scende sotto 720p; i fotogrammi sono 30 o 60)."""
    qualita = (1080 if altezza >= 1000 else 720, 60 if fps >= 60 else 30)
    return BITRATE_QUALITA[qualita]


def byte_al_secondo(kbps: int, tracce_audio: int = 0) -> float:
    """Quanto scrive il buffer ogni secondo: video e tutte le tracce audio, col margine della stima."""
    return (kbps + AUDIO_KBPS * max(0, tracce_audio)) * 1000 / 8 * MARGINE_STIMA


def stima_buffer(durata: int, fps: int, tracce_audio: int = 0, altezza: int = ALTEZZA_BUFFER) -> dict:
    """`{"byte", "gb", "mb_s", "gb_ora"}`: peso del buffer pieno, scrittura continua sul disco e GB scritti in un'ora."""
    al_secondo = byte_al_secondo(kbps_buffer(fps, altezza), tracce_audio)
    return {"byte": int(al_secondo * durata), "gb": round(al_secondo * durata / GIB, 1), "mb_s": round(al_secondo / MIB, 1), "gb_ora": round(al_secondo * 3600 / GIB, 1)}


def _spazio_mancante(libero: int, stima: int) -> tuple[float, float] | None:
    """I GB che servono (il doppio della stima: il buffer, più le sessioni dei momenti salienti) e quelli liberi. `None`: basta."""
    serve = stima * MARGINE_SPAZIO
    return (math.ceil(serve / GIB * 10) / 10, round(libero / GIB, 1)) if libero < serve else None


def controlla_spazio(libero: int, stima: int) -> None:
    """Errore: `spazio_insufficiente` con `gb`."""
    manca = _spazio_mancante(libero, stima)
    if manca:
        raise ErroreClip("spazio_insufficiente", {"gb": manca[0], "liberi_gb": manca[1]})


def apri_editor(modo: str, gioco_a_schermo_intero: bool) -> bool:
    """Il tasto dei momenti salienti apre l'editor? `editor` sempre, `segna` mai, `auto` solo se non c'è un gioco a schermo intero."""
    assert modo in MODI_SALIENTI, modo
    return modo == "editor" or (modo == "auto" and not gioco_a_schermo_intero)


def sessioni_da_cancellare(sessioni: list[dict], ora: float, giorni: int, tetto_byte: int, protette: frozenset[str] | set[str] = frozenset()) -> list[str]:
    """
    Gli id delle sessioni congelate da togliere: prima quelle più vecchie di `giorni`, poi le più vecchie finché il totale
    sta nel `tetto_byte`. Ogni voce: `{"id", "creata" (secondi), "byte"}`. Le `protette` (aperte) non si toccano.
    """
    da_togliere = [s["id"] for s in sessioni if s["id"] not in protette and ora - s["creata"] > giorni * 86400]
    restanti = sorted((s for s in sessioni if s["id"] not in da_togliere), key=lambda s: s["creata"])
    totale = sum(s["byte"] for s in restanti)
    for s in restanti:
        if totale <= tetto_byte:
            break
        if s["id"] not in protette:
            da_togliere.append(s["id"])
            totale -= s["byte"]
    return da_togliere


# ---------------------------------------------------------------- buffer a segmenti
def filtro_cattura(fonte: str, monitor: int, fps: int, finestra: int | None = None) -> str:
    """
    La sorgente video (grafo lavfi). Schermo: ddagrab (Desktop Duplication); finestra: gfxcapture (Windows Graphics Capture,
    ffmpeg recente). Poi i fotogrammi tornano in memoria normale per qualunque codificatore.
    """
    assert fonte in FONTI, fonte
    if fonte == "finestra" and finestra:
        origine = f"gfxcapture=hwnd={int(finestra)}:capture_cursor=1:max_framerate={int(fps)}"
    else:
        origine = f"ddagrab=output_idx={max(0, int(monitor))}:framerate={int(fps)}:draw_mouse=1"
    return f"{origine},hwdownload,format=bgra"


def comando_a_segmenti(
    ffmpeg: str, cartella: str, codificatore: str, kbps: int, fps: int, fonte: str = "schermo", monitor: int = 0,
    audio_pc: str | None = None, microfono: str | None = None, finestra: int | None = None, segmento: int = SEGMENTO,
    prefisso: str = "seg", altezza: int | None = None, ingresso_video: list[str] | None = None,
    ingressi_audio: list[list[str]] | None = None,
) -> list[str]:
    """
    Cattura a segmenti di `segmento` secondi in `cartella` (`<prefisso>_000000.ts`): video e fino a due tracce audio (PC, microfono)
    separate. Sincronia (D166): fotogrammi a ritmo costante, audio e video sullo stesso orologio (ora del PC sugli ingressi
    audio, `aresample` che riempie i vuoti), GOP fisso. `altezza`: scala il video (larghezza pari in proporzione).
    `ingresso_video` e `ingressi_audio` (liste di argomenti di ingresso) sostituiscono la cattura vera: servono alle prove.
    """
    comando = [ffmpeg, "-hide_banner", "-loglevel", "warning", "-y"]
    comando += ingresso_video if ingresso_video is not None else ["-f", "lavfi", "-i", filtro_cattura(fonte, monitor, fps, finestra)]
    nomi = []
    if ingressi_audio is not None:
        for etichetta, ingresso in zip(("PC", "Microfono"), ingressi_audio):
            comando += ingresso
            nomi.append(etichetta)
    else:
        for etichetta, dispositivo in (("PC", audio_pc), ("Microfono", microfono)):
            if dispositivo:
                comando += ["-use_wallclock_as_timestamps", "1", "-thread_queue_size", "1024", "-f", "dshow", "-i", "audio=" + dispositivo_valido(dispositivo)]
                nomi.append(etichetta)
    comando += ["-map", "0:v"]
    for i, etichetta in enumerate(nomi):
        comando += ["-map", f"{i + 1}:a", f"-metadata:s:a:{i}", f"title={etichetta}"]
    if altezza:
        comando += ["-vf", f"scale=-2:{int(altezza)}"]
    comando += ["-fps_mode:v", "cfr", "-r", str(int(fps))]
    comando += argomenti_video(codificatore, kbps, fps)
    if nomi:
        comando += ["-af", "aresample=async=1:first_pts=0", "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k"]
    comando += [
        "-force_key_frames", f"expr:gte(t,n_forced*{int(segmento)})", "-f", "segment", "-segment_time", str(int(segmento)),
        "-segment_format", "mpegts", "-reset_timestamps", "0", f"{cartella.rstrip('/')}/{prefisso}_%06d.ts",
    ]
    return comando


def comando_buffer(
    ffmpeg: str, cartella: str, codificatore: str, kbps: int, fps: int, fonte: str = "schermo", monitor: int = 0,
    audio_pc: str | None = None, microfono: str | None = None, finestra: int | None = None, **prova,
) -> list[str]:
    """Il buffer in memoria: video e fino a due tracce audio (PC, microfono) separate, a segmenti di 2 secondi in `cartella`."""
    return comando_a_segmenti(ffmpeg, cartella, codificatore, kbps, fps, fonte, monitor, audio_pc, microfono, finestra, **prova)


def segmenti_completi(nomi: list[str]) -> list[str]:
    """Tutti i segmenti finiti, in ordine (l'ultimo, ancora in scrittura, si salta)."""
    return sorted(n for n in nomi if _SEGMENTO.fullmatch(n))[:-1]


def numero_segmento(nome: str) -> int:
    """Il numero di `seg_000012.ts` (12)."""
    trovato = _SEGMENTO.fullmatch(nome)
    assert trovato, nome
    return int(trovato.group(1))


def segmenti_da_unire(nomi: list[str], secondi: int) -> list[str]:
    """Gli ultimi `secondi` secondi di segmenti completi (l'ultimo, ancora in scrittura, si salta), in ordine."""
    ordinati = sorted(n for n in nomi if _SEGMENTO.fullmatch(n))
    return ordinati[:-1][-max(1, math.ceil(secondi / SEGMENTO)):]


def segmenti_da_cancellare(nomi: list[str], durata_massima: int) -> list[str]:
    """I segmenti più vecchi di quanto serve a `durata_massima` secondi (con un po' di margine)."""
    ordinati = sorted(n for n in nomi if _SEGMENTO.fullmatch(n))
    tenere = math.ceil(durata_massima / SEGMENTO) + SEGMENTI_DI_MARGINE
    return ordinati[:-tenere] if len(ordinati) > tenere else []


def testo_lista_concatenazione(percorsi: list[str]) -> str:
    """La lista per il demuxer `concat` di ffmpeg: barre dritte e apici protetti."""
    righe = []
    for p in percorsi:
        sicuro = p.replace("\\", "/").replace("'", "'\\''")
        righe.append(f"file '{sicuro}'")
    return "\n".join(righe) + "\n"


def comando_unisci(ffmpeg: str, lista: str, uscita: str) -> list[str]:
    """Unisce i segmenti in un mp4 senza ricodificare (tutte le tracce audio restano separate)."""
    return [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-map", "0", "-c", "copy",
            "-movflags", "+faststart", uscita]


# ---------------------------------------------------------------- taglio e miniatura
def taglio_valido(inizio: float, fine: float, durata: float) -> tuple[float, float]:
    """Inizio e fine in secondi dentro la clip, almeno 1 secondo in mezzo. Errore: `taglio_non_valido`."""
    if not (0 <= inizio < fine <= durata + 0.01) or fine - inizio < 1:
        raise ErroreClip("taglio_non_valido")
    return float(inizio), min(float(fine), float(durata))


def comando_taglio(ffmpeg: str, ingresso: str, uscita: str, inizio: float, fine: float) -> list[str]:
    """Taglia senza ricodificare (parte dal fotogramma chiave più vicino: il buffer ne mette uno al secondo)."""
    return [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{inizio:.3f}", "-to", f"{fine:.3f}", "-i", ingresso, "-map", "0",
            "-c", "copy", "-movflags", "+faststart", uscita]


def comando_miniatura(ffmpeg: str, ingresso: str, uscita: str, secondo: float = 0.0) -> list[str]:
    return [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{max(0.0, secondo):.3f}", "-i", ingresso, "-frames:v", "1",
            "-vf", "scale=480:-2", "-q:v", "4", uscita]


# ---------------------------------------------------------------- informazioni di un file
def info_dal_testo(testo: str) -> dict:
    """Durata (secondi), altezza, fps e tracce audio dall'uscita di `ffmpeg -i file` (nessun ffprobe necessario)."""
    info: dict = {"durata": 0.0, "altezza": 0, "larghezza": 0, "fps": 0.0, "tracce_audio": 0}
    d = re.search(r"Duration:\s*(\d+):(\d\d):(\d\d(?:\.\d+)?)", testo or "")
    if d:
        info["durata"] = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))
    for riga in (testo or "").splitlines():
        if "Video:" in riga and not info["altezza"]:
            misura = re.search(r"[\s,](\d{2,5})x(\d{2,5})[\s,\[]", riga)
            if misura:
                info["larghezza"], info["altezza"] = int(misura.group(1)), int(misura.group(2))
            f = re.search(r"([\d.]+)\s*fps", riga)
            if f:
                info["fps"] = float(f.group(1))
        if "Audio:" in riga:
            info["tracce_audio"] += 1
    return info


# ---------------------------------------------------------------- compressione per Discord
def kbps_disponibili(durata: float, tracce_audio: int, obiettivo: int = OBIETTIVO_BYTE) -> int:
    """I kbit/s di video che stanno nell'obiettivo (meno l'audio unico per Discord e un 3% di contenitore)."""
    if durata <= 0:
        return 0
    totale = obiettivo * 8 / 1000 / durata * 0.97
    return max(0, int(totale - (AUDIO_KBPS if tracce_audio else 0)))


def decidi(dimensione: int, durata: float, altezza: int, fps: float, tracce_audio: int = 1) -> Decisione:
    """
    Sotto 99 MB il file parte com'è. Sopra: il gradino di qualità più alto che sta nell'obiettivo (non più grande della
    sorgente); se neanche 720p30 ci sta, `oltre_limite` con quanto starebbe e le alternative. Errore: `clip_vuota`.
    """
    if dimensione <= 0 or durata <= 0:
        raise ErroreClip("clip_vuota")
    if dimensione <= INVIO_BYTE:
        return Decisione("invia")
    disponibili = kbps_disponibili(durata, tracce_audio)
    sorgente_h, sorgente_fps = altezza or 1080, fps or 60
    gradini = [g for g in GRADINI if g[0] <= max(sorgente_h, GRADINI[-1][0]) and g[1] <= max(sorgente_fps, 30)]
    for h, f, minimo in gradini:
        if disponibili >= minimo:
            return Decisione("comprimi", kbps_video=min(disponibili, minimo * 3), altezza=min(h, sorgente_h), fps=min(f, int(sorgente_fps)) or f)
    minimo = GRADINI[-1][2]
    massima = int(OBIETTIVO_BYTE * 8 / 1000 * 0.97 / (minimo + (AUDIO_KBPS if tracce_audio else 0)))
    return Decisione("oltre_limite", durata_massima=massima, alternative=ALTERNATIVE)


def scala_filtro(altezza_sorgente: int, altezza: int, fps: int) -> str:
    """Il filtro video: ridimensiona solo se si scende, e porta gli fps al valore scelto."""
    pezzi = []
    if altezza and altezza_sorgente and altezza < altezza_sorgente:
        pezzi.append(f"scale=-2:{int(altezza)}")
    pezzi.append(f"fps={int(fps)}")
    return ",".join(pezzi)


def comandi_comprimi(
    ffmpeg: str, ingresso: str, uscita: str, decisione: Decisione, codificatore: str, tracce_audio: int, altezza_sorgente: int,
    nullo: str = "/dev/null", registro: str = "iyokai_pass",
) -> list[list[str]]:
    """
    I comandi per portare la clip sotto il limite: x264 in due passaggi (la dimensione esce più precisa), gli altri
    codificatori in uno. Discord riproduce solo la prima traccia audio: le tracce si mescolano in una.
    """
    assert decisione.azione == "comprimi", decisione
    video = f"[0:v]{scala_filtro(altezza_sorgente, decisione.altezza, decisione.fps)}[v]"
    if tracce_audio >= 2:
        grafo = f"{video};" + "".join(f"[0:a:{i}]" for i in range(tracce_audio)) + f"amix=inputs={tracce_audio}:normalize=0[a]"
        audio = ["-map", "[a]", "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k"]
    elif tracce_audio == 1:
        grafo, audio = video, ["-map", "0:a:0", "-c:a", "aac", "-b:a", f"{AUDIO_KBPS}k"]
    else:
        grafo, audio = video, ["-an"]
    base = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", ingresso]
    pieno = [*base, "-filter_complex", grafo, "-map", "[v]"]
    solo_video = [*base, "-filter_complex", video, "-map", "[v]"]  # il primo passaggio non usa l'audio
    video_opz = argomenti_video(codificatore, decisione.kbps_video, decisione.fps)
    if codificatore != "libx264":
        return [[*pieno, *audio, *video_opz, "-movflags", "+faststart", uscita]]
    return [
        [*solo_video, "-an", *video_opz, "-pass", "1", "-passlogfile", registro, "-f", "null", nullo],
        [*pieno, *audio, *video_opz, "-pass", "2", "-passlogfile", registro, "-movflags", "+faststart", uscita],
    ]


def prossimo_tentativo(decisione: Decisione, dimensione: int, tentativo: int) -> Decisione | None:
    """Se dopo la compressione il file è ancora sopra il limite si riprova con meno bitrate (al massimo 2 volte), poi None."""
    if dimensione <= INVIO_BYTE:
        return None
    if tentativo >= 2:
        return None
    ridotto = int(decisione.kbps_video * max(0.5, min(0.9, INVIO_BYTE / dimensione * 0.95)))
    if ridotto < GRADINI[-1][2] * 0.6:  # sotto questo la qualità non è più accettabile
        return None
    return Decisione("comprimi", kbps_video=ridotto, altezza=decisione.altezza, fps=decisione.fps)


# ---------------------------------------------------------------- gioco, cartelle e nomi
def nome_cartella_gioco(processo: str | None) -> str:
    """Il nome della cartella di un gioco dal nome del processo («Game.exe» -> «Game»). Mai titoli di finestra né percorsi."""
    nome = (processo or "").replace("\\", "/").rsplit("/", 1)[-1]
    nome = re.sub(r"\.exe\Z", "", nome, flags=re.IGNORECASE)
    nome = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", nome).strip(" .")[:60]
    if not nome or nome.lower() in IGNORATI or nome.lower() in _RISERVATI:
        return GIOCO_PREDEFINITO
    return nome


def _coda_del_nome(titolo: str) -> str:
    resto = re.sub(r"[^\w\-]+", "_", titolo.strip(), flags=re.UNICODE).strip("_")[:50]
    return f"_{resto}" if resto else ""


def nome_file_clip(titolo: str | None, ora) -> str:
    """«2026-12-06_21-30-05_titolo.mp4»: data e ora, poi il titolo ripulito (può mancare)."""
    return ora.strftime("%Y-%m-%d_%H-%M-%S") + _coda_del_nome(titolo or "") + ".mp4"


def tipo_video_dai_byte(inizio: bytes) -> str | None:
    """`mp4` (campo «ftyp» al byte 4) o `webm` (intestazione EBML) dai primi byte; altrimenti None. Non si fida dell'estensione."""
    if len(inizio) >= 12 and inizio[4:8] == b"ftyp":
        return "mp4"
    if inizio[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    return None


nativo.usa(
    globals(), "Decisione", "codificatori_dal_testo", "scegli_codificatore", "argomenti_video", "dispositivo_valido", "dispositivi_audio_dal_testo", "kbps_buffer",
    "byte_al_secondo", "stima_buffer", "_spazio_mancante", "sessioni_da_cancellare", "filtro_cattura", "comando_a_segmenti", "segmenti_completi",
    "numero_segmento", "segmenti_da_unire", "segmenti_da_cancellare", "testo_lista_concatenazione", "comando_unisci", "taglio_valido", "comando_taglio",
    "comando_miniatura", "info_dal_testo", "kbps_disponibili", "decidi", "scala_filtro", "comandi_comprimi", "prossimo_tentativo", "nome_cartella_gioco",
    "_coda_del_nome", "tipo_video_dai_byte", errore=ErroreClip,
)
