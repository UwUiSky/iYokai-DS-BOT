//! desktop/rust/modulo/src/clip.rs
//! ===============================
//! Le clip, l'editor dei momenti salienti e la galleria per la finestra di oggi: solo conversioni.
//! Funzioni coperte: D237, #189

use pyo3::prelude::*;

#[pymodule(submodule)]
pub mod clip {
    use std::collections::{BTreeSet, HashSet};

    use pyo3::prelude::*;
    use pyo3::types::PyTuple;

    use crate::conversioni::Testo;
    use crate::{Errore, errore};
    use iyokai_nucleo::clip as nucleo;

    #[pyclass(frozen, eq)]
    #[derive(PartialEq, Clone)]
    struct Decisione {
        #[pyo3(get)]
        azione: String,
        #[pyo3(get)]
        kbps_video: u32,
        #[pyo3(get)]
        altezza: u32,
        #[pyo3(get)]
        fps: u32,
        #[pyo3(get)]
        durata_massima: u32,
        alternative: Vec<String>,
    }
    #[pymethods]
    impl Decisione {
        #[new]
        #[pyo3(signature = (azione, kbps_video = 0, altezza = 0, fps = 0, durata_massima = 0, alternative = Vec::new()))]
        fn nuova(azione: String, kbps_video: u32, altezza: u32, fps: u32, durata_massima: u32, alternative: Vec<String>) -> Self {
            Self { azione, kbps_video, altezza, fps, durata_massima, alternative }
        }
        #[getter]
        fn alternative<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyTuple>> {
            PyTuple::new(py, &self.alternative)
        }
    }
    impl Decisione {
        fn da(d: nucleo::Decisione) -> Self {
            let (azione, kbps_video, altezza, fps, durata_massima) = match d {
                nucleo::Decisione::Invia => ("invia", 0, 0, 0, 0),
                nucleo::Decisione::Comprimi { kbps, altezza, fps } => ("comprimi", kbps, altezza, fps, 0),
                nucleo::Decisione::OltreLimite(durata) => ("oltre_limite", 0, 0, 0, durata),
            };
            let alternative: &[&str] = if durata_massima > 0 { &["accorcia", "abbassa_qualita", "youtube"] } else { &[] };
            let alternative = alternative.iter().map(|&a| a.into()).collect();
            Self { azione: azione.into(), kbps_video, altezza, fps, durata_massima, alternative }
        }
    }
    /// Ciò che serve di una decisione, da qualunque oggetto con questi campi.
    #[derive(FromPyObject)]
    struct Scelta {
        kbps_video: u32,
        altezza: u32,
        fps: u32,
    }

