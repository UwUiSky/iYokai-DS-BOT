//! ac_driver/rust/servizio/src/win/tpm.rs
//! ======================================
//! Il TPM: registro di avvio e TPM2_GetCapability con TBS, chiave di attestazione (AIK), quote e certificazione con NCrypt.
//! Nessuna scrittura distruttiva: niente clear, owner, autorizzazioni, policy, NV o chiavi salvate.
//! Funzioni coperte: D187, D205, D210
use super::cripto::{Firma, Oggetto, TPM, effimera, fornitore, proprieta};
use alloc::vec::Vec;
use core::ffi::c_void;
use core::ptr::null_mut;
use windows_sys::Win32::Foundation::{ERROR_INVALID_DATA, NTE_BAD_KEY};
use windows_sys::Win32::Security::Cryptography::*;
use windows_sys::Win32::System::TpmBaseServices::*;

const REGISTRO_MAX: u32 = 4 << 20;
/// Tetto per EK, certificato, IdBinding e dichiarazioni.
const BLOB_MAX: u32 = 8192;
const SEGRETO_MAX: u32 = 64;
/// I PCR da 0 a 7.
const PCR: u32 = 0xFF;

pub struct Tbs(*mut c_void);
impl Drop for Tbs {
    fn drop(&mut self) {
        // SAFETY: è nostro e si chiude una volta sola.
        unsafe { Tbsip_Context_Close(self.0) };
    }
}
/// Versione, tipo di interfaccia.
pub struct Info {
    pub versione: u32,
    pub interfaccia: u32,
}
impl Tbs {
    pub fn apri() -> Option<Self> {
        let mut c = null_mut();
        // TBS_CONTEXT_PARAMS2: versione 2, poi i bit includeTpm12 e includeTpm20.
        let p = [2u32, 0x2 | 0x4];
        // SAFETY: parametri della versione dichiarata, uscita valida.
        (unsafe { Tbsi_Context_Create(p.as_ptr().cast(), &mut c) } == TBS_SUCCESS).then(|| Self(c))
    }
    /// Il registro TCG dell'avvio.
    pub fn registro(&self) -> Option<Vec<u8>> {
        let mut n = 0;
        // SAFETY: prima si chiede quanto serve, poi si dà un blocco di quella grandezza.
        unsafe {
            if Tbsi_Get_TCG_Log(self.0, null_mut(), &mut n) != TBS_SUCCESS || n == 0 || n > REGISTRO_MAX {
                return None;
            }
            let mut b = alloc::vec![0; n as usize];
            let ok = Tbsi_Get_TCG_Log(self.0, b.as_mut_ptr(), &mut n) == TBS_SUCCESS && n as usize <= b.len();
            b.truncate(n as usize);
            ok.then_some(b)
        }
    }
    pub fn info(&self) -> Option<Info> {
        let mut i = [0u32; 4]; // TPM_DEVICE_INFO: struttura, versione, interfaccia, revisione
        // SAFETY: uscita della grandezza dichiarata.
        let ok = unsafe { Tbsi_GetDeviceInfo(size_of_val(&i) as u32, i.as_mut_ptr().cast()) == TBS_SUCCESS };
        ok.then_some(Info { versione: i[1], interfaccia: i[2] })
    }
    /// Costruttore e firmware con TPM2_GetCapability: nessun altro comando grezzo passa da qui.
    pub fn proprieta(&self) -> Option<iyac_analisi::tpm::Proprieta> {
        let c = iyac_analisi::tpm::COMANDO_PROPRIETA;
        let mut r = [0; 512];
        let mut n = r.len() as u32;
        let (localita, priorita) = (TBS_COMMAND_LOCALITY_ZERO, TBS_COMMAND_PRIORITY_NORMAL);
        // SAFETY: lunghezze vere di comando e risposta.
        let e = unsafe { Tbsip_Submit_Command(self.0, localita, priorita, c.as_ptr(), c.len() as u32, r.as_mut_ptr(), &mut n) };
        if e != TBS_SUCCESS { None } else { iyac_analisi::tpm::proprieta(r.get(..n as usize)?) }
    }
}

