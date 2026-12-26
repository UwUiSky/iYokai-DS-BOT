//! desktop/rust/modulo/src/regole.rs
//! =================================
//! Impostazioni, avvisi, stato personalizzato e regole del programma per la finestra di oggi: solo conversioni.
//! Funzioni coperte: D237, #189

use pyo3::prelude::*;

#[pymodule(submodule)]
pub mod impostazioni {
    use pyo3::prelude::*;
    use pyo3::types::PyDict;
    use serde_json::Map;

    use crate::conversioni::{Testo, json, python, testo};
    use crate::errore;
    use iyokai_nucleo::impostazioni as nucleo;

    #[pyfunction]
    fn indirizzo_valido(url: Testo) -> PyResult<String> {
        nucleo::indirizzo_valido(url.unwrap_or_default()).map_err(errore)
    }
    #[pyfunction]
    fn pulisci_clip<'py>(salvate: &Bound<'py, PyDict>) -> PyResult<Bound<'py, PyAny>> {
        // Una voce che non si legge vale come mancante: torna predefinita.
        let voci: Map<_, _> = salvate.iter().filter_map(|(k, v)| Some((testo(&k)?, json(&v).ok()?))).collect();
        python(salvate.py(), &nucleo::pulisci_clip(&voci).into())
    }
}

#[pymodule(submodule)]
pub mod notifiche {
    use pyo3::prelude::*;
    use pyo3::types::PyDict;

    use crate::conversioni::{Testo, testo};
    use iyokai_nucleo::notifiche as nucleo;

    #[pyfunction]
    fn link_valido(link: Testo<'_>) -> Option<&str> {
        link.filter(|l| nucleo::link_valido(l))
    }
    #[pyfunction]
    fn canale_dall_avviso(evento: &Bound<PyDict>) -> PyResult<Option<(&'static str, String)>> {
        let campo = |nome: &str| PyResult::Ok(evento.get_item(nome)?.and_then(|v| testo(&v)).unwrap_or_default());
        Ok(if campo("tipo")? == "streamer" { nucleo::canale(&campo("testo")?) } else { None })
    }
}

#[pymodule(submodule)]
pub mod presenza {
    use pyo3::prelude::*;

    use crate::Errore;
    use crate::conversioni::{json, python};

    /// Il rifiuto è `codice` oppure `codice:campo`.
    #[pyfunction]
    fn _costruisci<'py>(attivita: &Bound<'py, PyAny>, adesso: i64) -> PyResult<Bound<'py, PyAny>> {
        match iyokai_nucleo::presenza::costruisci(&json(attivita)?, adesso) {
            Ok(v) => python(attivita.py(), &v),
            Err((codice, "")) => Err(Errore::new_err(codice)),
            Err((codice, campo)) => Err(Errore::new_err(format!("{codice}:{campo}"))),
        }
    }
}

#[pymodule(submodule)]
pub mod libreria {
    use pyo3::prelude::*;

    use crate::conversioni::{Testo, json, python, testo};
    use crate::{Errore, errore};
    use iyokai_nucleo::libreria as nucleo;

    #[pyfunction]
    fn nuovo_codice_dispositivo() -> PyResult<String> {
        nucleo::nuovo_codice_dispositivo().ok_or_else(|| Errore::new_err("caso"))
    }
    #[pyfunction]
    fn impronta(codice: &str) -> String {
        nucleo::impronta(codice)
    }
    #[pyfunction]
    #[pyo3(signature = (testo))]
    fn nome_valido(testo: Testo) -> PyResult<String> {
        nucleo::nome_valido(testo.unwrap_or_default()).map_err(errore)
    }

    #[pyfunction]
    fn pagina_del_pannello(base: Testo, url: Testo) -> PyResult<String> {
        nucleo::pagina_del_pannello(base.unwrap_or_default(), url.unwrap_or_default()).map_err(errore)
    }
    #[pyfunction]
    fn origine_del_pannello(base: Testo) -> String {
        nucleo::origine_del_pannello(base.unwrap_or_default())
    }
    #[pyfunction]
    fn navigazione_consentita(base: Testo, url: &Bound<PyAny>) -> bool {
        testo(url).is_some_and(|u| nucleo::navigazione_consentita(base.unwrap_or_default(), &u))
    }
    #[pyfunction]
    fn link_esterno_valido(link: &Bound<PyAny>) -> Option<String> {
        testo(link).filter(|l| nucleo::link_esterno_valido(l))
    }
    #[pyfunction]
    fn link_piattaforma_valido(link: &Bound<PyAny>) -> Option<String> {
        testo(link).filter(|l| nucleo::link_piattaforma_valido(l))
    }
    #[pyfunction]
    fn url_wiki(base: &str, percorso: &str) -> PyResult<Option<String>> {
        nucleo::url_wiki(base, percorso).map_err(errore)
    }
    #[pyfunction]
    fn url_griglia(base: &str, canali: Vec<(String, String)>) -> PyResult<String> {
        nucleo::url_griglia(base, &canali).map_err(errore)
    }
    #[pyfunction]
    fn _minuti_in_onda(iniziata: &str, ora: i64) -> Option<i64> {
        nucleo::minuti_in_onda(iniziata, ora)
    }

    /// Il rifiuto è `codice:opzione`.
    #[pyfunction]
    fn testo_del_comando(scheda: &Bound<PyAny>, valori: &Bound<PyAny>) -> PyResult<(String, Vec<String>)> {
        nucleo::testo_del_comando(&json(scheda)?, &json(valori)?)
            .map_err(|(codice, opzione)| Errore::new_err(format!("{codice}:{opzione}")))
    }
    #[pyfunction]
    #[pyo3(signature = (famiglie, testo = "", solo_utilizzabili = true, preferiti = Vec::new(), solo_preferiti = false))]
    fn cerca_comandi<'py>(
        famiglie: &Bound<'py, PyAny>,
        testo: &str,
        solo_utilizzabili: bool,
        preferiti: Vec<String>,
        solo_preferiti: bool,
    ) -> PyResult<Bound<'py, PyAny>> {
        let preferiti = solo_preferiti.then_some(preferiti.as_slice());
        let famiglie_json = json(famiglie)?;
        let trovate =
            nucleo::cerca_comandi(famiglie_json.as_array().map_or(&[], Vec::as_slice), testo, solo_utilizzabili, preferiti);
        python(famiglie.py(), &trovate.into())
    }
}
