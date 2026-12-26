//! desktop/rust/nucleo/src/clip.rs
//! ===============================
//! La logica delle clip: codificatore, comandi di ffmpeg come liste di argomenti (mai una riga di shell), buffer a segmenti, spazio sul
//! disco, compressione sotto i 100 MB di Discord, nomi di cartelle e file.
//! Funzioni coperte: D161, D166, D200

use std::sync::LazyLock;

use regex_lite::Regex;

use crate::Errore;
use crate::testo::{arrotonda, di_parola, lungo, primi, pulito, spazio, una_riga};

const MIB: f64 = 1024.0 * 1024.0;
const GIB: f64 = MIB * 1024.0;
/// Sotto questa dimensione il file parte com'è.
const INVIO_BYTE: u64 = 99 * 1024 * 1024;
/// Dopo la compressione si punta qui: margine per contenitore e imprecisioni.
pub const OBIETTIVO_BYTE: u64 = 94 * 1024 * 1024;
pub const DURATE: [u32; 6] = [30, 60, 120, 300, 600, 900];
pub const DURATE_RAPIDE: [u32; 3] = [30, 60, 120];
/// Secondi per segmento del buffer.
pub const SEGMENTO: u32 = 2;
const SEGMENTI_DI_MARGINE: usize = 3;
pub const AUDIO_KBPS: u32 = 128;
/// Un 10% in più di quanto dice il bitrate: picchi del codificatore, contenitore.
const MARGINE_STIMA: f64 = 1.1;
/// Per accendere il buffer serve il doppio della stima libero sul disco.
const MARGINE_SPAZIO: u64 = 2;
/// Hardware prima, poi x264 che c'è sempre.
const CODIFICATORI: [&str; 4] = ["h264_nvenc", "h264_amf", "h264_qsv", "libx264"];
/// Dal migliore al minimo accettabile per Discord: altezza, fotogrammi al secondo, kbit/s minimi.
const GRADINI: [(u32, u32, u32); 4] = [(1080, 60, 8000), (1080, 30, 5000), (720, 60, 3500), (720, 30, 1500)];
const KBPS_MINIMI: u32 = GRADINI[3].2;
const GIOCO_PREDEFINITO: &str = "Desktop";
/// Programmi di Windows (e noi): non sono giochi.
const IGNORATI: [&str; 12] = [
    "explorer",
    "iyokaidesktop",
    "python",
    "pythonw",
    "searchhost",
    "shellexperiencehost",
    "applicationframehost",
    "dwm",
    "textinputhost",
    "lockapp",
    "startmenuexperiencehost",
    "taskmgr",
];

fn regola(testo: &str) -> Regex {
    Regex::new(testo).expect("scritta qui")
}
fn lista(voci: &[&str]) -> Vec<String> {
    voci.iter().map(|&v| v.into()).collect()
}
/// L'inizio di ogni comando: senza intestazione, solo i messaggi del livello scelto, sovrascrive l'uscita.
pub(crate) fn comando(ffmpeg: &str, livello: &str, poi: &[&str]) -> Vec<String> {
    lista(&[&[ffmpeg, "-hide_banner", "-loglevel", livello, "-y"], poi].concat())
}

/// I codificatori H.264 nell'uscita di `ffmpeg -encoders`.
pub fn codificatori_dal_testo(testo: &str) -> Vec<&'static str> {
    let nome = |riga: &str| {
        let mut parti = riga.split(spazio).filter(|p| !p.is_empty());
        let video = parti.next()?.starts_with('V');
        parti.next().filter(|_| video).map(Into::into)
    };
    let trovati: Vec<String> = testo.lines().filter_map(nome).collect();
    CODIFICATORI.into_iter().filter(|c| trovati.iter().any(|t| t == c)).collect()
}

/// La scelta precisa vale se c'è e non è già fallita; altrimenti il primo che va.
pub fn scegli_codificatore(disponibili: &[String], scelta: &str, scartati: &[String]) -> &'static str {
    let va = |c: &&str| disponibili.iter().any(|d| d == c) && !scartati.iter().any(|s| s == c);
    let precisa = CODIFICATORI.into_iter().find(|&c| c == scelta).filter(va);
    precisa.or_else(|| CODIFICATORI.into_iter().find(va)).unwrap_or("libx264")
}

