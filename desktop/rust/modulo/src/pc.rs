//! desktop/rust/modulo/src/pc.rs
//! =============================
//! Processi, registro, finestre e pipe di Windows per la finestra di oggi: solo conversioni. Ciò che chiama Windows c'è solo su Windows.
//! Funzioni coperte: D237, #189

use pyo3::prelude::*;

#[pymodule(submodule)]
pub mod impronta_pc {
    use pyo3::prelude::*;

    #[pyfunction]
    fn _impronta(identificativo: &str) -> String {
        iyokai_nucleo::programmi::impronta(identificativo)
    }
    /// L'identificativo di Windows; se manca, l'indirizzo della scheda di rete.
    #[cfg(windows)]
    #[pyfunction]
    fn _identificativo() -> String {
        super::identificativo().unwrap_or_else(|_| format!("mac:{:012x}", iyokai_windows::programmi::indirizzo_di_rete()))
    }
}

#[pymodule(submodule)]
pub mod tornei_elevazione {
    use pyo3::prelude::*;

    use iyokai_nucleo::programmi as nucleo;

    #[pyfunction]
    fn riga_di_comando(argomenti: Vec<String>) -> String {
        nucleo::riga_di_comando(&argomenti)
    }
    #[pyfunction]
    fn _pid_del_gioco(nome_gioco: &str, processi: Vec<(String, u32)>) -> u32 {
        nucleo::pid_del_gioco(nome_gioco, &processi).unwrap_or(0)
    }
    #[cfg(windows)]
    #[pyfunction]
    fn _amministratore() -> bool {
        iyokai_windows::programmi::amministratore()
    }
    #[cfg(windows)]
    #[pyfunction]
    fn esegui_da_amministratore(py: Python, exe: std::ffi::OsString, riga: &str, visibile: bool) -> bool {
        py.detach(|| iyokai_windows::programmi::esegui_da_amministratore(&exe, riga, visibile))
    }
    #[cfg(windows)]
    #[pyfunction]
    fn _processi() -> Vec<(String, u32)> {
        iyokai_windows::programmi::processi()
    }
}

#[pymodule(submodule)]
pub mod vecchia_installazione {
    use std::path::PathBuf;

    use pyo3::prelude::*;

    use iyokai_nucleo::vecchia_installazione as nucleo;

    #[pyfunction]
    fn e_collegamento(percorso: PathBuf) -> bool {
        nucleo::e_collegamento(&percorso)
    }
    #[pyfunction]
    fn e_la_vecchia_di_iyokai(cartella: PathBuf) -> bool {
        nucleo::e_di_iyokai(&cartella)
    }
    #[pyfunction]
    fn togli_albero(py: Python, cartella: PathBuf) {
        py.detach(|| nucleo::togli_albero(&cartella));
    }
}

#[pymodule(submodule)]
pub mod tasti {
    use pyo3::prelude::*;

    use crate::errore;

    #[pyfunction]
    #[pyo3(signature = (testo, f_da_solo = false))]
    fn analizza_tasto(testo: crate::conversioni::Testo, f_da_solo: bool) -> PyResult<(u32, u32)> {
        iyokai_nucleo::tasti::analizza(testo.unwrap_or_default(), f_da_solo).map_err(errore)
    }
}

#[cfg(windows)]
fn identificativo() -> std::io::Result<String> {
    use iyokai_windows::registro::{Radice, leggi};
    leggi(Radice::Macchina, r"SOFTWARE\Microsoft\Cryptography", "MachineGuid")
}

#[cfg(windows)]
#[pymodule(submodule)]
pub mod registro {
    use pyo3::prelude::*;

    use iyokai_windows::registro::{self as win, Radice};

    const DISINSTALLA: &str = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{6F1B7C52-3A4D-4E8B-9D21-5C0A7E94B3F1}_is1";
    const RUN: &str = r"Software\Microsoft\Windows\CurrentVersion\Run";
    const VALORE: &str = "iYokaiDesktop";

    #[pyclass(frozen)]
    struct Registro;

