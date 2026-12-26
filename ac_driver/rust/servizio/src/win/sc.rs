//! ac_driver/rust/servizio/src/win/sc.rs
//! =====================================
//! Gestore dei servizi di Windows: il nostro servizio e il nostro driver, nessun altro.
//! Funzioni coperte: D188, D197
use super::{errore, z};
use core::ffi::c_void;
use core::ptr::{null, null_mut};
use core::sync::atomic::{AtomicPtr, AtomicU32, Ordering};
use windows_sys::Win32::Foundation::*;
use windows_sys::Win32::Storage::FileSystem::DELETE;
use windows_sys::Win32::System::Services::*;

pub const AVVIO_SISTEMA: u32 = SERVICE_SYSTEM_START;
pub const AVVIO_RICHIESTA: u32 = SERVICE_DEMAND_START;

struct Sc(SC_HANDLE);
impl Drop for Sc {
    fn drop(&mut self) {
        // SAFETY: è nostro e si chiude una volta sola.
        unsafe { CloseServiceHandle(self.0) };
    }
}
fn apri(nome: &[u16], accesso: u32) -> Option<Sc> {
    // SAFETY: testi chiusi da zero; il gestore si chiude quando il servizio è aperto (Windows lo permette).
    unsafe {
        let gestore = OpenSCManagerW(null(), null(), SC_MANAGER_CONNECT);
        if gestore.is_null() {
            return None;
        }
        let gestore = Sc(gestore);
        let s = OpenServiceW(gestore.0, z(nome), accesso);
        let e = errore();
        drop(gestore);
        super::imposta_errore(e);
        (!s.is_null()).then(|| Sc(s))
    }
}

/// Il tipo di avvio, `None` se non si legge.
pub fn tipo_avvio(nome: &[u16]) -> Option<u32> {
    let s = apri(nome, SERVICE_QUERY_CONFIG)?;
    let mut b = [0u64; 1024];
    let mut serve = 0;
    // SAFETY: blocco allineato, con la sua grandezza vera; si legge la struttura solo se la chiamata è riuscita.
    unsafe {
        let p = b.as_mut_ptr().cast::<QUERY_SERVICE_CONFIGW>();
        (QueryServiceConfigW(s.0, p, size_of_val(&b) as u32, &mut serve) != 0).then(|| (*p).dwStartType)
    }
}
/// Solo il tipo di avvio: percorso, gruppo, dipendenze e account restano come sono.
pub fn imposta_avvio(nome: &[u16], tipo: u32) -> bool {
    let n = null();
    apri(nome, SERVICE_CHANGE_CONFIG).is_some_and(|s| {
        // SAFETY: i puntatori vuoti dicono «non cambiare».
        unsafe { ChangeServiceConfigW(s.0, SERVICE_NO_CHANGE, tipo, SERVICE_NO_CHANGE, n, n, null_mut(), n, n, n, n) != 0 }
    })
}
/// Vero se è partito adesso o girava già.
pub fn avvia(nome: &[u16]) -> bool {
    apri(nome, SERVICE_START | SERVICE_QUERY_STATUS)
        // SAFETY: nessun argomento per il servizio.
        .is_some_and(|s| unsafe { StartServiceW(s.0, 0, null()) != 0 } || errore() == ERROR_SERVICE_ALREADY_RUNNING)
}
pub fn ferma(nome: &[u16]) {
    if let Some(s) = apri(nome, SERVICE_STOP | SERVICE_QUERY_STATUS) {
        let mut st = SERVICE_STATUS::default();
        // SAFETY: uscita valida.
        unsafe { ControlService(s.0, SERVICE_CONTROL_STOP, &mut st) };
    }
}
/// Segna il servizio «da cancellare»: sparisce quando si ferma.
pub fn cancella(nome: &[u16], anche_ferma: bool) {
    if let Some(s) = apri(nome, SERVICE_STOP | SERVICE_QUERY_STATUS | DELETE) {
        let mut st = SERVICE_STATUS::default();
        // SAFETY: uscita valida.
        unsafe {
            if anche_ferma {
                ControlService(s.0, SERVICE_CONTROL_STOP, &mut st);
            }
            DeleteService(s.0);
        }
    }
}

