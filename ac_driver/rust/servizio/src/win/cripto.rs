//! ac_driver/rust/servizio/src/win/cripto.rs
//! =========================================
//! Impronte SHA-256, firme ECDSA P-256 e numeri casuali di Windows (CNG), e la chiave del torneo (NCrypt): nel TPM se c'è,
//! altrimenti in memoria. Mai su disco, mai esportabile.
//! Funzioni coperte: D165, D197, D210
use super::{azzera, z};
use alloc::vec::Vec;
use core::ptr::{null, null_mut};
use windows_sys::Win32::Foundation::ERROR_SUCCESS;
use windows_sys::Win32::Security::Cryptography::*;

pub type Sha256 = [u8; 32];

pub fn sha256(dati: &[u8]) -> Option<Sha256> {
    let n = u32::try_from(dati.len()).ok()?;
    let mut o = [0; 32];
    // SAFETY: fornitore già aperto da Windows, lunghezze dalle stesse fette.
    (unsafe { BCryptHash(BCRYPT_SHA256_ALG_HANDLE, null(), 0, dati.as_ptr(), n, o.as_mut_ptr(), 32) } >= 0).then_some(o)
}

/// Un'impronta a pezzi.
pub struct Impronta(BCRYPT_HASH_HANDLE);
impl Impronta {
    pub fn nuova() -> Option<Self> {
        let mut h = null_mut();
        // SAFETY: uscita valida; la memoria dell'impronta la tiene Windows.
        (unsafe { BCryptCreateHash(BCRYPT_SHA256_ALG_HANDLE, &mut h, null_mut(), 0, null(), 0, 0) } >= 0).then(|| Self(h))
    }
    pub fn aggiungi(&mut self, b: &[u8]) -> bool {
        // SAFETY: handle valido, lunghezza dalla fetta.
        unsafe { BCryptHashData(self.0, b.as_ptr(), b.len() as u32, 0) >= 0 }
    }
    pub fn fine(self) -> Option<Sha256> {
        let mut o = [0; 32];
        // SAFETY: handle valido.
        (unsafe { BCryptFinishHash(self.0, o.as_mut_ptr(), 32, 0) } >= 0).then_some(o)
    }
}
impl Drop for Impronta {
    fn drop(&mut self) {
        // SAFETY: è nostra e si chiude una volta sola.
        unsafe { BCryptDestroyHash(self.0) };
    }
}

pub fn casuale(o: &mut [u8]) -> bool {
    // SAFETY: lunghezza dalla fetta.
    unsafe { BCryptGenRandom(null_mut(), o.as_mut_ptr(), o.len() as u32, BCRYPT_USE_SYSTEM_PREFERRED_RNG) >= 0 }
}
pub fn casuale32() -> u32 {
    let mut b = [0; 4];
    if casuale(&mut b) { u32::from_le_bytes(b) } else { (super::sistema::tick() as u32).wrapping_mul(2_654_435_761) }
}