    #[pyfunction]
    fn codificatori_dal_testo(testo: Testo) -> BTreeSet<&'static str> {
        nucleo::codificatori_dal_testo(testo.unwrap_or_default()).into_iter().collect()
    }
    #[pyfunction]
    #[pyo3(signature = (disponibili, scelta = "auto", scartati = HashSet::new()))]
    fn scegli_codificatore(disponibili: HashSet<String>, scelta: &str, scartati: HashSet<String>) -> &'static str {
        let elenco = |s: HashSet<String>| s.into_iter().collect::<Vec<_>>();
        nucleo::scegli_codificatore(&elenco(disponibili), scelta, &elenco(scartati))
    }
    #[pyfunction]
    fn argomenti_video(codificatore: &str, kbps: u32, fps: u32) -> Vec<String> {
        nucleo::argomenti_video(codificatore, kbps, fps)
    }
    #[pyfunction]
    fn dispositivo_valido(nome: Testo) -> PyResult<String> {
        nucleo::dispositivo_valido(nome.unwrap_or_default()).map(Into::into).map_err(errore)
    }
    #[pyfunction]
    fn dispositivi_audio_dal_testo(testo: Testo) -> Vec<String> {
        nucleo::dispositivi_audio_dal_testo(testo.unwrap_or_default())
    }

    #[pyfunction]
    #[pyo3(signature = (fps, altezza = 1080))]
    fn kbps_buffer(fps: u32, altezza: u32) -> u32 {
        nucleo::kbps_buffer(fps, altezza)
    }
    #[pyfunction]
    #[pyo3(signature = (kbps, tracce_audio = 0))]
    fn byte_al_secondo(kbps: u32, tracce_audio: u32) -> f64 {
        nucleo::byte_al_secondo(kbps, tracce_audio)
    }
    #[derive(IntoPyObject)]
    struct Stima {
        byte: u64,
        gb: f64,
        mb_s: f64,
        gb_ora: f64,
    }
    #[pyfunction]
    #[pyo3(signature = (durata, fps, tracce_audio = 0, altezza = 1080))]
    fn stima_buffer(durata: u32, fps: u32, tracce_audio: u32, altezza: u32) -> Stima {
        let s = nucleo::stima_buffer(durata, fps, tracce_audio, altezza);
        Stima { byte: s.byte, gb: s.gb, mb_s: s.mb_s, gb_ora: s.gb_ora }
    }
    #[pyfunction]
    fn _spazio_mancante(libero: u64, stima: u64) -> Option<(f64, f64)> {
        nucleo::spazio_mancante(libero, stima)
    }
    #[derive(FromPyObject)]
    #[pyo3(from_item_all)]
    struct Sessione {
        id: String,
        creata: f64,
        byte: u64,
    }
    #[pyfunction]
    #[pyo3(signature = (sessioni, ora, giorni, tetto_byte, protette = HashSet::new()))]
    fn sessioni_da_cancellare(
        sessioni: Vec<Sessione>,
        ora: f64,
        giorni: u32,
        tetto_byte: u64,
        protette: HashSet<String>,
    ) -> Vec<String> {
        let sessioni: Vec<_> =
            sessioni.into_iter().map(|s| nucleo::Sessione { id: s.id, creata: s.creata, byte: s.byte }).collect();
        nucleo::sessioni_da_cancellare(&sessioni, ora, giorni, tetto_byte, &protette.into_iter().collect::<Vec<_>>())
    }

    #[pyfunction]
    #[pyo3(signature = (fonte, monitor, fps, finestra = None))]
    fn filtro_cattura(fonte: &str, monitor: i64, fps: u32, finestra: Option<u64>) -> String {
        nucleo::filtro_cattura(fonte, monitor.clamp(0, 99) as u32, fps, finestra)
    }
    #[pyfunction]
    #[pyo3(signature = (ffmpeg, cartella, codificatore, kbps, fps, fonte = "schermo", monitor = 0, audio_pc = None, microfono = None, finestra = None, segmento = nucleo::SEGMENTO, prefisso = "seg", altezza = None, ingresso_video = None, ingressi_audio = None))]
    #[allow(clippy::too_many_arguments)] // gli stessi della versione in Python
    fn comando_a_segmenti(
        ffmpeg: &str,
        cartella: &str,
        codificatore: &str,
        kbps: u32,
        fps: u32,
        fonte: &str,
        monitor: i64,
        audio_pc: Testo,
        microfono: Testo,
        finestra: Option<u64>,
        segmento: u32,
        prefisso: &str,
        altezza: Option<u32>,
        ingresso_video: Option<Vec<String>>,
        ingressi_audio: Option<Vec<Vec<String>>>,
    ) -> PyResult<Vec<String>> {
        let monitor = monitor.clamp(0, 99) as u32;
        nucleo::comando_a_segmenti(&nucleo::Cattura {
            ffmpeg,
            cartella,
            codificatore,
            kbps,
            fps,
            fonte,
            monitor,
            audio_pc,
            microfono,
            finestra,
            segmento,
            prefisso,
            altezza,
            ingresso_video,
            ingressi_audio,
        })
        .map_err(errore)
    }

    #[pyfunction]
    fn segmenti_completi(nomi: Vec<String>) -> Vec<String> {
        nucleo::segmenti_completi(nomi)
    }
    #[pyfunction]
    fn numero_segmento(nome: &str) -> PyResult<u32> {
        nucleo::numero_segmento(nome).ok_or_else(|| Errore::new_err(nome.to_owned()))
    }
    #[pyfunction]
    fn segmenti_da_unire(nomi: Vec<String>, secondi: u32) -> Vec<String> {
        nucleo::segmenti_da_unire(nomi, secondi)
    }
    #[pyfunction]
    fn segmenti_da_cancellare(nomi: Vec<String>, durata_massima: u32) -> Vec<String> {
        nucleo::segmenti_da_cancellare(nomi, durata_massima)
    }
    #[pyfunction]
    fn testo_lista_concatenazione(percorsi: Vec<String>) -> String {
        nucleo::testo_lista_concatenazione(&percorsi)
    }
    #[pyfunction]
    fn comando_unisci(ffmpeg: &str, lista: &str, uscita: &str) -> Vec<String> {
        nucleo::comando_unisci(ffmpeg, lista, uscita)
    }
    #[pyfunction]
    fn taglio_valido(inizio: f64, fine: f64, durata: f64) -> PyResult<(f64, f64)> {
        nucleo::taglio_valido(inizio, fine, durata).map_err(errore)
    }
    #[pyfunction]
    fn comando_taglio(ffmpeg: &str, ingresso: &str, uscita: &str, inizio: f64, fine: f64) -> Vec<String> {
        nucleo::comando_taglio(ffmpeg, ingresso, uscita, inizio, fine)
    }
    #[pyfunction]
    #[pyo3(signature = (ffmpeg, ingresso, uscita, secondo = 0.0))]
    fn comando_miniatura(ffmpeg: &str, ingresso: &str, uscita: &str, secondo: f64) -> Vec<String> {
        nucleo::comando_miniatura(ffmpeg, ingresso, uscita, secondo)
    }

    #[derive(IntoPyObject)]
    struct Info {
        durata: f64,
        altezza: u32,
        larghezza: u32,
        fps: f64,
        tracce_audio: u32,
    }
    #[pyfunction]
    fn info_dal_testo(testo: Testo) -> Info {
        let i = nucleo::info_dal_testo(testo.unwrap_or_default());
        Info { durata: i.durata, altezza: i.altezza, larghezza: i.larghezza, fps: i.fps, tracce_audio: i.tracce_audio }
    }
    #[pyfunction]
    #[pyo3(signature = (durata, tracce_audio, obiettivo = nucleo::OBIETTIVO_BYTE))]
    fn kbps_disponibili(durata: f64, tracce_audio: u32, obiettivo: u64) -> u32 {
        nucleo::kbps_disponibili(durata, tracce_audio, obiettivo)
    }
    #[pyfunction]
    #[pyo3(signature = (dimensione, durata, altezza, fps, tracce_audio = 1))]
    fn decidi(dimensione: i64, durata: f64, altezza: u32, fps: f64, tracce_audio: u32) -> PyResult<Decisione> {
        let dimensione = dimensione.max(0) as u64;
        nucleo::decidi(dimensione, durata, altezza, fps, tracce_audio).map(Decisione::da).map_err(errore)
    }
    #[pyfunction]
    fn scala_filtro(altezza_sorgente: u32, altezza: u32, fps: u32) -> String {
        nucleo::scala_filtro(altezza_sorgente, altezza, fps)
    }
    #[pyfunction]
    #[pyo3(signature = (ffmpeg, ingresso, uscita, decisione, codificatore, tracce_audio, altezza_sorgente, nullo = "/dev/null", registro = "iyokai_pass"))]
    #[allow(clippy::too_many_arguments)] // gli stessi della versione in Python
    fn comandi_comprimi(
        ffmpeg: &str,
        ingresso: &str,
        uscita: &str,
        decisione: Scelta,
        codificatore: &str,
        tracce_audio: u32,
        altezza_sorgente: u32,
        nullo: &str,
        registro: &str,
    ) -> Vec<Vec<String>> {
        let Scelta { kbps_video: kbps, altezza, fps } = decisione;
        nucleo::comandi_comprimi(&nucleo::Compressione {
            ffmpeg,
            ingresso,
            uscita,
            kbps,
            altezza,
            fps,
            codificatore,
            tracce_audio,
            altezza_sorgente,
            nullo,
            registro,
        })
    }
    #[pyfunction]
    fn prossimo_tentativo(decisione: Scelta, dimensione: u64, tentativo: u32) -> Option<Decisione> {
        let kbps = nucleo::prossimo_tentativo(decisione.kbps_video, dimensione, tentativo)?;
        Some(Decisione::da(nucleo::Decisione::Comprimi { kbps, altezza: decisione.altezza, fps: decisione.fps }))
    }

    #[pyfunction]
    fn nome_cartella_gioco(processo: Testo) -> String {
        nucleo::nome_cartella_gioco(processo.unwrap_or_default())
    }
    #[pyfunction]
    fn _coda_del_nome(titolo: &str) -> String {
        nucleo::coda_del_nome(titolo)
    }
    #[pyfunction]
    fn tipo_video_dai_byte(inizio: &[u8]) -> Option<&'static str> {
        nucleo::tipo_video_dai_byte(inizio)
    }
}