/// Le opzioni del codificatore; un fotogramma chiave al secondo, così i tagli cadono giusti.
pub fn argomenti_video(codificatore: &str, kbps: u32, fps: u32) -> Vec<String> {
    let k = kbps.max(300);
    let mut c = lista(match codificatore {
        "h264_nvenc" => &["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr"],
        "h264_amf" => &["-c:v", "h264_amf", "-usage", "transcoding", "-quality", "balanced", "-rc", "vbr_peak"],
        "h264_qsv" => &["-c:v", "h264_qsv", "-preset", "medium"],
        _ => &["-c:v", "libx264", "-preset", "veryfast", "-sc_threshold", "0"],
    });
    let massimo = (f64::from(k) * 1.15) as u32;
    let (b, m, buf, g) = (format!("{k}k"), format!("{massimo}k"), format!("{}k", 2 * u64::from(k)), fps.to_string());
    c.extend(lista(&["-b:v", &b, "-maxrate", &m, "-bufsize", &buf, "-g", &g, "-keyint_min", &g, "-pix_fmt", "yuv420p"]));
    c
}

/// Il nome di un dispositivo audio come lo dice Windows: niente virgolette né caratteri di controllo.
pub fn dispositivo_valido(nome: &str) -> Result<&str, Errore> {
    let n = pulito(nome);
    let giusto = (1..=200).contains(&lungo(n)) && !n.contains(|c: char| c < ' ' || c == '"');
    if giusto { Ok(n) } else { Err(Errore("dispositivo_non_valido")) }
}
/// I dispositivi audio nell'uscita di `ffmpeg -list_devices true -f dshow -i dummy`.
pub fn dispositivi_audio_dal_testo(testo: &str) -> Vec<String> {
    static RIGA: LazyLock<Regex> = LazyLock::new(|| regola(r#""([^"]+)"\s*\(audio\)"#));
    let mut nomi: Vec<String> = Vec::new();
    for nome in testo.lines().filter_map(|r| Some(RIGA.captures(r)?[1].to_owned())) {
        if !nomi.contains(&nome) {
            nomi.push(nome)
        }
    }
    nomi
}

/// I kbit/s del buffer per la qualità più vicina: alti di proposito, il buffer non si ricodifica.
pub fn kbps_buffer(fps: u32, altezza: u32) -> u32 {
    match (altezza >= 1000, fps >= 60) {
        (true, true) => 25_000,
        (true, false) => 15_000,
        (false, true) => 12_000,
        (false, false) => 8_000,
    }
}
/// Quanto scrive il buffer ogni secondo, con tutte le tracce audio e il margine della stima.
pub fn byte_al_secondo(kbps: u32, tracce_audio: u32) -> f64 {
    f64::from(kbps + AUDIO_KBPS * tracce_audio) * 1000.0 / 8.0 * MARGINE_STIMA
}
pub struct Stima {
    pub byte: u64,
    pub gb: f64,
    pub mb_s: f64,
    pub gb_ora: f64,
}
pub fn stima_buffer(durata: u32, fps: u32, tracce_audio: u32, altezza: u32) -> Stima {
    let s = byte_al_secondo(kbps_buffer(fps, altezza), tracce_audio);
    let d = f64::from(durata);
    Stima {
        byte: (s * d) as u64,
        gb: arrotonda(s * d / GIB, 1),
        mb_s: arrotonda(s / MIB, 1),
        gb_ora: arrotonda(s * 3600.0 / GIB, 1),
    }
}
/// Se lo spazio non basta: i GB che servono e quelli liberi.
pub fn spazio_mancante(libero: u64, stima: u64) -> Option<(f64, f64)> {
    let serve = stima * MARGINE_SPAZIO;
    (libero < serve).then(|| ((serve as f64 / GIB * 10.0).ceil() / 10.0, arrotonda(libero as f64 / GIB, 1)))
}

#[derive(Clone)]
pub struct Sessione {
    pub id: String,
    /// Secondi dal 1970.
    pub creata: f64,
    pub byte: u64,
}
/// Prima le sessioni più vecchie di `giorni`, poi le più vecchie finché il totale sta nel tetto. Quelle aperte non si toccano.
pub fn sessioni_da_cancellare(sessioni: &[Sessione], ora: f64, giorni: u32, tetto: u64, protette: &[String]) -> Vec<String> {
    let aperta = |s: &Sessione| protette.contains(&s.id);
    let scaduta = |s: &Sessione| !aperta(s) && ora - s.creata > f64::from(giorni) * 86_400.0;
    let mut via: Vec<String> = sessioni.iter().filter(|s| scaduta(s)).map(|s| s.id.clone()).collect();
    let mut restanti: Vec<&Sessione> = sessioni.iter().filter(|s| !via.contains(&s.id)).collect();
    restanti.sort_by(|a, b| a.creata.total_cmp(&b.creata));
    let mut totale: u64 = restanti.iter().map(|s| s.byte).sum();
    for s in restanti {
        if totale <= tetto {
            break;
        }
        if !aperta(s) {
            via.push(s.id.clone());
            totale -= s.byte;
        }
    }
    via
}

/// La sorgente video: una finestra (Windows Graphics Capture) o tutto lo schermo (Desktop Duplication).
pub fn filtro_cattura(fonte: &str, monitor: u32, fps: u32, finestra: Option<u64>) -> String {
    let origine = match finestra.filter(|&f| fonte == "finestra" && f != 0) {
        Some(f) => format!("gfxcapture=hwnd={f}:capture_cursor=1:max_framerate={fps}"),
        None => format!("ddagrab=output_idx={monitor}:framerate={fps}:draw_mouse=1"),
    };
    format!("{origine},hwdownload,format=bgra")
}

pub struct Cattura<'a> {
    pub ffmpeg: &'a str,
    pub cartella: &'a str,
    pub codificatore: &'a str,
    pub kbps: u32,
    pub fps: u32,
    pub fonte: &'a str,
    pub monitor: u32,
    pub audio_pc: Option<&'a str>,
    pub microfono: Option<&'a str>,
    pub finestra: Option<u64>,
    pub segmento: u32,
    pub prefisso: &'a str,
    pub altezza: Option<u32>,
    /// Al posto della cattura vera: servono alle prove.
    pub ingresso_video: Option<Vec<String>>,
    pub ingressi_audio: Option<Vec<Vec<String>>>,
}

/// Cattura a segmenti: video e fino a due tracce audio separate, sullo stesso orologio (D166).
pub fn comando_a_segmenti(c: &Cattura) -> Result<Vec<String>, Errore> {
    let mut args = comando(c.ffmpeg, "warning", &[]);
    match &c.ingresso_video {
        Some(v) => args.extend(v.iter().cloned()),
        None => args.extend(lista(&["-f", "lavfi", "-i", &filtro_cattura(c.fonte, c.monitor, c.fps, c.finestra)])),
    }
    let mut nomi = Vec::new();
    if let Some(ingressi) = &c.ingressi_audio {
        for (nome, ingresso) in ["PC", "Microfono"].into_iter().zip(ingressi) {
            args.extend(ingresso.iter().cloned());
            nomi.push(nome);
        }
    } else {
        for (nome, dispositivo) in [("PC", c.audio_pc), ("Microfono", c.microfono)] {
            let Some(d) = dispositivo.filter(|d| !d.is_empty()) else { continue };
            let sorgente = format!("audio={}", dispositivo_valido(d)?);
            args.extend(lista(&[
                "-use_wallclock_as_timestamps",
                "1",
                "-thread_queue_size",
                "1024",
                "-f",
                "dshow",
                "-i",
                &sorgente,
            ]));
            nomi.push(nome);
        }
    }
    args.extend(lista(&["-map", "0:v"]));
    for (i, nome) in nomi.iter().enumerate() {
        args.extend(["-map".into(), format!("{}:a", i + 1), format!("-metadata:s:a:{i}"), format!("title={nome}")]);
    }
    if let Some(altezza) = c.altezza.filter(|&a| a != 0) {
        args.extend(["-vf".into(), format!("scale=-2:{altezza}")]);
    }
    args.extend(lista(&["-fps_mode:v", "cfr", "-r", &c.fps.to_string()]));
    args.extend(argomenti_video(c.codificatore, c.kbps, c.fps));
    if !nomi.is_empty() {
        args.extend(lista(&["-af", "aresample=async=1:first_pts=0", "-c:a", "aac", "-b:a", &format!("{AUDIO_KBPS}k")]));
    }
    let (chiavi, segmento) = (format!("expr:gte(t,n_forced*{})", c.segmento), c.segmento.to_string());
    let uscita = format!("{}/{}_%06d.ts", c.cartella.trim_end_matches('/'), c.prefisso);
    args.extend(lista(&["-force_key_frames", &chiavi, "-f", "segment", "-segment_time", &segmento, "-segment_format", "mpegts"]));
    args.extend(lista(&["-reset_timestamps", "0", &uscita]));
    Ok(args)
}

/// Il numero di `seg_000012.ts`.
pub fn numero_segmento(nome: &str) -> Option<u32> {
    let n = nome.strip_prefix("seg_")?.strip_suffix(".ts")?;
    (n.len() == 6 && n.bytes().all(|c| c.is_ascii_digit())).then(|| n.parse().ok()).flatten()
}
fn in_ordine(nomi: Vec<String>) -> Vec<String> {
    let mut nomi: Vec<_> = nomi.into_iter().filter(|n| numero_segmento(n).is_some()).collect();
    nomi.sort();
    nomi
}
/// L'ultimo è ancora in scrittura: si salta.
pub fn segmenti_completi(nomi: Vec<String>) -> Vec<String> {
    let mut nomi = in_ordine(nomi);
    nomi.pop();
    nomi
}
pub fn segmenti_da_unire(nomi: Vec<String>, secondi: u32) -> Vec<String> {
    let mut nomi = segmenti_completi(nomi);
    nomi.split_off(nomi.len().saturating_sub(secondi.div_ceil(SEGMENTO).max(1) as usize))
}
/// I segmenti più vecchi di quanto serve, con un po' di margine.
pub fn segmenti_da_cancellare(nomi: Vec<String>, durata_massima: u32) -> Vec<String> {
    let mut nomi = in_ordine(nomi);
    nomi.truncate(nomi.len().saturating_sub(durata_massima.div_ceil(SEGMENTO) as usize + SEGMENTI_DI_MARGINE));
    nomi
}

/// La lista per il demuxer `concat` di ffmpeg: barre dritte e apici protetti.
pub fn testo_lista_concatenazione(percorsi: &[String]) -> String {
    let righe: Vec<_> = percorsi.iter().map(|p| format!("file '{}'", p.replace('\\', "/").replace('\'', r"'\''"))).collect();
    righe.join("\n") + "\n"
}
pub fn comando_unisci(ffmpeg: &str, elenco: &str, uscita: &str) -> Vec<String> {
    let args = ["-f", "concat", "-safe", "0", "-i", elenco, "-map", "0", "-c", "copy", "-movflags", "+faststart", uscita];
    comando(ffmpeg, "error", &args)
}

/// Dentro la clip e lungo almeno un secondo.
pub fn taglio_valido(inizio: f64, fine: f64, durata: f64) -> Result<(f64, f64), Errore> {
    let giusto = 0.0 <= inizio && inizio < fine && fine <= durata + 0.01 && fine - inizio >= 1.0;
    if giusto { Ok((inizio, fine.min(durata))) } else { Err(Errore("taglio_non_valido")) }
}
pub fn comando_taglio(ffmpeg: &str, ingresso: &str, uscita: &str, inizio: f64, fine: f64) -> Vec<String> {
    let (da, a) = (format!("{inizio:.3}"), format!("{fine:.3}"));
    let args = ["-ss", &da, "-to", &a, "-i", ingresso, "-map", "0", "-c", "copy", "-movflags", "+faststart", uscita];
    comando(ffmpeg, "error", &args)
}
pub fn comando_miniatura(ffmpeg: &str, ingresso: &str, uscita: &str, secondo: f64) -> Vec<String> {
    let da = format!("{:.3}", secondo.max(0.0));
    comando(ffmpeg, "error", &["-ss", &da, "-i", ingresso, "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "4", uscita])
}

#[derive(Default, Debug)]
pub struct Info {
    pub durata: f64,
    pub altezza: u32,
    pub larghezza: u32,
    pub fps: f64,
    pub tracce_audio: u32,
}
/// Ciò che `ffmpeg -i file` dice di un file.
pub fn info_dal_testo(testo: &str) -> Info {
    static DURATA: LazyLock<Regex> = LazyLock::new(|| regola(r"Duration:\s*(\d+):(\d\d):(\d\d(?:\.\d+)?)"));
    static MISURA: LazyLock<Regex> = LazyLock::new(|| regola(r"[\s,](\d{2,5})x(\d{2,5})[\s,\[]"));
    static FPS: LazyLock<Regex> = LazyLock::new(|| regola(r"([\d.]+)\s*fps"));
    let mut info = Info::default();
    if let Some(d) = DURATA.captures(testo) {
        let n = |i: usize| d[i].parse::<f64>().unwrap_or(0.0);
        info.durata = n(1) * 3600.0 + n(2) * 60.0 + n(3);
    }
    for riga in testo.lines() {
        if riga.contains("Video:") && info.altezza == 0 {
            if let Some(m) = MISURA.captures(riga) {
                (info.larghezza, info.altezza) = (m[1].parse().unwrap_or(0), m[2].parse().unwrap_or(0));
            }
            if let Some(f) = FPS.captures(riga) {
                info.fps = f[1].parse().unwrap_or(0.0);
            }
        }
        info.tracce_audio += u32::from(riga.contains("Audio:"));
    }
    info
}

/// I kbit/s di video che stanno nell'obiettivo: meno l'audio e un 3% di contenitore.
pub fn kbps_disponibili(durata: f64, tracce_audio: u32, obiettivo: u64) -> u32 {
    if durata <= 0.0 {
        return 0;
    }
    let totale = (obiettivo * 8) as f64 / 1000.0 / durata * 0.97;
    (totale - f64::from(audio(tracce_audio))).max(0.0) as u32
}
fn audio(tracce: u32) -> u32 {
    if tracce > 0 { AUDIO_KBPS } else { 0 }
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Decisione {
    Invia,
    Comprimi {
        kbps: u32,
        altezza: u32,
        fps: u32,
    },
    /// Secondi che starebbero al minimo accettabile.
    OltreLimite(u32),
}

/// Sotto 99 MB parte com'è; sopra, il gradino di qualità più alto che ci sta, mai più grande della sorgente.
pub fn decidi(dimensione: u64, durata: f64, altezza: u32, fps: f64, tracce_audio: u32) -> Result<Decisione, Errore> {
    if dimensione == 0 || durata <= 0.0 {
        return Err(Errore("clip_vuota"));
    }
    if dimensione <= INVIO_BYTE {
        return Ok(Decisione::Invia);
    }
    let kbps = kbps_disponibili(durata, tracce_audio, OBIETTIVO_BYTE);
    let (altezza, fps) = (if altezza == 0 { 1080 } else { altezza }, if fps == 0.0 { 60.0 } else { fps });
    let mut gradini = GRADINI.iter().filter(|g| g.0 <= altezza.max(720) && f64::from(g.1) <= fps.max(30.0));
    if let Some(&(h, f, minimo)) = gradini.find(|g| kbps >= g.2) {
        let fps = match f.min(fps as u32) {
            0 => f,
            n => n,
        };
        return Ok(Decisione::Comprimi { kbps: kbps.min(minimo * 3), altezza: h.min(altezza), fps });
    }
    let massima = (OBIETTIVO_BYTE * 8) as f64 / 1000.0 * 0.97 / f64::from(KBPS_MINIMI + audio(tracce_audio));
    Ok(Decisione::OltreLimite(massima as u32))
}

/// Ridimensiona solo se si scende, e porta i fotogrammi al valore scelto.
pub fn scala_filtro(sorgente: u32, altezza: u32, fps: u32) -> String {
    let scala = if altezza != 0 && altezza < sorgente { format!("scale=-2:{altezza},") } else { String::new() };
    format!("{scala}fps={fps}")
}

pub struct Compressione<'a> {
    pub ffmpeg: &'a str,
    pub ingresso: &'a str,
    pub uscita: &'a str,
    pub kbps: u32,
    pub altezza: u32,
    pub fps: u32,
    pub codificatore: &'a str,
    pub tracce_audio: u32,
    pub altezza_sorgente: u32,
    pub nullo: &'a str,
    pub registro: &'a str,
}
/// x264 in due passaggi (la dimensione esce più precisa), gli altri in uno. Discord riproduce solo la prima traccia: si mescolano.
pub fn comandi_comprimi(c: &Compressione) -> Vec<Vec<String>> {
    let video = format!("[0:v]{}[v]", scala_filtro(c.altezza_sorgente, c.altezza, c.fps));
    let kbps_audio = format!("{AUDIO_KBPS}k");
    let (grafo, suono): (_, &[&str]) = match c.tracce_audio {
        0 => (video.clone(), &["-an"]),
        1 => (video.clone(), &["-map", "0:a:0", "-c:a", "aac", "-b:a", &kbps_audio]),
        n => {
            let tracce: String = (0..n).map(|i| format!("[0:a:{i}]")).collect();
            (format!("{video};{tracce}amix=inputs={n}:normalize=0[a]"), &["-map", "[a]", "-c:a", "aac", "-b:a", &kbps_audio])
        }
    };
    let opzioni = argomenti_video(c.codificatore, c.kbps, c.fps);
    let fai = |grafo: &str, suono: &[&str], coda: &[&str]| {
        let mut args = comando(c.ffmpeg, "error", &["-i", c.ingresso, "-filter_complex", grafo, "-map", "[v]"]);
        args.extend(lista(suono));
        args.extend(opzioni.iter().cloned());
        args.extend(lista(coda));
        args
    };
    if c.codificatore != "libx264" {
        return vec![fai(&grafo, suono, &["-movflags", "+faststart", c.uscita])];
    }
    vec![
        fai(&video, &["-an"], &["-pass", "1", "-passlogfile", c.registro, "-f", "null", c.nullo]),
        fai(&grafo, suono, &["-pass", "2", "-passlogfile", c.registro, "-movflags", "+faststart", c.uscita]),
    ]
}

/// Ancora sopra il limite: si riprova con meno bitrate, al massimo due volte e mai sotto una qualità accettabile.
pub fn prossimo_tentativo(kbps: u32, dimensione: u64, tentativo: u32) -> Option<u32> {
    if dimensione <= INVIO_BYTE || tentativo >= 2 {
        return None;
    }
    let ridotto = (f64::from(kbps) * (INVIO_BYTE as f64 / dimensione as f64 * 0.95).clamp(0.5, 0.9)) as u32;
    (f64::from(ridotto) >= f64::from(KBPS_MINIMI) * 0.6).then_some(ridotto)
}

/// «Game.exe» diventa «Game». Mai titoli di finestra né percorsi, mai nomi che Windows riserva.
pub fn nome_cartella_gioco(processo: &str) -> String {
    let nome = processo.rsplit(['/', '\\']).next().unwrap_or_default();
    let taglio = nome.len().checked_sub(4).filter(|&t| nome.get(t..).is_some_and(|f| f.eq_ignore_ascii_case(".exe")));
    let nome: String = nome[..taglio.unwrap_or(nome.len())]
        .chars()
        .map(|c| if c < ' ' || r#"<>:"/\|?*"#.contains(c) { '_' } else { c })
        .collect();
    let nome = primi(nome.trim_matches([' ', '.']), 60);
    let minuscolo = nome.to_lowercase();
    let numerata = |p: &str| minuscolo.strip_prefix(p).is_some_and(|n| matches!(n.as_bytes(), [b'1'..=b'9']));
    let riservato = matches!(minuscolo.as_str(), "" | "con" | "prn" | "aux" | "nul") || numerata("com") || numerata("lpt");
    if riservato || IGNORATI.contains(&minuscolo.as_str()) { GIOCO_PREDEFINITO.into() } else { nome.into() }
}

/// Il titolo di una clip: da 1 a 100 caratteri, a capo e spazi doppi ripuliti.
pub fn titolo_valido(testo: &str) -> Result<String, Errore> {
    let titolo = una_riga(testo);
    if (1..=100).contains(&lungo(&titolo)) { Ok(titolo) } else { Err(Errore("titolo_non_valido")) }
}

/// La parte del nome del file che viene dal titolo, già col trattino basso davanti. Vuota se non resta niente.
pub fn coda_del_nome(titolo: &str) -> String {
    let mut pulita = String::new();
    for c in pulito(titolo).chars() {
        if di_parola(c) || c == '-' {
            pulita.push(c)
        } else if !pulita.ends_with('\0') {
            pulita.push('\0') // una fila di caratteri vietati vale un solo trattino basso
        }
    }
    let pulita = pulita.replace('\0', "_");
    let resto = primi(pulita.trim_matches('_'), 50);
    if resto.is_empty() { String::new() } else { format!("_{resto}") }
}

/// Il tipo dai primi byte: non ci si fida dell'estensione.
pub fn tipo_video_dai_byte(inizio: &[u8]) -> Option<&'static str> {
    match inizio {
        [_, _, _, _, b'f', b't', b'y', b'p', _, _, _, _, ..] => Some("mp4"),
        [0x1A, 0x45, 0xDF, 0xA3, ..] => Some("webm"),
        _ => None,
    }
}
