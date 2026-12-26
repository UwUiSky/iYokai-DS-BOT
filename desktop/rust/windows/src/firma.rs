//! desktop/rust/windows/src/firma.rs
//! =================================
//! La firma Authenticode di un file, chiesta direttamente a Windows (niente PowerShell).
//! Funzioni coperte: #189

use std::path::Path;
use std::ptr::null_mut;

use windows_sys::Win32::Security::WinTrust::{
    WINTRUST_ACTION_GENERIC_VERIFY_V2, WINTRUST_DATA, WINTRUST_DATA_0, WINTRUST_FILE_INFO, WTD_CHOICE_FILE,
    WTD_REVOCATION_CHECK_NONE, WTD_REVOKE_NONE, WTD_STATEACTION_CLOSE, WTD_STATEACTION_VERIFY, WTD_UI_NONE, WinVerifyTrust,
};

use crate::largo;

/// La firma dentro il file c'è, è integra e viene da un'autorità di cui questo Windows si fida.
pub fn valida(percorso: &Path) -> bool {
    let (percorso, mut azione) = (largo(percorso), WINTRUST_ACTION_GENERIC_VERIFY_V2);
    let mut file = WINTRUST_FILE_INFO {
        cbStruct: size_of::<WINTRUST_FILE_INFO>() as u32,
        pcwszFilePath: percorso.as_ptr(),
        ..Default::default()
    };
    let mut dati = WINTRUST_DATA {
        cbStruct: size_of::<WINTRUST_DATA>() as u32,
        dwUIChoice: WTD_UI_NONE,
        fdwRevocationChecks: WTD_REVOKE_NONE,
        dwUnionChoice: WTD_CHOICE_FILE,
        Anonymous: WINTRUST_DATA_0 { pFile: &mut file },
        dwStateAction: WTD_STATEACTION_VERIFY,
        dwProvFlags: WTD_REVOCATION_CHECK_NONE,
        ..Default::default()
    };
    let mut chiedi = |dati: &mut WINTRUST_DATA| unsafe { WinVerifyTrust(null_mut(), &mut azione, (&raw mut *dati).cast()) };
    let esito = chiedi(&mut dati);
    dati.dwStateAction = WTD_STATEACTION_CLOSE;
    chiedi(&mut dati);
    esito == 0
}