    #[pymethods]
    impl Registro {
        #[new]
        fn nuovo() -> Self {
            Self
        }
        fn leggi_run(&self) -> Option<String> {
            win::leggi(Radice::Utente, RUN, VALORE).ok()
        }
        fn scrivi_run(&self, valore: &str) -> PyResult<()> {
            Ok(win::scrivi(RUN, VALORE, valore)?)
        }
        fn togli_run(&self) -> PyResult<()> {
            if win::c_e(Radice::Utente, RUN, VALORE) { Ok(win::togli_valore(RUN, VALORE)?) } else { Ok(()) }
        }
        fn togli_disinstallazione(&self) {
            let _ = win::togli_chiave(DISINSTALLA); // se non c'è va bene così
        }
        fn identificativo_pc(&self) -> PyResult<String> {
            Ok(super::identificativo()?)
        }
    }
}

#[cfg(windows)]
#[pymodule(submodule)]
pub mod clip_windows {
    use pyo3::prelude::*;

    use iyokai_windows::finestre::{Finestra, percorso_del_processo};

    #[pyclass(frozen, name = "_Api")]
    struct Api;

    #[pymethods]
    impl Api {
        #[new]
        fn nuovo() -> Self {
            Self
        }
        fn finestra(&self) -> isize {
            Finestra::in_primo_piano().map_or(0, Finestra::numero)
        }
        fn processo_della_finestra(&self, hwnd: isize) -> u32 {
            Finestra::da_numero(hwnd).pid()
        }
        fn a_schermo_intero(&self, hwnd: isize) -> bool {
            Finestra::da_numero(hwnd).a_schermo_intero()
        }
        fn nome_del_processo(&self, pid: u32) -> Option<String> {
            percorso_del_processo(pid)
        }
    }
}

#[cfg(windows)]
#[pymodule(submodule)]
pub mod incolla {
    use pyo3::prelude::*;

    use crate::Errore;
    use iyokai_windows::{finestre::Finestra, incolla as win};

    #[pyclass(frozen)]
    struct ApiWindows;

    #[pymethods]
    impl ApiWindows {
        #[new]
        fn nuovo() -> Self {
            Self
        }
        fn finestre_discord(&self) -> Vec<isize> {
            win::finestre_di_discord().into_iter().map(Finestra::numero).collect()
        }
        fn porta_in_primo_piano(&self, finestra: isize) {
            win::porta_in_primo_piano(Finestra::da_numero(finestra));
        }
        fn in_primo_piano(&self) -> isize {
            Finestra::in_primo_piano().map_or(0, Finestra::numero)
        }
        fn premi_ctrl_v(&self) -> PyResult<()> {
            if win::premi_ctrl_v() { Ok(()) } else { Err(Errore::new_err("discord_non_in_primo_piano")) }
        }
    }
}

#[cfg(windows)]
#[pymodule(submodule)]
pub mod ac_pipe_win {
    use std::io;

    use pyo3::prelude::*;

    use iyokai_windows::pipe::Pipe;

    const SERVIZIO: &str = "iYokaiAC";

    /// La pipe aperta verso il servizio vero.
    #[pyclass]
    struct PipeServizio(Option<Pipe>);

    impl PipeServizio {
        fn aperta(&mut self) -> io::Result<&mut Pipe> {
            self.0.as_mut().ok_or_else(|| io::ErrorKind::NotConnected.into())
        }
    }

    #[pymethods]
    impl PipeServizio {
        fn write(&mut self, py: Python, dati: &[u8]) -> PyResult<usize> {
            let pipe = self.aperta()?;
            py.detach(|| pipe.scrivi(dati))?;
            Ok(dati.len())
        }
        fn read(&mut self, py: Python, massimo: usize) -> PyResult<Vec<u8>> {
            let pipe = self.aperta()?;
            Ok(py.detach(|| pipe.leggi(massimo))?)
        }
        fn close(&mut self) {
            self.0 = None;
        }
    }

    #[pyfunction]
    #[pyo3(signature = (nome, modo = "r+b"))]
    fn apri(py: Python, nome: &str, modo: &str) -> PyResult<PipeServizio> {
        let _ = modo; // sempre lettura e scrittura
        Ok(PipeServizio(Some(py.detach(|| Pipe::apri(nome, SERVIZIO))?)))
    }
    /// Per le prove: dall'altra parte c'è questo stesso programma, non il servizio.
    #[pyfunction]
    fn _apri_da_me(py: Python, nome: &str) -> PyResult<PipeServizio> {
        Ok(PipeServizio(Some(py.detach(|| Pipe::apri_da(nome, || Ok(Some(std::process::id()))))?)))
    }
}
