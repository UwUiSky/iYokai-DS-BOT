//! desktop/rust/modulo/src/lib.rs
//! ==============================
//! Il modulo Python `iyokai_nativo`: dà la logica in Rust alla finestra di oggi, un sottomodulo per ogni file Python. Qui solo
//! conversioni; `iyokai_desktop/nativo.py` mette queste funzioni al posto di quelle in Python.
//! Funzioni coperte: D237, #189
#![forbid(unsafe_code)]

mod clip;
mod conversioni;
mod pc;
mod regole;
mod tornei;

use pyo3::create_exception;
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

create_exception!(iyokai_nativo, Errore, PyValueError, "Un rifiuto: l'argomento è il codice.");

fn errore(e: iyokai_nucleo::Errore) -> PyErr {
    Errore::new_err(e.0)
}

#[pymodule]
mod iyokai_nativo {
    use pyo3::prelude::*;

    #[pymodule_export]
    use super::Errore;
    #[pymodule_export]
    use super::clip::{clip, clip_editor, clip_galleria};
    #[cfg(windows)]
    #[pymodule_export]
    use super::pc::{ac_pipe_win, clip_windows, incolla, registro};
    #[pymodule_export]
    use super::pc::{impronta_pc, tasti, tornei_elevazione, vecchia_installazione};
    #[pymodule_export]
    use super::regole::{impostazioni, libreria, notifiche, presenza};
    #[pymodule_export]
    use super::tornei::{tornei, tornei_pacchetto, tornei_punteggio, tornei_sessione};

    #[pymodule]
    mod cartella_sicura {
        use pyo3::prelude::*;

        use crate::conversioni::testo;
        use crate::errore;
        use iyokai_nucleo::cartella_sicura as nucleo;

        #[pyfunction]
        fn sddl_sicuro(sddl: &Bound<PyAny>) -> bool {
            testo(sddl).is_some_and(|s| nucleo::sddl_sicuro(&s))
        }
        #[pyfunction]
        fn sddl_non_scrivibile_dagli_utenti(sddl: &Bound<PyAny>) -> bool {
            testo(sddl).is_some_and(|s| nucleo::sddl_non_scrivibile_dagli_utenti(&s))
        }
        #[pyfunction]
        fn sddl_rapporti(sid_utente: &Bound<PyAny>) -> PyResult<String> {
            nucleo::sddl_rapporti(&testo(sid_utente).unwrap_or_default()).map_err(errore)
        }
        #[pyfunction]
        fn sddl_rapporti_sicuro(sddl: &Bound<PyAny>, sid_utente: &Bound<PyAny>) -> bool {
            testo(sddl).zip(testo(sid_utente)).is_some_and(|(s, sid)| nucleo::sddl_rapporti_sicuro(&s, &sid))
        }

        #[cfg(windows)]
        mod api {
            use std::fs::File;
            use std::io;
            use std::os::windows::io::IntoRawHandle;
            use std::path::PathBuf;

            use pyo3::prelude::*;

            use crate::Errore;
            use iyokai_windows::cartelle as win;

            #[pyclass(frozen)]
            pub struct ApiWindows;

            fn non_sicura(_: io::Error) -> PyErr {
                Errore::new_err("cartella_non_sicura")
            }

            /// Lo stesso file, aperto, come file di Python.
            fn per_python<'py>(py: Python<'py>, f: File) -> PyResult<Bound<'py, PyAny>> {
                let (os, crt) = (py.import("os")?, py.import("msvcrt")?);
                let segni = os.getattr("O_RDONLY")?.bitor(os.getattr("O_BINARY")?)?;
                let numero = crt.call_method1("open_osfhandle", (f.into_raw_handle() as isize, segni))?;
                os.call_method1("fdopen", (numero, "rb"))
            }

