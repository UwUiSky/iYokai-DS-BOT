//! desktop/rust/modulo/src/tornei.rs
//! =================================
//! I tornei per la finestra di oggi: risposte del servizio, pacchetto dell'AC, punteggio, registrazione cifrata. Solo conversioni.
//! Funzioni coperte: D237, #189

use pyo3::prelude::*;

#[pymodule(submodule)]
pub mod tornei {
    use pyo3::prelude::*;
    use serde_json::Value;

    use crate::conversioni::{json, python, testo};
    use crate::errore;
    use iyokai_nucleo::{Errore, tornei as nucleo};

    type Oggetto<'py> = Bound<'py, PyAny>;

    /// Ciò che non è JSON non è una risposta del servizio.
    fn risposta(o: &Oggetto) -> PyResult<Value> {
        json(o).map_err(|_| errore(Errore("risposta_non_valida")))
    }

    #[pyfunction]
    #[pyo3(name = "epoca")]
    fn epoca_(testo_: &Oggetto) -> PyResult<f64> {
        nucleo::epoca(&testo(testo_).unwrap_or_default()).map_err(errore)
    }
    #[pyfunction]
    fn dichiarazione_valida<'py>(grezza: &Oggetto<'py>) -> PyResult<Oggetto<'py>> {
        python(grezza.py(), &nucleo::dichiarazione_valida(&risposta(grezza)?).map_err(errore)?)
    }
    #[pyfunction]
    fn torneo_valido<'py>(grezzo: &Oggetto<'py>) -> PyResult<Oggetto<'py>> {
        python(grezzo.py(), &nucleo::torneo_valido(&risposta(grezzo)?).map_err(errore)?)
    }
    #[pyfunction]
    fn flusso_valido<'py>(dati: &Oggetto<'py>) -> PyResult<(Oggetto<'py>, Oggetto<'py>, Option<f64>)> {
        let (esclusi, chiusi, ora) = nucleo::flusso_valido(&risposta(dati)?).map_err(errore)?;
        Ok((python(dati.py(), &esclusi)?, python(dati.py(), &chiusi)?, ora))
    }
}

#[pymodule(submodule)]
pub mod tornei_pacchetto {
    use pyo3::prelude::*;

    use crate::conversioni::{Testo, json};
    use crate::errore;
    use iyokai_nucleo::tornei_pacchetto as nucleo;

    #[pyfunction]
    fn _controlla_pacchetto(risposta: &Bound<PyAny>, torneo: u64, chiave: &str) -> PyResult<()> {
        nucleo::controlla(&json(risposta).unwrap_or_default(), torneo, chiave).map_err(errore)
    }
    #[pyfunction]
    fn _desktop_installato(exe: Testo, programmi: &str) -> PyResult<String> {
        nucleo::desktop_installato(exe.unwrap_or_default(), programmi).map_err(errore)
    }
}

#[pymodule(submodule)]
pub mod tornei_punteggio {
    use pyo3::prelude::*;

    use crate::conversioni::{json, python};
    use crate::errore;
    use iyokai_nucleo::{Errore, tornei_punteggio as nucleo};

    #[pyfunction]
    fn testo_configurazione_gsi(porta: std::num::NonZeroU16, token: &str) -> String {
        nucleo::testo_configurazione_gsi(porta, token)
    }
    #[pyfunction]
    fn estrai_cs2<'py>(dati: &Bound<'py, PyAny>) -> PyResult<Option<Bound<'py, PyAny>>> {
        nucleo::estrai_cs2(&json(dati).unwrap_or_default()).map(|v| python(dati.py(), &v)).transpose()
    }
    #[pyfunction]
    fn punteggio_valido(mio: &Bound<PyAny>, avversario: &Bound<PyAny>) -> PyResult<(i64, i64)> {
        let punti = |v| json(v).ok().and_then(|v| nucleo::punti(&v));
        punti(mio).zip(punti(avversario)).ok_or_else(|| errore(Errore("punteggio_non_valido")))
    }
}

#[pymodule(submodule)]
pub mod tornei_sessione {
    use std::path::PathBuf;

    use pyo3::prelude::*;

    use crate::errore;
    use iyokai_nucleo::{Errore, tornei_sessione as nucleo};

    #[pyfunction]
    fn catena_successiva(precedente: &str, numero: u32, sha256: &str) -> PyResult<String> {
        nucleo::catena_successiva(precedente, numero, sha256).ok_or_else(|| errore(Errore("catena_non_valida")))
    }
    #[pyfunction]
    fn firma_catena(chiave: &[u8], sessione_id: u64, numero: u32, catena: &str) -> String {
        nucleo::firma_catena(chiave, sessione_id, numero, catena)
    }
    #[pyfunction]
    fn cifra_file(
        py: Python,
        chiave: &[u8],
        sessione_id: u64,
        numero: u32,
        origine: PathBuf,
        destinazione: PathBuf,
    ) -> PyResult<u64> {
        py.detach(|| nucleo::cifra_file(chiave, sessione_id, numero, &origine, &destinazione)).map_err(|g| match g {
            nucleo::Guasto::Rifiuto(e) => errore(e),
            nucleo::Guasto::Disco(e) => e.into(),
        })
    }
    #[pyfunction]
    fn decifra_bytes(chiave: &[u8], sessione_id: u64, numero: u32, dati: &[u8]) -> PyResult<Vec<u8>> {
        nucleo::decifra_bytes(chiave, sessione_id, numero, dati).map_err(errore)
    }
}
