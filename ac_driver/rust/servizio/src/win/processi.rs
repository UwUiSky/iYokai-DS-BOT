//! ac_driver/rust/servizio/src/win/processi.rs
//! ===========================================
//! I processi: percorso del programma e privilegi accesi. Si apre solo il minimo: mai la memoria di un altro processo.
//! Funzioni coperte: D187, D188
use super::{Handle, z};
use alloc::vec::Vec;
use core::ptr::{null, null_mut};
use windows_sys::Win32::Foundation::{LUID, MAX_PATH};
use windows_sys::Win32::Security::{
    GetTokenInformation, LUID_AND_ATTRIBUTES, LookupPrivilegeValueW, SE_PRIVILEGE_ENABLED, TOKEN_QUERY, TokenPrivileges,
};
use windows_sys::Win32::System::Diagnostics::ToolHelp::*;
use windows_sys::Win32::System::Threading::*;

fn apri(pid: u32) -> Option<Handle> {
    // SAFETY: nessun puntatore.
    Handle::da(unsafe { OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid) })
}
fn percorso_di(p: &Handle) -> Option<Vec<u16>> {
    let mut b = [0; MAX_PATH as usize];
    let mut n = MAX_PATH;
    // SAFETY: blocco e grandezza giusti.
    (unsafe { QueryFullProcessImageNameW(p.h(), 0, b.as_mut_ptr(), &mut n) } != 0).then(|| super::fino_a_zero(&b).to_vec())
}
/// Il percorso del programma. `None`: processo protetto o già chiuso.
pub fn percorso(pid: u32) -> Option<Vec<u16>> {
    percorso_di(&apri(pid)?)
}

fn acceso(p: &Handle, luid: LUID) -> bool {
    let mut b = [0u32; 1024]; // TOKEN_PRIVILEGES: numero e voci da 12 byte
    // SAFETY: blocco allineato con la sua grandezza vera; le voci si tagliano a quelle che ci entrano.
    unsafe {
        let mut t = null_mut();
        if OpenProcessToken(p.h(), TOKEN_QUERY, &mut t) == 0 {
            return false;
        }
        let Some(t) = Handle::da(t) else { return false };
        let mut n = 0;
        if GetTokenInformation(t.h(), TokenPrivileges, b.as_mut_ptr().cast(), size_of_val(&b) as u32, &mut n) == 0 {
            return false;
        }
        let quanti = (b[0] as usize).min((size_of_val(&b) - 4) / size_of::<LUID_AND_ATTRIBUTES>());
        let voci = core::slice::from_raw_parts(b.as_ptr().add(1).cast::<LUID_AND_ATTRIBUTES>(), quanti);
        voci.iter().any(|v| {
            (v.Luid.LowPart, v.Luid.HighPart) == (luid.LowPart, luid.HighPart) && v.Attributes & SE_PRIVILEGE_ENABLED != 0
        })
    }
}

/// Un processo con il privilegio acceso.
pub struct Processo {
    pub pid: u32,
    pub nome: Vec<u16>,
    pub percorso: Vec<u16>,
}
/// Gli altri processi con quel privilegio acceso. `None`: elenco non letto.
pub fn con_privilegio(nome: &[u16]) -> Option<Vec<Processo>> {
    let mut luid = LUID::default();
    let mut r = Vec::new();
    // SAFETY: nome chiuso da zero, uscite valide, struttura con la sua grandezza.
    unsafe {
        if LookupPrivilegeValueW(null(), z(nome), &mut luid) == 0 {
            return None;
        }
        let foto = Handle::da(CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0))?;
        let mut e = PROCESSENTRY32W { dwSize: size_of::<PROCESSENTRY32W>() as u32, ..Default::default() };
        let mut c_e = Process32FirstW(foto.h(), &mut e);
        while c_e != 0 {
            let pid = e.th32ProcessID;
            if !matches!(pid, 0 | 4)
                && pid != GetCurrentProcessId()
                && let Some(p) = apri(pid)
                && acceso(&p, luid)
            {
                let nome = super::fino_a_zero(&e.szExeFile).to_vec();
                r.push(Processo { pid, nome, percorso: percorso_di(&p).unwrap_or_default() });
            }
            c_e = Process32NextW(foto.h(), &mut e);
        }
    }
    Some(r)
}