/// La chiave di attestazione effimera della sessione: senza nome, muore con l'oggetto. La chiave si libera prima del fornitore.
pub struct Aik {
    chiave: Option<Oggetto>,
    fornitore: Oggetto,
}
impl Aik {
    /// Il Platform Crypto Provider, ancora senza chiave.
    pub fn apri() -> Result<Self, i32> {
        Ok(Self { chiave: None, fornitore: fornitore(TPM)? })
    }
    pub fn pronta(&self) -> bool {
        self.chiave.is_some()
    }
    /// Crea la chiave se non c'è ancora.
    pub fn crea(&mut self) -> Result<(), i32> {
        if self.chiave.is_none() {
            let p = [(NCRYPT_PCP_KEY_USAGE_POLICY_PROPERTY, NCRYPT_PCP_IDENTITY_KEY), (NCRYPT_LENGTH_PROPERTY, 2048)];
            self.chiave = Some(effimera(&self.fornitore, BCRYPT_RSA_ALGORITHM, &p)?);
        }
        Ok(())
    }
    pub fn ek(&self) -> Option<Vec<u8>> {
        proprieta(&self.fornitore, NCRYPT_PCP_EKPUB_PROPERTY, BLOB_MAX)
    }
    /// Il certificato dell'EK dalla memoria del TPM, o da Windows.
    pub fn certificato(&self) -> Option<Vec<u8>> {
        [NCRYPT_PCP_EKNVCERT_PROPERTY, NCRYPT_PCP_EKCERT_PROPERTY]
            .into_iter()
            .find_map(|n| proprieta(&self.fornitore, n, BLOB_MAX))
    }
    /// L'area pubblica della chiave (IdBinding).
    pub fn legame(&self) -> Option<Vec<u8>> {
        proprieta(self.chiave.as_ref()?, NCRYPT_PCP_TPM12_IDBINDING_PROPERTY, BLOB_MAX)
    }
    /// La quote dei PCR 0-7 su `qualifica`.
    pub fn quote(&self, mut qualifica: [u8; 32]) -> Result<Vec<u8>, i32> {
        let mut pcr = PCR.to_le_bytes();
        let k = self.chiave.as_ref().map_or(0, |k| k.0);
        let dati = [
            (NCRYPTBUFFER_TPM_PLATFORM_CLAIM_PCR_MASK, &mut pcr[..]),
            (NCRYPTBUFFER_TPM_PLATFORM_CLAIM_NONCE, &mut qualifica[..]),
        ];
        dichiarazione(k, 0, NCRYPT_CLAIM_PLATFORM, dati)
    }
    /// W1: la chiave del torneo certificata da questa (TPM2_Certify) con il nonce del rapporto.
    pub fn certifica(&self, firma: &Firma, mut nonce: [u8; 32]) -> Option<Vec<u8>> {
        let dati = [(NCRYPTBUFFER_CLAIM_KEYATTESTATION_NONCE, &mut nonce[..])];
        let b = dichiarazione(firma.chiave.0, self.chiave.as_ref()?.0, NCRYPT_CLAIM_AUTHORITY_AND_SUBJECT, dati).ok()?;
        iyac_analisi::tpm::chiave_attestata_valida(&b).then_some(b)
    }
    /// ActivateCredential: la credenziale del server si apre solo nel TPM con quell'EK e solo per questa chiave.
    pub fn attiva(&self, credenziale: &[u8]) -> Result<Vec<u8>, i32> {
        let k = self.chiave.as_ref().ok_or(NTE_BAD_KEY)?;
        let (nome, n) = (NCRYPT_PCP_TPM12_IDACTIVATION_PROPERTY, credenziale.len() as u32);
        let mut segreto = alloc::vec![0; SEGRETO_MAX as usize];
        let mut avuti = 0;
        // SAFETY: chiave valida, lunghezze vere.
        unsafe {
            match NCryptSetProperty(k.0, nome, credenziale.as_ptr(), n, 0) {
                0 => {}
                e => return Err(e),
            }
            match NCryptGetProperty(k.0, nome, segreto.as_mut_ptr(), SEGRETO_MAX, &mut avuti, 0) {
                0 => {}
                e => return Err(e),
            }
        }
        if avuti == 0 || avuti > SEGRETO_MAX {
            return Err(ERROR_INVALID_DATA as i32);
        }
        segreto.truncate(avuti as usize);
        Ok(segreto)
    }
}
fn dichiarazione<const N: usize>(chiave: usize, autorita: usize, tipo: u32, dati: [(u32, &mut [u8]); N]) -> Result<Vec<u8>, i32> {
    let mut pezzi =
        dati.map(|(tipo, d)| BCryptBuffer { cbBuffer: d.len() as u32, BufferType: tipo, pvBuffer: d.as_mut_ptr().cast() });
    let d = BCryptBufferDesc { ulVersion: NCRYPTBUFFER_VERSION, cBuffers: N as u32, pBuffers: pezzi.as_mut_ptr() };
    let mut n = 0;
    // SAFETY: i pezzi vivono per tutte e due le chiamate; prima si chiede quanto serve, poi si dà un blocco di quella grandezza.
    unsafe {
        match NCryptCreateClaim(chiave, autorita, tipo, &d, null_mut(), 0, &mut n, 0) {
            0 if n != 0 && n <= BLOB_MAX => {}
            e => return Err(e),
        }
        let mut b = alloc::vec![0; n as usize];
        match NCryptCreateClaim(chiave, autorita, tipo, &d, b.as_mut_ptr(), b.len() as u32, &mut n, 0) {
            0 if n as usize <= b.len() => {
                b.truncate(n as usize);
                Ok(b)
            }
            e => Err(e),
        }
    }
}
