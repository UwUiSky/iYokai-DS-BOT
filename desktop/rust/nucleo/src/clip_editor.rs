//! desktop/rust/nucleo/src/clip_editor.rs
//! ======================================
//! L'editor dei momenti salienti: selezioni, segmenti da prendere, miniature.
//! Funzioni coperte: D161, D200

use crate::Errore;
use crate::clip::{AUDIO_KBPS, SEGMENTO, argomenti_video, comando, taglio_valido};
use crate::testo::arrotonda;

const PASSO: f64 = SEGMENTO as f64;
const MAX_SELEZIONI: usize = 20;
const MAX_MINIATURE: f64 = 40.0;

/// Inizio e fine in secondi.
pub type Selezione = (f64, f64);

#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Intervallo {
    pub primo: u32,
    /// Escluso.
    pub ultimo: u32,
    /// Secondi da saltare dall'inizio del primo segmento.
    pub scarto: f64,
    pub durata: f64,
}

/// Trenta secondi prima del segnalibro e cinque dopo, dentro il buffer.
pub fn selezione_predefinita(segnalibro: f64, durata: f64) -> Selezione {
    let inizio = (segnalibro - 30.0).min(durata - 1.0).max(0.0);
    let fine = (segnalibro + 5.0).max(inizio + 1.0).min(durata);
    (arrotonda(inizio, 1), arrotonda(fine, 1))
}

fn in_ordine(mut s: Vec<Selezione>) -> Vec<Selezione> {
    s.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.total_cmp(&b.1)));
    s
}

pub fn selezioni_valide(selezioni: &[Selezione], durata: f64) -> Result<Vec<Selezione>, Errore> {
    match selezioni.len() {
        0 => Err(Errore("nessuna_selezione")),
        n if n > MAX_SELEZIONI => Err(Errore("troppe_selezioni")),
        _ => selezioni.iter().map(|s| taglio_valido(s.0, s.1, durata)).collect::<Result<_, _>>().map(in_ordine),
    }
}

/// Selezioni che si toccano diventano una: unirle non ripete mai lo stesso momento.
pub fn unisci_sovrapposte(selezioni: Vec<Selezione>) -> Vec<Selezione> {
    let mut unite: Vec<Selezione> = Vec::new();
    for s in in_ordine(selezioni) {
        match unite.last_mut().filter(|u| s.0 <= u.1) {
            Some(u) => u.1 = u.1.max(s.1),
            None => unite.push(s),
        }
    }
    unite
}

/// Senza ricodifica gli estremi vanno al segmento più vicino; preciso: tutti i segmenti toccati, e `scarto` dice dove cominciare.
pub fn intervallo_segmenti(totale: u32, s: Selezione, preciso: bool) -> Intervallo {
    let (da, a) = if preciso {
        ((s.0 / PASSO).floor(), (s.1 / PASSO).ceil())
    } else {
        ((s.0 / PASSO).round_ties_even(), (s.1 / PASSO).round_ties_even())
    };
    let primo = (da as u32).min(totale - 1);
    let ultimo = (a as u32).max(primo + 1).min(totale);
    if !preciso {
        return Intervallo { primo, ultimo, scarto: 0.0, durata: f64::from((ultimo - primo) * SEGMENTO) };
    }
    let scarto = (s.0 - f64::from(primo) * PASSO).max(0.0);
    Intervallo { primo, ultimo, scarto: arrotonda(scarto, 3), durata: arrotonda(s.1 - s.0, 3) }
}

/// Più selezioni in una clip: i segmenti in ordine, senza ripetere quelli in comune.
pub fn indici_per_unione(totale: u32, selezioni: Vec<Selezione>) -> Vec<u32> {
    let pezzi = unisci_sovrapposte(selezioni).into_iter().map(|s| intervallo_segmenti(totale, s, false));
    let mut indici: Vec<_> = pezzi.flat_map(|i| i.primo..i.ultimo).collect();
    indici.sort_unstable();
    indici.dedup();
    indici
}

/// Il segmento che contiene quel secondo e il punto dentro di esso.
pub fn segmento_del_secondo(totale: u32, secondo: f64) -> (u32, f64) {
    let indice = ((secondo / PASSO).floor().max(0.0) as u32).min(totale - 1);
    (indice, arrotonda((secondo - f64::from(indice) * PASSO).clamp(0.0, PASSO - 0.1), 3))
}

/// Una miniatura ogni 10 secondi o più, al massimo 40 in tutto.
pub fn passo_miniature(durata: f64) -> u32 {
    ((durata / MAX_MINIATURE).ceil() as u32).max(10)
}
pub fn secondi_delle_miniature(durata: f64) -> Vec<u32> {
    (0..(durata as u32).max(1)).step_by(passo_miniature(durata) as usize).collect()
}

/// Taglio con ricodifica del video: parte esattamente dove si è scelto. Ogni traccia audio resta.
#[allow(clippy::too_many_arguments)] // gli stessi della versione in Python, che la finestra di oggi chiama
pub fn comando_taglio_preciso(
    ffmpeg: &str,
    lista: &str,
    uscita: &str,
    scarto: f64,
    durata: f64,
    codificatore: &str,
    kbps: u32,
    fps: u32,
    con_audio: bool,
) -> Vec<String> {
    let mut c = comando(ffmpeg, "error", &["-f", "concat", "-safe", "0", "-i", lista, "-ss"]);
    c.extend([format!("{scarto:.3}"), "-t".into(), format!("{durata:.3}"), "-map".into(), "0:v".into()]);
    if con_audio {
        c.extend(["-map", "0:a?", "-c:a", "aac", "-b:a"].map(Into::into));
        c.push(format!("{AUDIO_KBPS}k"));
    }
    c.extend(argomenti_video(codificatore, kbps, fps));
    c.extend(["-movflags", "+faststart", uscita].map(Into::into));
    c
}