/// Il nostro servizio visto da Windows: stato e ordine di fermarsi.
static STATO: AtomicPtr<c_void> = AtomicPtr::new(null_mut());
static PASSO: AtomicU32 = AtomicU32::new(1);
static FERMA: super::filo::Blocco<Option<super::filo::Evento>> = super::filo::Blocco::nuovo(None);
static LAVORO: super::filo::Blocco<Option<Lavoro>> = super::filo::Blocco::nuovo(None);

#[derive(Clone, Copy)]
struct Lavoro {
    nome: &'static [u16],
    fa: fn() -> u32,
}

fn stato(s: u32, uscita: u32, attesa_ms: u32) {
    let h = STATO.load(Ordering::Acquire);
    let v = SERVICE_STATUS {
        dwServiceType: SERVICE_WIN32_OWN_PROCESS,
        dwCurrentState: s,
        dwControlsAccepted: if s == SERVICE_RUNNING { SERVICE_ACCEPT_STOP | SERVICE_ACCEPT_SHUTDOWN } else { 0 },
        dwWin32ExitCode: uscita,
        dwServiceSpecificExitCode: 0,
        dwCheckPoint: if matches!(s, SERVICE_RUNNING | SERVICE_STOPPED) { 0 } else { PASSO.fetch_add(1, Ordering::Relaxed) },
        dwWaitHint: attesa_ms,
    };
    if !h.is_null() {
        // SAFETY: handle dato da Windows alla registrazione.
        unsafe { SetServiceStatus(h, &v) };
    }
}
unsafe extern "system" fn comando(c: u32, _: u32, _: *mut c_void, _: *mut c_void) -> u32 {
    match c {
        SERVICE_CONTROL_STOP | SERVICE_CONTROL_SHUTDOWN => {
            stato(SERVICE_STOP_PENDING, NO_ERROR, 5000);
            FERMA.con(|f| f.as_ref().map(super::filo::Evento::accendi));
            NO_ERROR
        }
        SERVICE_CONTROL_INTERROGATE => NO_ERROR,
        _ => ERROR_CALL_NOT_IMPLEMENTED,
    }
}
unsafe extern "system" fn principale(_: u32, _: *mut *mut u16) {
    let Some(l) = LAVORO.con(|l| *l) else { return };
    // SAFETY: nome chiuso da zero, funzione statica.
    let h = unsafe { RegisterServiceCtrlHandlerExW(z(l.nome), Some(comando), null()) };
    if h.is_null() {
        return;
    }
    STATO.store(h, Ordering::Release);
    stato(SERVICE_START_PENDING, NO_ERROR, 10000);
    let uscita = (l.fa)();
    stato(SERVICE_STOPPED, uscita, 0);
}

/// L'evento che si accende quando Windows chiede di fermarsi.
pub fn prepara_ferma() -> bool {
    let e = super::filo::Evento::nuovo();
    let ok = e.is_some();
    FERMA.con(|f| *f = e);
    ok
}
pub(in crate::win) fn evento_ferma() -> HANDLE {
    FERMA.con(|f| f.as_ref().map_or(null_mut(), |e| e.0.h()))
}
pub fn in_corsa() {
    stato(SERVICE_RUNNING, NO_ERROR, 0);
}
pub fn in_chiusura() {
    stato(SERVICE_STOP_PENDING, NO_ERROR, 5000);
}
/// Diventa il servizio `nome`: torna quando il servizio è finito, con l'errore di Windows se non è partito.
pub fn esegui(nome: &'static [u16], fa: fn() -> u32) -> u32 {
    LAVORO.con(|l| *l = Some(Lavoro { nome, fa }));
    let tabella = [
        SERVICE_TABLE_ENTRYW { lpServiceName: z(nome).cast_mut(), lpServiceProc: Some(principale) },
        SERVICE_TABLE_ENTRYW { lpServiceName: null_mut(), lpServiceProc: None },
    ];
    // SAFETY: tabella chiusa da una riga vuota, viva fino alla fine.
    if unsafe { StartServiceCtrlDispatcherW(tabella.as_ptr()) } != 0 { 0 } else { errore() }
}