#[pymodule(submodule)]
pub mod clip_galleria {
    use pyo3::prelude::*;

    #[pyfunction]
    fn titolo_valido(testo: crate::conversioni::Testo) -> PyResult<String> {
        iyokai_nucleo::clip::titolo_valido(testo.unwrap_or_default()).map_err(crate::errore)
    }
}

#[pymodule(submodule)]
pub mod clip_editor {
    use pyo3::prelude::*;

    use crate::errore;
    use iyokai_nucleo::{clip::taglio_valido, clip_editor as nucleo};

    #[pyclass(frozen, get_all, eq)]
    #[derive(PartialEq, Clone)]
    struct Selezione {
        inizio: f64,
        fine: f64,
    }
    #[pymethods]
    impl Selezione {
        #[new]
        fn nuova(inizio: f64, fine: f64) -> Self {
            Self { inizio, fine }
        }
    }
    fn selezione((inizio, fine): nucleo::Selezione) -> Selezione {
        Selezione { inizio, fine }
    }
    /// Da qualunque oggetto con `inizio` e `fine`.
    #[derive(FromPyObject)]
    struct Tratto {
        inizio: f64,
        fine: f64,
    }
    fn tratti(v: Vec<Tratto>) -> Vec<nucleo::Selezione> {
        v.into_iter().map(|t| (t.inizio, t.fine)).collect()
    }

