//! ac_driver/rust/servizio/src/win/wmi.rs
//! ======================================
//! Le protezioni di Windows in corso: `Win32_DeviceGuard`, che si legge solo con WMI. Dei metodi COM si dichiarano i soli usati.
//! Funzioni coperte: D187
use core::ffi::c_void;
use core::ptr::{null, null_mut};
use windows_sys::Win32::Foundation::{RPC_E_CHANGED_MODE, SysAllocString, SysFreeString};
use windows_sys::Win32::System::Com::*;
use windows_sys::Win32::System::Ole::{SafeArrayGetElement, SafeArrayGetLBound, SafeArrayGetUBound};
use windows_sys::Win32::System::Rpc::{RPC_C_AUTHN_WINNT, RPC_C_AUTHZ_NONE};
use windows_sys::Win32::System::Variant::{VARIANT, VT_ARRAY, VT_I4, VariantClear};
use windows_sys::core::{GUID, HRESULT};

const LOCATOR: GUID = GUID::from_u128(0x4590f811_1d3a_11d0_891f_00aa004b2e24);
const I_LOCATOR: GUID = GUID::from_u128(0xdc12a687_737f_11cf_884d_00aa004b2e24);

/// Un oggetto COM: si rilascia da solo.
struct Com(*mut c_void);
impl Com {
    /// Prende il puntatore che `f` scrive.
    fn da(f: impl FnOnce(*mut *mut c_void) -> HRESULT) -> Option<Self> {
        let mut p = null_mut();
        let r = f(&mut p);
        (r >= 0 && !p.is_null()).then(|| Self(p))
    }
    /// Il metodo `n` della tabella.
    /// # Safety
    /// `F` deve essere la firma vera di quel metodo.
    unsafe fn metodo<F: Copy>(&self, n: usize) -> F {
        // SAFETY: un oggetto COM comincia con il puntatore alla tabella dei metodi; la firma la garantisce chi chiama.
        unsafe { core::mem::transmute_copy(&*(*self.0.cast::<*const *const c_void>()).add(n)) }
    }
}
impl Drop for Com {
    fn drop(&mut self) {
        // SAFETY: `Release` è il metodo 2 di ogni oggetto COM; il riferimento è nostro.
        unsafe { self.metodo::<unsafe extern "system" fn(*mut c_void) -> u32>(2)(self.0) };
    }
}
struct Testo(*const u16);
impl Testo {
    fn da(s: &[u16]) -> Option<Self> {
        // SAFETY: testo chiuso da zero.
        Some(Self(unsafe { SysAllocString(super::z(s)) })).filter(|t| !t.0.is_null())
    }
}
impl Drop for Testo {
    fn drop(&mut self) {
        // SAFETY: è nostro.
        unsafe { SysFreeString(self.0) };
    }
}
struct Variante(VARIANT);
impl Drop for Variante {
    fn drop(&mut self) {
        // SAFETY: valore valido (nasce vuoto).
        unsafe { VariantClear(&mut self.0) };
    }
}
struct Sessione(bool);
impl Drop for Sessione {
    fn drop(&mut self) {
        if self.0 {
            // SAFETY: una sola chiusura per la nostra apertura riuscita.
            unsafe { CoUninitialize() };
        }
    }
}

type Connetti = unsafe extern "system" fn(
    *mut c_void,
    *const u16,
    *const u16,
    *const u16,
    *const u16,
    i32,
    *const u16,
    *mut c_void,
    *mut *mut c_void,
) -> HRESULT;
type Chiedi = unsafe extern "system" fn(*mut c_void, *const u16, *const u16, i32, *mut c_void, *mut *mut c_void) -> HRESULT;
type Prossimo = unsafe extern "system" fn(*mut c_void, i32, u32, *mut *mut c_void, *mut u32) -> HRESULT;
type Leggi = unsafe extern "system" fn(*mut c_void, *const u16, i32, *mut VARIANT, *mut i32, *mut i32) -> HRESULT;

