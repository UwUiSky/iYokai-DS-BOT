//! desktop/rust/windows/src/pipe.rs
//! ================================
//! La pipe verso il servizio iYokai AC: chi ascolta non può agire con l'identità di chi apre, e deve essere proprio il processo del
//! servizio (PID dal gestore dei servizi). Si legge a messaggi.
//! Funzioni coperte: #179, #189

use std::fs::{File, OpenOptions};
use std::io::{self, Write};
use std::os::windows::fs::OpenOptionsExt;
use std::os::windows::io::AsRawHandle;
use std::ptr::{null, null_mut};

use windows_sys::Win32::Foundation::{ERROR_MORE_DATA, GENERIC_READ};
use windows_sys::Win32::Storage::FileSystem::{FILE_WRITE_ATTRIBUTES, FILE_WRITE_DATA, ReadFile, SECURITY_IDENTIFICATION};
use windows_sys::Win32::System::Pipes::{GetNamedPipeServerProcessId, PIPE_READMODE_MESSAGE, SetNamedPipeHandleState};
use windows_sys::Win32::System::Services::{
    CloseServiceHandle, OpenSCManagerW, OpenServiceW, QueryServiceStatusEx, SC_HANDLE, SC_MANAGER_CONNECT,
    SC_STATUS_PROCESS_INFO, SERVICE_QUERY_STATUS, SERVICE_RUNNING, SERVICE_STATUS_PROCESS,
};

use crate::{largo, riuscito};

const BLOCCO: usize = 64 * 1024;

struct Servizio(SC_HANDLE);

impl Drop for Servizio {
    fn drop(&mut self) {
        unsafe { CloseServiceHandle(self.0) };
    }
}

fn tieni(h: SC_HANDLE) -> io::Result<Servizio> {
    riuscito((!h.is_null()).into()).map(|()| Servizio(h))
}

/// Il PID di un servizio in esecuzione, dal gestore dei servizi.
pub fn pid_del_servizio(nome: &str) -> io::Result<Option<u32>> {
    let gestore = tieni(unsafe { OpenSCManagerW(null(), null(), SC_MANAGER_CONNECT) })?;
    let servizio = tieni(unsafe { OpenServiceW(gestore.0, largo(nome).as_ptr(), SERVICE_QUERY_STATUS) })?;
    let (mut stato, mut n) = (SERVICE_STATUS_PROCESS::default(), size_of::<SERVICE_STATUS_PROCESS>() as u32);
    riuscito(unsafe { QueryServiceStatusEx(servizio.0, SC_STATUS_PROCESS_INFO, (&raw mut stato).cast(), n, &mut n) })?;
    Ok((stato.dwCurrentState == SERVICE_RUNNING && stato.dwProcessId != 0).then_some(stato.dwProcessId))
}

pub struct Pipe(File);

impl Pipe {
    /// Apre `nome` solo se dall'altra parte c'è il servizio `servizio`.
    pub fn apri(nome: &str, servizio: &str) -> io::Result<Self> {
        Self::apri_da(nome, || pid_del_servizio(servizio))
    }

    /// Come `apri`, con il processo atteso: si chiede dopo aver aperto, così un servizio ripartito nel frattempo non passa.
    pub fn apri_da(nome: &str, atteso: impl FnOnce() -> io::Result<Option<u32>>) -> io::Result<Self> {
        // Senza FILE_APPEND_DATA, che darebbe il diritto di creare altre istanze della pipe.
        let f = OpenOptions::new()
            .access_mode(GENERIC_READ | FILE_WRITE_DATA | FILE_WRITE_ATTRIBUTES)
            .share_mode(0)
            .security_qos_flags(SECURITY_IDENTIFICATION)
            .open(nome)?;
        let mut pid = 0;
        riuscito(unsafe { GetNamedPipeServerProcessId(f.as_raw_handle(), &mut pid) })?;
        if atteso()? != Some(pid) {
            return Err(io::ErrorKind::PermissionDenied.into());
        }
        riuscito(unsafe { SetNamedPipeHandleState(f.as_raw_handle(), &PIPE_READMODE_MESSAGE, null(), null()) })?;
        Ok(Self(f))
    }

    pub fn scrivi(&mut self, dati: &[u8]) -> io::Result<()> {
        if self.0.write(dati)? == dati.len() { Ok(()) } else { Err(io::ErrorKind::WriteZero.into()) }
    }

    /// Un messaggio intero, al massimo `massimo` byte.
    pub fn leggi(&mut self, massimo: usize) -> io::Result<Vec<u8>> {
        let mut tutto = Vec::new();
        while tutto.len() < massimo {
            let (inizio, mut letti) = (tutto.len(), 0);
            tutto.resize(inizio + BLOCCO, 0);
            let pezzo = &mut tutto[inizio..];
            let ok = unsafe { ReadFile(self.0.as_raw_handle(), pezzo.as_mut_ptr(), BLOCCO as u32, &mut letti, null_mut()) };
            let esito = riuscito(ok);
            tutto.truncate(inizio + letti as usize);
            match esito {
                Err(e) if e.raw_os_error() == Some(ERROR_MORE_DATA as i32) => {}
                Err(e) => return Err(e),
                Ok(()) => break,
            }
        }
        tutto.truncate(massimo);
        Ok(tutto)
    }
}