/// Una chiave P-256 importata per una sola operazione. `N`: 8 byte di testa e poi X, Y (e il segreto).
fn con_chiave<const N: usize>(
    tipo: *const u16,
    magia: u32,
    blob: &mut [u8; N],
    f: impl FnOnce(BCRYPT_KEY_HANDLE) -> bool,
) -> bool {
    blob[..4].copy_from_slice(&magia.to_le_bytes());
    blob[4..8].copy_from_slice(&32u32.to_le_bytes());
    let (mut alg, mut chiave, mut ok) = (null_mut(), null_mut(), false);
    // SAFETY: ogni handle si usa solo se la chiamata che lo dà è riuscita, e si chiude.
    unsafe {
        if BCryptOpenAlgorithmProvider(&mut alg, BCRYPT_ECDSA_P256_ALGORITHM, null(), 0) >= 0 {
            if BCryptImportKeyPair(alg, null_mut(), tipo, &mut chiave, blob.as_ptr(), N as u32, 0) >= 0 {
                ok = f(chiave);
                BCryptDestroyKey(chiave);
            }
            BCryptCloseAlgorithmProvider(alg, 0);
        }
    }
    azzera(blob);
    ok
}
/// La firma vale per `dati` con la chiave pubblica X || Y?
pub fn firma_valida(chiave: &[u8; 64], dati: &[u8], firma: &[u8; 64]) -> bool {
    let Some(d) = sha256(dati) else { return false };
    let mut blob = [0; 8 + 64];
    blob[8..].copy_from_slice(chiave);
    con_chiave(BCRYPT_ECCPUBLIC_BLOB, BCRYPT_ECDSA_PUBLIC_P256_MAGIC, &mut blob, |k| {
        // SAFETY: chiave valida, lunghezze fisse.
        unsafe { BCryptVerifySignature(k, null(), d.as_ptr(), 32, firma.as_ptr(), 64, 0) >= 0 }
    })
}
/// Firma con un segreto P-256 (X || Y || d), che qui dentro si cancella.
pub fn firma_con(segreto: &mut [u8; 96], dati: &[u8]) -> Option<[u8; 64]> {
    let mut blob = [0; 8 + 96];
    blob[8..].copy_from_slice(segreto);
    azzera(segreto);
    let (d, mut firma) = (sha256(dati), [0; 64]);
    let ok = con_chiave(BCRYPT_ECCPRIVATE_BLOB, BCRYPT_ECDSA_PRIVATE_P256_MAGIC, &mut blob, |k| {
        let mut n = 0;
        // SAFETY: chiave valida, lunghezze fisse.
        d.is_some_and(|d| unsafe { BCryptSignHash(k, null(), d.as_ptr(), 32, firma.as_mut_ptr(), 64, &mut n, 0) >= 0 && n == 64 })
    });
    ok.then_some(firma)
}

/// Un oggetto di NCrypt (fornitore o chiave).
pub struct Oggetto(pub(in crate::win) NCRYPT_HANDLE);
impl Drop for Oggetto {
    fn drop(&mut self) {
        // SAFETY: è nostro e si libera una volta sola.
        unsafe { NCryptFreeObject(self.0) };
    }
}
pub(in crate::win) const TPM: *const u16 = MS_PLATFORM_CRYPTO_PROVIDER;
const FORNITORI: [*const u16; 2] = [TPM, MS_KEY_STORAGE_PROVIDER];

pub(in crate::win) fn fornitore(nome: *const u16) -> Result<Oggetto, i32> {
    let mut p = 0;
    // SAFETY: nome statico, uscita valida.
    match unsafe { NCryptOpenStorageProvider(&mut p, nome, 0) } {
        0 => Ok(Oggetto(p)),
        e => Err(e),
    }
}
/// Una chiave senza nome: il fornitore non la salva, muore con l'oggetto. Le proprietà si danno prima di farla nascere.
pub(in crate::win) fn effimera(p: &Oggetto, algoritmo: *const u16, proprieta: &[(*const u16, u32)]) -> Result<Oggetto, i32> {
    let mut k = 0;
    // SAFETY: fornitore valido; le proprietà sono numeri da 4 byte.
    unsafe {
        match NCryptCreatePersistedKey(p.0, &mut k, algoritmo, null(), 0, 0) {
            0 => {}
            e => return Err(e),
        }
        let k = Oggetto(k);
        for (nome, valore) in proprieta {
            match NCryptSetProperty(k.0, *nome, valore.to_le_bytes().as_ptr(), 4, 0) {
                0 => {}
                e => return Err(e),
            }
        }
        match NCryptFinalizeKey(k.0, NCRYPT_SILENT_FLAG) {
            0 => Ok(k),
            e => Err(e),
        }
    }
}