pub struct DeviceGuard {
    /// 0 spento, 1 abilitato ma non in corso, 2 in corso.
    pub vbs: i32,
    /// I servizi in corso, un bit per numero: 2 HVCI, 3 Secure Launch, 4 misura del firmware SMM.
    servizi: u32,
}
impl DeviceGuard {
    pub fn ha(&self, servizio: u32) -> bool {
        self.servizi >> servizio & 1 != 0
    }
}

/// La prima riga di `Win32_DeviceGuard`.
fn riga() -> Option<Com> {
    let (spazio, lingua) = (Testo::da(larga!(r"ROOT\Microsoft\Windows\DeviceGuard"))?, Testo::da(larga!("WQL"))?);
    let domanda = Testo::da(larga!("SELECT * FROM Win32_DeviceGuard"))?;
    const SOLO_AVANTI_SUBITO: i32 = 0x20 | 0x10;
    const ATTESA_MS: i32 = 10_000;
    // SAFETY: firme e posizioni dei metodi come in wbemcli.h; testi vivi per tutte le chiamate.
    unsafe {
        let l = Com::da(|p| CoCreateInstance(&LOCATOR, null_mut(), CLSCTX_INPROC_SERVER, &I_LOCATOR, p))?;
        let s = Com::da(|p| l.metodo::<Connetti>(3)(l.0, spazio.0, null(), null(), null(), 0, null(), null_mut(), p))?;
        let (livello, chi) = (RPC_C_AUTHN_LEVEL_CALL, RPC_C_IMP_LEVEL_IMPERSONATE);
        if CoSetProxyBlanket(s.0, RPC_C_AUTHN_WINNT, RPC_C_AUTHZ_NONE, null(), livello, chi, null(), EOAC_NONE as u32) < 0 {
            return None;
        }
        let e = Com::da(|p| s.metodo::<Chiedi>(20)(s.0, lingua.0, domanda.0, SOLO_AVANTI_SUBITO, null_mut(), p))?;
        let mut avute = 0;
        Com::da(|p| e.metodo::<Prossimo>(4)(e.0, ATTESA_MS, 1, p, &mut avute))
    }
}
/// `None`: non letto.
pub fn device_guard() -> Option<DeviceGuard> {
    // SAFETY: nessun puntatore; si chiude solo se si è aperto.
    let r = unsafe { CoInitializeEx(null(), COINIT_MULTITHREADED as u32) };
    if r < 0 && r != RPC_E_CHANGED_MODE {
        return None;
    }
    let _sessione = Sessione(r >= 0);
    let riga = riga()?;
    let leggi = |nome: &[u16]| {
        let mut v = Variante(VARIANT::default());
        // SAFETY: `Get` è il metodo 4; nome chiuso da zero e uscita valida.
        let r = unsafe { riga.metodo::<Leggi>(4)(riga.0, super::z(nome), 0, &mut v.0, null_mut(), null_mut()) };
        (r >= 0).then_some(v)
    };
    let mut d = DeviceGuard { vbs: 0, servizi: 0 };
    // SAFETY: ogni campo dell'unione si legge solo se il tipo dice che è quello; l'elenco vive quanto la variante.
    unsafe {
        if let Some(v) = leggi(larga!("VirtualizationBasedSecurityStatus")) {
            let v = &v.0.Anonymous.Anonymous;
            d.vbs = if v.vt == VT_I4 { v.Anonymous.lVal } else { 0 };
        }
        let v = leggi(larga!("SecurityServicesRunning"))?;
        let v = &v.0.Anonymous.Anonymous;
        if v.vt != VT_ARRAY | VT_I4 || v.Anonymous.parray.is_null() {
            return None;
        }
        let (a, mut da, mut fino) = (v.Anonymous.parray, 0, -1);
        if SafeArrayGetLBound(a, 1, &mut da) >= 0 && SafeArrayGetUBound(a, 1, &mut fino) >= 0 && fino.saturating_sub(da) < 32 {
            for i in da..=fino {
                let mut servizio = 0i32;
                if SafeArrayGetElement(a, &i, (&raw mut servizio).cast()) >= 0 && (0..32).contains(&servizio) {
                    d.servizi |= 1 << servizio;
                }
            }
        }
    }
    Some(d)
}