    #[pyclass(frozen, get_all, eq)]
    #[derive(PartialEq, Clone)]
    struct Intervallo {
        primo: u32,
        ultimo: u32,
        scarto: f64,
        durata: f64,
    }
    #[pymethods]
    impl Intervallo {
        #[new]
        fn nuovo(primo: u32, ultimo: u32, scarto: f64, durata: f64) -> Self {
            Self { primo, ultimo, scarto, durata }
        }
    }
    #[derive(FromPyObject)]
    struct Pezzo {
        scarto: f64,
        durata: f64,
    }

    #[pyfunction]
    fn selezione_predefinita(segnalibro: f64, durata: f64) -> Selezione {
        selezione(nucleo::selezione_predefinita(segnalibro, durata))
    }
    #[pyfunction]
    fn selezione_valida(inizio: f64, fine: f64, durata: f64) -> PyResult<Selezione> {
        taglio_valido(inizio, fine, durata).map(selezione).map_err(errore)
    }
    #[pyfunction]
    fn selezioni_valide(selezioni: Vec<Tratto>, durata: f64) -> PyResult<Vec<Selezione>> {
        let valide = nucleo::selezioni_valide(&tratti(selezioni), durata).map_err(errore)?;
        Ok(valide.into_iter().map(selezione).collect())
    }
    #[pyfunction]
    fn unisci_sovrapposte(selezioni: Vec<Tratto>) -> Vec<Selezione> {
        nucleo::unisci_sovrapposte(tratti(selezioni)).into_iter().map(selezione).collect()
    }
    #[pyfunction]
    fn intervallo_segmenti(totale: u32, selezione: Tratto, preciso: bool) -> Intervallo {
        let i = nucleo::intervallo_segmenti(totale, (selezione.inizio, selezione.fine), preciso);
        Intervallo { primo: i.primo, ultimo: i.ultimo, scarto: i.scarto, durata: i.durata }
    }
    #[pyfunction]
    fn indici_per_unione(totale: u32, selezioni: Vec<Tratto>) -> Vec<u32> {
        nucleo::indici_per_unione(totale, tratti(selezioni))
    }
    #[pyfunction]
    fn segmento_del_secondo(totale: u32, secondo: f64) -> (u32, f64) {
        nucleo::segmento_del_secondo(totale, secondo)
    }
    #[pyfunction]
    fn passo_miniature(durata: f64) -> u32 {
        nucleo::passo_miniature(durata)
    }
    #[pyfunction]
    fn secondi_delle_miniature(durata: f64) -> Vec<u32> {
        nucleo::secondi_delle_miniature(durata)
    }
    #[pyfunction]
    #[allow(clippy::too_many_arguments)] // gli stessi della versione in Python
    fn comando_taglio_preciso(
        ffmpeg: &str,
        lista: &str,
        uscita: &str,
        intervallo: Pezzo,
        codificatore: &str,
        kbps: u32,
        fps: u32,
        con_audio: bool,
    ) -> Vec<String> {
        let Pezzo { scarto, durata } = intervallo;
        nucleo::comando_taglio_preciso(ffmpeg, lista, uscita, scarto, durata, codificatore, kbps, fps, con_audio)
    }
}
