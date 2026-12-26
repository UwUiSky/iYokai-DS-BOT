//! ac_driver/rust/servizio/src/win/oggetti.rs
//! ==========================================
//! Gli oggetti con nome di Windows (sezioni, eventi, mutex) e chi li tiene aperti. Si aprono senza alcun permesso: serve solo a
//! riconoscerli nella tabella degli handle.
//! Funzioni coperte: D188
use super::Handle;
use alloc::vec::Vec;
use core::ffi::c_void;
use core::mem::offset_of;
use core::ptr::null_mut;
use iyac_analisi::overlay::Tipo;
use windows_sys::Wdk::Foundation::OBJECT_ATTRIBUTES;
use windows_sys::Wdk::Storage::FileSystem::{NtOpenDirectoryObject, NtQueryDirectoryObject};
use windows_sys::Wdk::System::Memory::NtOpenSection;
use windows_sys::Wdk::System::SystemInformation::NtQuerySystemInformation;
use windows_sys::Wdk::System::Threading::NtOpenEvent;
use windows_sys::Win32::Foundation::*;
use windows_sys::Win32::System::Threading::GetCurrentProcessId;

#[link(name = "ntdll", kind = "raw-dylib")]
unsafe extern "system" {
    fn NtOpenMutant(h: *mut HANDLE, accesso: u32, oa: *const OBJECT_ATTRIBUTES) -> NTSTATUS;
}

const SENZA_MAIUSCOLE: u32 = 0x40; // OBJ_CASE_INSENSITIVE

/// Chiama `f` con l'oggetto di nome `percorso` (assoluto, ad esempio `\BaseNamedObjects\Nome`).
fn con_nome(percorso: &[u16], f: impl FnOnce(*mut HANDLE, *const OBJECT_ATTRIBUTES) -> NTSTATUS) -> Option<Handle> {
    let p = super::fino_a_zero(percorso);
    let n = u16::try_from(size_of_val(p)).ok()?;
    let nome = UNICODE_STRING { Length: n, MaximumLength: n, Buffer: p.as_ptr().cast_mut() };
    let oa = OBJECT_ATTRIBUTES {
        Length: size_of::<OBJECT_ATTRIBUTES>() as u32,
        RootDirectory: null_mut(),
        ObjectName: &raw const nome,
        Attributes: SENZA_MAIUSCOLE,
        SecurityDescriptor: core::ptr::null(),
        SecurityQualityOfService: core::ptr::null(),
    };
    let mut h = null_mut();
    if f(&mut h, &oa) >= 0 { Handle::da(h) } else { None }
}
pub fn apri(tipo: Tipo, percorso: &[u16]) -> Option<Handle> {
    // SAFETY: strutture vive per tutta la chiamata.
    con_nome(percorso, |h, oa| unsafe {
        match tipo {
            Tipo::Sezione => NtOpenSection(h, 0, oa),
            Tipo::Evento => NtOpenEvent(h, 0, oa),
            Tipo::Mutex => NtOpenMutant(h, 0, oa),
            Tipo::Pipe => STATUS_INVALID_PARAMETER,
        }
    })
}