            #[pymethods]
            impl ApiWindows {
                #[new]
                fn nuovo() -> Self {
                    Self
                }
                fn programdata(&self) -> PyResult<PathBuf> {
                    win::programdata().map_err(non_sicura)
                }
                fn programmi(&self) -> Vec<PathBuf> {
                    win::programmi()
                }
                fn system32(&self) -> PyResult<PathBuf> {
                    win::system32().map_err(non_sicura)
                }
                fn sid_processo(&self) -> PyResult<String> {
                    win::sid_processo().map_err(non_sicura)
                }
                fn sid_interattivo(&self) -> PyResult<String> {
                    win::sid_interattivo().map_err(non_sicura)
                }
                fn crea(&self, percorso: PathBuf, sddl: &str) -> PyResult<()> {
                    let altro = |e: io::Error| if e.kind() == io::ErrorKind::AlreadyExists { e.into() } else { non_sicura(e) };
                    win::crea(&percorso, sddl).map_err(altro)
                }
                fn leggi_sddl(&self, percorso: PathBuf) -> PyResult<String> {
                    win::leggi_sddl(&percorso).map_err(non_sicura)
                }
                fn leggi_file(&self, py: Python, percorso: PathBuf, tetto: u64) -> PyResult<Vec<u8>> {
                    Ok(py.detach(|| win::leggi_file(&percorso, tetto))?)
                }
                fn apri_file<'py>(&self, py: Python<'py>, percorso: PathBuf) -> PyResult<Bound<'py, PyAny>> {
                    per_python(py, win::apri_file(&percorso)?)
                }
                fn apri_bloccato<'py>(&self, py: Python<'py>, percorso: PathBuf) -> PyResult<Bound<'py, PyAny>> {
                    per_python(py, win::apri_bloccato(&percorso)?)
                }
            }
        }
        #[cfg(windows)]
        #[pymodule_export]
        use api::ApiWindows;
    }

    #[pymodule]
    mod aggiornamenti {
        use std::path::PathBuf;

        use pyo3::prelude::*;

        use crate::conversioni::{json, testo};
        use crate::errore;
        use iyokai_nucleo::aggiornamenti as nucleo;

        #[pyfunction]
        fn canonico(dati: &Bound<PyAny>) -> PyResult<Vec<u8>> {
            nucleo::canonico(&json(dati)?).map_err(errore)
        }
        #[pyfunction]
        fn build_dei_file(installati: &Bound<PyAny>) -> PyResult<String> {
            nucleo::build_dei_file(&json(installati)?).map_err(errore)
        }
        #[pyfunction]
        #[pyo3(name = "versione_tupla")]
        fn versione(testo_: &Bound<PyAny>) -> Option<(u32, u32, u32)> {
            nucleo::versione(&testo(testo_)?)
        }
        #[pyfunction]
        fn verifica_firma(dati: &Bound<PyAny>, firma_b64: &Bound<PyAny>, chiave_b64: &Bound<PyAny>) -> bool {
            let prova = || Some(nucleo::verifica_firma(&json(dati).ok()?, &testo(firma_b64)?, &testo(chiave_b64)?));
            prova().unwrap_or(false)
        }
        #[pyfunction]
        fn _controlla_manifesto(manifesto: &Bound<PyAny>, firma: &Bound<PyAny>, canale: &str, chiave: &str) -> PyResult<()> {
            nucleo::controlla_manifesto(&json(manifesto).unwrap_or_default(), testo(firma).as_deref(), canale, chiave)
                .map_err(errore)
        }
        #[pyfunction]
        fn _giudica(
            m: &Bound<PyAny>,
            corrente: &str,
            lingua: &str,
            ultima: u64,
            reinstalla: bool,
        ) -> PyResult<(&'static str, String)> {
            let g = nucleo::valuta(&json(m)?, corrente, lingua, ultima, reinstalla).map_err(errore)?;
            Ok((g.stato, g.note))
        }
        #[pyfunction]
        fn sha256_file(py: Python, percorso: PathBuf) -> PyResult<String> {
            Ok(py.detach(|| nucleo::sha256_file(&percorso))?)
        }
        #[cfg(windows)]
        #[pyfunction]
        fn firma_authenticode_valida(py: Python, percorso: PathBuf) -> bool {
            py.detach(|| iyokai_windows::firma::valida(&percorso))
        }
    }

    #[pymodule]
    mod integrita {
        use std::path::PathBuf;

        use pyo3::prelude::*;

        use crate::errore;
        use iyokai_nucleo::integrita as nucleo;

        #[pyfunction]
        fn _percorso_sicuro(rel: &str) -> bool {
            nucleo::percorso_sicuro(rel)
        }
        #[pyfunction]
        fn _controlla_file(py: Python, cartella: PathBuf, chiave: &str, versione: &str) -> PyResult<(String, Vec<String>)> {
            let esito = py.detach(|| nucleo::controlla(&cartella, chiave, versione)).map_err(errore)?;
            Ok((esito.build, esito.problemi))
        }
        #[pyfunction]
        fn _copia_ffmpeg(py: Python, cartella: PathBuf, destinazione: PathBuf, chiave: &str) -> PyResult<String> {
            py.detach(|| nucleo::copia_ffmpeg(&cartella, &destinazione, chiave)).map_err(errore)
        }
    }

    #[pymodule]
    mod ac_input {
        use pyo3::exceptions::PyValueError;
        use pyo3::prelude::*;
        use pyo3::types::PyDict;

        use iyokai_nucleo::ac_input as nucleo;

        #[pyfunction]
        #[pyo3(signature = (dati, h = 2_166_136_261))]
        fn fnv(dati: &[u8], h: u32) -> u32 {
            nucleo::fnv(dati, h)
        }
        #[pyfunction]
        fn vid_pid_id(nome: &str) -> (u32, u32, u32) {
            nucleo::vid_pid_id(nome)
        }

        #[pyclass]
        #[derive(Default)]
        struct Movimento(nucleo::Movimento);
        #[pymethods]
        impl Movimento {
            #[new]
            fn nuovo() -> Self {
                Self::default()
            }
            #[pyo3(signature = (us, dx = 0, dy = 0))]
            fn aggiungi(&mut self, us: u64, dx: i32, dy: i32) {
                self.0.aggiungi(us, dx, dy)
            }
            fn chiudi(&mut self) {
                self.0.chiudi();
            }
            fn stat<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
                let (d, s) = (PyDict::new(py), self.0.statistiche());
                for (nome, v) in [
                    ("rapporti", s.rapporti),
                    ("intervalli", s.intervalli),
                    ("media_us", s.media_us),
                    ("cv_x1000", s.cv_x1000),
                    ("min_us", s.min_us),
                    ("tratti", s.tratti),
                    ("lineari", s.lineari),
                    ("acc_costante", s.acc_costante),
                    ("scatti", s.scatti),
                    ("inversioni", s.inversioni),
                    ("uguali", s.uguali),
                    ("movimenti", s.movimenti),
                ] {
                    d.set_item(nome, v)?
                }
                Ok(d)
            }
        }

        #[pyfunction]
        #[pyo3(signature = (durata_ms, dispositivi, scartati = 0))]
        fn impacchetta(durata_ms: i64, dispositivi: Vec<Bound<PyDict>>, scartati: u32) -> PyResult<Vec<u8>> {
            let forma = || PyValueError::new_err("forma");
            if dispositivi.len() > 8 {
                return Err(forma());
            }
            let legge = |d: &Bound<PyDict>| -> PyResult<nucleo::Dispositivo> {
                let n = |nome: &str| d.as_any().get_item(nome)?.extract::<u32>();
                let s = nucleo::Statistiche {
                    rapporti: n("rapporti")?,
                    intervalli: n("intervalli")?,
                    media_us: n("media_us")?,
                    cv_x1000: n("cv_x1000")?,
                    min_us: n("min_us")?,
                    tratti: n("tratti")?,
                    lineari: n("lineari")?,
                    acc_costante: n("acc_costante")?,
                    scatti: n("scatti")?,
                    inversioni: n("inversioni")?,
                    uguali: n("uguali")?,
                    movimenti: n("movimenti")?,
                };
                Ok(nucleo::Dispositivo { vid: n("vid")?, pid: n("pid")?, id: n("id")?, tipo: n("tipo")?, s })
            };
            let dispositivi = dispositivi.iter().map(legge).collect::<PyResult<Vec<_>>>()?;
            nucleo::impacchetta(durata_ms.try_into().unwrap_or(0), &dispositivi, scartati).ok_or_else(forma)
        }
        #[cfg(windows)]
        #[pyfunction]
        #[pyo3(signature = (durata_ms = nucleo::DURATA_MS.into()))]
        fn raccogli(py: Python, durata_ms: i64) -> PyResult<Vec<u8>> {
            let durata = durata_ms.try_into().ok().filter(|d| (1..=nucleo::DURATA_MAX_MS).contains(d));
            Ok(py.detach(|| iyokai_windows::input::raccogli(durata.unwrap_or(nucleo::DURATA_MS)))?)
        }
    }

    #[pymodule]
    mod ac_schermi {
        use pyo3::prelude::*;

        use iyokai_nucleo::ac_schermi as nucleo;

        #[pyfunction]
        fn modello_da_id(ident: &str) -> Option<String> {
            nucleo::modello_da_id(ident)
        }
        #[pyfunction]
        fn voce(ident: &str, capacita: Option<&[u8]>, controllore: Option<u32>) -> Option<(String, u32, u32)> {
            nucleo::voce(ident, capacita, controllore).map(|v| (v.0, v.1, v.2))
        }
        #[pyfunction]
        fn impacchetta(voci: Vec<(String, u32, u32)>) -> Vec<u8> {
            nucleo::impacchetta(&voci.into_iter().map(|v| nucleo::Voce(v.0, v.1, v.2)).collect::<Vec<_>>())
        }
        #[cfg(windows)]
        #[pyfunction]
        fn collegati<'py>(py: Python<'py>) -> PyResult<Bound<'py, pyo3::types::PyTuple>> {
            pyo3::types::PyTuple::new(py, iyokai_windows::schermi::collegati())
        }
        #[cfg(windows)]
        #[pyfunction]
        fn raccogli(py: Python) -> Vec<u8> {
            py.detach(iyokai_windows::schermi::raccogli)
        }
    }

    #[pymodule]
    mod ac_overlay {
        use std::path::PathBuf;

        use pyo3::prelude::*;
        use pyo3::types::PyDict;

        use crate::conversioni::{campo_intero, campo_testo, intero};
        use crate::{Errore, errore};
        use iyokai_nucleo::ac_overlay as nucleo;

        #[derive(FromPyObject, IntoPyObject)]
        #[pyo3(from_item_all)]
        struct Programma {
            nome: String,
            exe: Vec<String>,
            cartelle: Vec<String>,
        }
        fn programmi(v: Vec<Programma>) -> Vec<nucleo::Programma> {
            v.into_iter().map(|p| nucleo::Programma { nome: p.nome, exe: p.exe, cartelle: p.cartelle }).collect()
        }
        #[derive(IntoPyObject)]
        struct Voce {
            chiave: String,
            valore: String,
            tipo: i32,
        }
        fn voci(v: Vec<nucleo::Voce>) -> Vec<Voce> {
            v.into_iter().map(|v| Voce { chiave: v.chiave, valore: v.valore, tipo: v.tipo }).collect()
        }

        #[pyfunction]
        fn carica_dati(testo: &str) -> Vec<Programma> {
            let da = |p: nucleo::Programma| Programma { nome: p.nome, exe: p.exe, cartelle: p.cartelle };
            nucleo::carica_dati(testo).into_iter().map(da).collect()
        }
        #[pyfunction]
        fn programma_noto(noti: Vec<Programma>, exe: &str) -> i64 {
            nucleo::programma_noto(&programmi(noti), exe).map_or(-1, |i| i as i64)
        }
        #[pyfunction]
        fn copertura(a: [i32; 4], b: [i32; 4]) -> u32 {
            nucleo::copertura(a, b)
        }
        #[pyfunction]
        fn esito_cattura(riuscita: bool, campioni: u32, non_neri: u32) -> i32 {
            nucleo::esito_cattura(riuscita, campioni, non_neri)
        }
        #[pyfunction]
        fn flag_finestra(affinita: u32, copre: u32, stile_ex: i64, noto: bool) -> u32 {
            nucleo::flag_finestra(affinita, copre, stile_ex, noto)
        }
        #[pyfunction]
        fn interessa(flags: u32) -> bool {
            nucleo::interessa(flags)
        }
        #[pyfunction]
        fn impostazioni_overlay(testo: &str) -> (Vec<Voce>, u32) {
            let (tenute, scartate) = nucleo::impostazioni_overlay(testo);
            (voci(tenute), scartate)
        }
        #[pyfunction]
        #[pyo3(signature = (noti, roaming = None))]
        fn leggi_impostazioni(noti: Vec<Programma>, roaming: Option<PathBuf>) -> (Vec<Voce>, bool, i64) {
            let roaming =
                roaming.or_else(|| std::env::var_os("APPDATA").map(PathBuf::from)).filter(|r| !r.as_os_str().is_empty());
            match roaming.and_then(|r| nucleo::leggi_impostazioni(&programmi(noti), &r)) {
                Some((tenute, i)) => (voci(tenute), true, i as i64),
                None => (Vec::new(), false, -1),
            }
        }

        #[pyfunction]
        #[pyo3(signature = (gioco_visto, finestre, impostazioni = None, impostazioni_lette = false, programma = None, scartate = None))]
        fn impacchetta(
            gioco_visto: bool,
            finestre: Option<Vec<Bound<PyDict>>>,
            impostazioni: Option<Vec<Bound<PyDict>>>,
            impostazioni_lette: bool,
            programma: Option<&Bound<PyAny>>,
            scartate: Option<&Bound<PyAny>>,
        ) -> PyResult<Vec<u8>> {
            let finestra = |f: &Bound<PyDict>| -> PyResult<nucleo::Finestra> {
                Ok(nucleo::Finestra {
                    hwnd: campo_intero(f, "hwnd", Some(0))?,
                    pid: campo_intero(f, "pid", Some(0))?,
                    flags: campo_intero(f, "flags", Some(0))?,
                    affinita: campo_intero(f, "affinita", Some(0))?,
                    copre: campo_intero(f, "copre", Some(0))?,
                    cattura: campo_intero(f, "cattura", Some(-1))?,
                    exe: campo_testo(f, "exe", Some(""))?,
                    classe: campo_testo(f, "classe", Some(""))?,
                })
            };
            let voce = |v: &Bound<PyDict>| -> PyResult<nucleo::Voce> {
                let (chiave, valore) = (campo_testo(v, "chiave", None)?, campo_testo(v, "valore", None)?);
                Ok(nucleo::Voce { chiave, valore, tipo: campo_intero(v, "tipo", None)? })
            };
            // Quelle oltre i tetti contano soltanto: non si guardano.
            let (finestre, impostazioni) = (finestre.unwrap_or_default(), impostazioni.unwrap_or_default());
            let mut lette: Vec<_> = finestre.iter().take(64).map(finestra).collect::<PyResult<_>>()?;
            lette.resize_with(finestre.len(), Default::default);
            let mut tenute: Vec<_> = impostazioni.iter().take(8).map(voce).collect::<PyResult<_>>()?;
            tenute.resize_with(impostazioni.len(), || nucleo::Voce { chiave: String::new(), valore: String::new(), tipo: 0 });
            let numero = |v: Option<&Bound<PyAny>>| v.map(intero::<i64>).transpose();
            nucleo::impacchetta(&nucleo::Inventario {
                gioco_visto,
                finestre: &lette,
                voci: &tenute,
                lette: impostazioni_lette,
                programma: numero(programma)?.unwrap_or(-1).try_into().map_err(|_| Errore::new_err("numero"))?,
                scartate: numero(scartate)?.unwrap_or(0).try_into().map_err(|_| Errore::new_err("numero"))?,
            })
            .map_err(errore)
        }
        #[cfg(windows)]
        #[pyfunction]
        fn _giro(py: Python, pid_gioco: u32, cattura: bool, dati: &str) -> PyResult<Vec<u8>> {
            let giro = || iyokai_windows::overlay::inventario(pid_gioco, cattura, &nucleo::carica_dati(dati));
            py.detach(giro).map_err(errore)
        }
    }
}
