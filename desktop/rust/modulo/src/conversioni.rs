//! desktop/rust/modulo/src/conversioni.rs
//! ======================================
//! Da oggetti Python a tipi Rust: JSON, testi e numeri. Un tipo sbagliato è un rifiuto con il suo codice, mai un valore inventato.
//! Funzioni coperte: D237, #189

use pyo3::prelude::*;
use pyo3::types::{PyBool, PyDict, PyFloat, PyInt, PyList, PyString, PyTuple};
use serde_json::{Map, Value};

use crate::Errore;

const PROFONDITA_MAX: u32 = 64;

/// Il testo, o `None` se non è un testo valido.
pub fn testo(o: &Bound<PyAny>) -> Option<String> {
    o.cast::<PyString>().ok()?.to_str().ok().map(Into::into)
}

pub fn json(o: &Bound<PyAny>) -> PyResult<Value> {
    valore(o, 0)
}

fn valore(o: &Bound<PyAny>, profondita: u32) -> PyResult<Value> {
    let storto = || Errore::new_err("tipo");
    if profondita > PROFONDITA_MAX {
        return Err(Errore::new_err("troppo_profondo"));
    }
    if o.is_none() {
        Ok(Value::Null)
    } else if let Ok(b) = o.cast::<PyBool>() {
        Ok(b.is_true().into())
    } else if o.is_instance_of::<PyInt>() {
        o.extract::<i64>()
            .map(Value::from)
            .or_else(|_| o.extract::<u64>().map(Value::from))
            .map_err(|_| Errore::new_err("numero"))
    } else if o.is_instance_of::<PyFloat>() {
        Ok(o.extract::<f64>()?.into())
    } else if o.is_instance_of::<PyString>() {
        testo(o).map(Value::from).ok_or_else(storto)
    } else if let Ok(l) = o.cast::<PyList>() {
        l.iter().map(|v| valore(&v, profondita + 1)).collect()
    } else if let Ok(t) = o.cast::<PyTuple>() {
        t.iter().map(|v| valore(&v, profondita + 1)).collect()
    } else if let Ok(d) = o.cast::<PyDict>() {
        let mut m = Map::new();
        for (k, v) in d {
            m.insert(testo(&k).ok_or_else(storto)?, valore(&v, profondita + 1)?);
        }
        Ok(m.into())
    } else {
        Err(storto())
    }
}

/// Un numero intero vero: `True` non è 1.
pub fn intero<'py, T: TryFrom<i128>>(o: &Bound<'py, PyAny>) -> PyResult<T> {
    let no = || Errore::new_err("numero");
    if o.is_instance_of::<PyBool>() || !o.is_instance_of::<PyInt>() {
        return Err(no());
    }
    let n = o.extract::<i64>().map(i128::from).or_else(|_| o.extract::<u64>().map(i128::from)).map_err(|_| no())?;
    n.try_into().map_err(|_| no())
}

pub fn campo_intero<T: TryFrom<i128>>(d: &Bound<PyDict>, nome: &str, se_manca: Option<T>) -> PyResult<T> {
    match d.get_item(nome)? {
        Some(v) => intero(&v),
        None => se_manca.ok_or_else(|| Errore::new_err("numero")),
    }
}

pub fn campo_testo(d: &Bound<PyDict>, nome: &str, se_manca: Option<&str>) -> PyResult<String> {
    match d.get_item(nome)? {
        Some(v) => testo(&v).ok_or_else(|| Errore::new_err("testo")),
        None => se_manca.map(Into::into).ok_or_else(|| Errore::new_err("testo")),
    }
}

/// Da JSON a oggetti Python.
pub fn python<'py>(py: Python<'py>, v: &Value) -> PyResult<Bound<'py, PyAny>> {
    Ok(match v {
        Value::Null => py.None().into_bound(py),
        Value::Bool(b) => PyBool::new(py, *b).to_owned().into_any(),
        Value::Number(n) => match (n.as_i64(), n.as_u64()) {
            (Some(n), _) => n.into_pyobject(py)?.into_any(),
            (_, Some(n)) => n.into_pyobject(py)?.into_any(),
            _ => n.as_f64().unwrap_or_default().into_pyobject(py)?.into_any(),
        },
        Value::String(s) => PyString::new(py, s).into_any(),
        Value::Array(a) => PyList::new(py, a.iter().map(|v| python(py, v)).collect::<PyResult<Vec<_>>>()?)?.into_any(),
        Value::Object(o) => {
            let d = PyDict::new(py);
            for (k, v) in o {
                d.set_item(k, python(py, v)?)?
            }
            d.into_any()
        }
    })
}

/// Un testo facoltativo: `None` vale vuoto, un altro tipo è un errore di chi chiama.
pub type Testo<'a> = Option<&'a str>;