/// Nome e tipo (testo) di ogni oggetto di una cartella.
pub fn elenca(cartella: &[u16], mut f: impl FnMut(&[u16], &[u16])) {
    const ELENCARE: u32 = 0x0001; // DIRECTORY_QUERY
    const BYTE: usize = 256 * 1024;
    // SAFETY: strutture vive per tutta la chiamata.
    let Some(d) = con_nome(cartella, |h, oa| unsafe { NtOpenDirectoryObject(h, ELENCARE, oa) }) else { return };
    let mut b = alloc::vec![0u64; BYTE / 8];
    let (mut contesto, mut primo) = (0, true);
    loop {
        let (p, mut avuti) = (b.as_mut_ptr(), 0);
        // SAFETY: blocco allineato con la sua grandezza vera.
        let st = unsafe { NtQueryDirectoryObject(d.h(), p.cast(), BYTE as u32, 0, primo.into(), &mut contesto, &mut avuti) };
        primo = false;
        if st < 0 {
            return;
        }
        // SAFETY: Windows scrive coppie di UNICODE_STRING chiuse da una coppia vuota; i testi stanno nello stesso blocco.
        unsafe {
            let testo = |t: &UNICODE_STRING| core::slice::from_raw_parts(t.Buffer, usize::from(t.Length) / 2);
            for [nome, tipo] in
                (0..BYTE / 32).map(|i| &*p.cast::<[UNICODE_STRING; 2]>().add(i)).take_while(|c| !c[0].Buffer.is_null())
            {
                if !tipo.Buffer.is_null() {
                    f(testo(nome), testo(tipo));
                }
            }
        }
        if st != STATUS_MORE_ENTRIES {
            return;
        }
    }
}

/// SYSTEM_HANDLE_TABLE_ENTRY_INFO_EX: struttura non documentata, la stessa da Windows XP.
#[repr(C)]
struct Voce {
    oggetto: usize,
    pid: usize,
    handle: usize,
    accesso: u32,
    traccia: u16,
    tipo: u16,
    attributi: u32,
    riservato: u32,
}
#[repr(C)]
struct Testa {
    quanti: usize,
    riservato: usize,
    voci: [Voce; 1],
}
/// Tutti gli handle aperti nel PC.
pub struct Tabella(Vec<u64>);
impl Tabella {
    pub fn leggi() -> Option<Self> {
        const INFORMAZIONE: i32 = 64; // SystemExtendedHandleInformation
        const MASSIMO: usize = 96 << 20;
        let mut n: usize = 4 << 20;
        for _ in 0..6 {
            let mut b = alloc::vec![0u64; n / 8];
            let mut serve = 0;
            // SAFETY: blocco allineato con la sua grandezza vera.
            let st = unsafe { NtQuerySystemInformation(INFORMAZIONE, b.as_mut_ptr().cast::<c_void>(), n as u32, &mut serve) };
            if st >= 0 {
                return Some(Self(b));
            }
            n = (n.max(serve as usize) + (1 << 20)) & !7;
            if st != STATUS_INFO_LENGTH_MISMATCH || n > MASSIMO {
                return None;
            }
        }
        None
    }
    fn voci(&self) -> &[Voce] {
        const DA: usize = offset_of!(Testa, voci);
        let entrano = (size_of_val(&self.0[..]) - DA) / size_of::<Voce>();
        // SAFETY: il blocco è grande almeno 4 MB, allineato, e il numero di voci si taglia a quelle che ci entrano.
        unsafe {
            let p = self.0.as_ptr();
            core::slice::from_raw_parts(p.cast::<u8>().add(DA).cast(), entrano.min(self.0[0] as usize))
        }
    }
    /// L'indirizzo dell'oggetto di un nostro handle aperto prima di leggere la tabella. `None` anche se Windows lo nasconde.
    pub fn oggetto(&self, h: &Handle) -> Option<usize> {
        // SAFETY: nessun argomento.
        let io = unsafe { GetCurrentProcessId() } as usize;
        self.voci().iter().find(|v| v.pid == io && v.handle == h.h() as usize).map(|v| v.oggetto).filter(|&o| o != 0)
    }
    /// Gli altri processi con un handle su quell'oggetto (uno stesso processo può uscire più volte).
    pub fn proprietari(&self, oggetto: usize) -> impl Iterator<Item = u32> {
        // SAFETY: nessun argomento.
        let io = unsafe { GetCurrentProcessId() };
        self.voci()
            .iter()
            .filter(move |v| v.oggetto == oggetto)
            .map(|v| v.pid as u32)
            .filter(move |&p| p != io && p != 0 && p != 4)
    }
}
