//! desktop/rust/windows/src/programmi.rs
//! =====================================
//! Processi: chi gira, se siamo amministratori, avvio con il permesso di amministratore. Più l'indirizzo della scheda di rete, che serve
//! all'impronta del PC quando Windows non dà il suo identificativo.
//! Funzioni coperte: D183, D197, D198, #189

use std::ffi::OsStr;
use std::os::windows::io::AsRawHandle;
use std::ptr::{null, null_mut};

use windows_sys::Win32::System::Diagnostics::ToolHelp::{
    CreateToolhelp32Snapshot, PROCESSENTRY32W, Process32FirstW, Process32NextW, TH32CS_SNAPPROCESS,
};
use windows_sys::Win32::System::Rpc::UuidCreateSequential;
use windows_sys::Win32::UI::Shell::{IsUserAnAdmin, ShellExecuteW};
use windows_sys::Win32::UI::WindowsAndMessaging::{SW_HIDE, SW_SHOWNORMAL};
use windows_sys::core::GUID;
use windows_sys::w;

use crate::{largo, testo, tieni};

pub fn amministratore() -> bool {
    unsafe { IsUserAnAdmin() != 0 }
}

/// Windows chiede il permesso alla persona. Falso se ha detto no. `riga`: gli argomenti già tra virgolette.
pub fn esegui_da_amministratore(exe: &OsStr, riga: &str, visibile: bool) -> bool {
    let (exe, riga, come) = (largo(exe), largo(riga), if visibile { SW_SHOWNORMAL } else { SW_HIDE });
    let esito = unsafe { ShellExecuteW(null_mut(), w!("runas"), exe.as_ptr(), riga.as_ptr(), null(), come) };
    esito as isize > 32
}

/// Nome dell'eseguibile e PID di tutti i processi.
pub fn processi() -> Vec<(String, u32)> {
    let Ok(foto) = (unsafe { tieni(CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)) }) else { return Vec::new() };
    let mut p = PROCESSENTRY32W { dwSize: size_of::<PROCESSENTRY32W>() as u32, ..Default::default() };
    let (mut tutti, mut c_e) = (Vec::new(), unsafe { Process32FirstW(foto.as_raw_handle(), &mut p) });
    while c_e != 0 {
        tutti.push((testo(&p.szExeFile), p.th32ProcessID));
        c_e = unsafe { Process32NextW(foto.as_raw_handle(), &mut p) };
    }
    tutti
}

/// I 48 bit della scheda di rete, come li dà Windows negli UUID a sequenza.
pub fn indirizzo_di_rete() -> u64 {
    let mut u = GUID::from_u128(0);
    unsafe { UuidCreateSequential(&mut u) };
    u.data4[2..].iter().fold(0, |n, &b| n << 8 | u64::from(b))
}