/// La chiave del torneo (D197). La chiave si libera prima del suo fornitore.
pub struct Firma {
    pub(in crate::win) chiave: Oggetto,
    _fornitore: Oggetto,
    /// X || Y della parte pubblica.
    pub pubblica: [u8; 64],
    pub tpm: bool,
}
impl Firma {
    pub fn nuova() -> Option<Self> {
        FORNITORI.into_iter().enumerate().find_map(|(i, nome)| {
            let f = fornitore(nome).ok()?;
            // 0: mai esportabile. È anche il valore di partenza: lo si scrive perché nessuno lo cambi (W1).
            let chiave = effimera(&f, NCRYPT_ECDSA_P256_ALGORITHM, &[(NCRYPT_EXPORT_POLICY_PROPERTY, 0)]).ok()?;
            let mut blob = [0u8; 8 + 64];
            let mut n = 0;
            // SAFETY: si esporta solo la parte pubblica, in un blocco della grandezza data.
            let r = unsafe {
                NCryptExportKey(chiave.0, 0, BCRYPT_ECCPUBLIC_BLOB, null(), blob.as_mut_ptr(), blob.len() as u32, &mut n, 0)
            };
            let mut testa = BCRYPT_ECDSA_PUBLIC_P256_MAGIC.to_le_bytes().to_vec();
            testa.extend_from_slice(&32u32.to_le_bytes());
            let pubblica = *blob.last_chunk::<64>()?;
            (r == 0 && n as usize == blob.len() && blob[..8] == testa[..]).then_some(Self {
                chiave,
                _fornitore: f,
                pubblica,
                tpm: i == 0,
            })
        })
    }
    pub fn fornitore(&self) -> &'static str {
        if self.tpm { "tpm" } else { "software" }
    }
    pub fn firma(&self, dati: &[u8]) -> Option<[u8; 64]> {
        let d = sha256(dati)?;
        let (mut firma, mut n) = ([0; 64], 0);
        // SAFETY: chiave valida, lunghezze fisse.
        let r =
            unsafe { NCryptSignHash(self.chiave.0, null(), d.as_ptr(), 32, firma.as_mut_ptr(), 64, &mut n, NCRYPT_SILENT_FLAG) };
        (r == 0 && n == 64).then_some(firma)
    }
}
/// La chiave fissa dell'AC3 (D197 la toglie): si cancella se c'è ancora.
pub fn cancella_chiave_vecchia() {
    for nome in FORNITORI {
        let Ok(p) = fornitore(nome) else { continue };
        let mut k = 0;
        // SAFETY: nome chiuso da zero; NCryptDeleteKey libera anche l'handle.
        unsafe {
            let nome = z(larga!("iYokaiAC-firma-rapporti"));
            if NCryptOpenKey(p.0, &mut k, nome, 0, NCRYPT_MACHINE_KEY_FLAG | NCRYPT_SILENT_FLAG) == ERROR_SUCCESS as i32 {
                NCryptDeleteKey(k, NCRYPT_SILENT_FLAG);
            }
        }
    }
}

/// Una proprietà di NCrypt, al massimo `tetto` byte.
pub(in crate::win) fn proprieta(o: &Oggetto, nome: *const u16, tetto: u32) -> Option<Vec<u8>> {
    let mut serve = 0;
    // SAFETY: prima si chiede quanto serve, poi si dà un blocco di quella grandezza.
    unsafe {
        let r = NCryptGetProperty(o.0, nome, null_mut(), 0, &mut serve, NCRYPT_SILENT_FLAG);
        if r != 0 || serve == 0 || serve > tetto {
            return None;
        }
        let mut b = alloc::vec![0u8; serve as usize];
        let mut n = 0;
        let r = NCryptGetProperty(o.0, nome, b.as_mut_ptr(), serve, &mut n, NCRYPT_SILENT_FLAG);
        (r == 0 && n <= serve).then(|| {
            b.truncate(n as usize);
            b
        })
    }
}
