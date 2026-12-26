//! ac_driver/rust/analisi/src/tpm.rs
//! =================================
//! Comando e risposta di TPM2_GetCapability, dati della quote, forma della dichiarazione della chiave del torneo.
//! Fa il lavoro delle parti TPM di `servizio/tpm_analisi.c`. Funzioni coperte: SPEC D.18, D205, D237

use crate::testi::{Testo, be32, le32};

/// TPM2_GetCapability(TPM_CAP_TPM_PROPERTIES, TPM_PT_MANUFACTURER, 8): sola lettura.
pub const COMANDO_PROPRIETA: [u8; 22] = [0x80, 0x01, 0, 0, 0, 22, 0, 0, 1, 0x7A, 0, 0, 0, 6, 0, 0, 1, 5, 0, 0, 0, 8];

pub struct Proprieta {
    /// 4 caratteri ASCII in big-endian.
    pub produttore: u32,
    pub vendor: Testo<17>,
    pub firmware: Option<u64>,
}

/// Risposta: tag(2) misura(4) esito(4) altro(1) capacità(4) quante(4), poi {proprietà(4), valore(4)}.
pub fn proprieta(r: &[u8]) -> Option<Proprieta> {
    if r.len() < 19 || be32(&r[2..]) as usize != r.len() || be32(&r[6..]) != 0 || be32(&r[11..]) != 6 {
        return None;
    }
    let n = be32(&r[15..]) as usize;
    if n > 64 {
        return None;
    }
    let (mut produttore, mut vendor, mut firmware) = (None, Testo::<17>::VUOTO, None);
    for v in r[19..].get(..8 * n)?.chunks_exact(8) {
        let valore = be32(&v[4..]);
        match be32(v) {
            0x105 => produttore = Some(valore),
            0x106..=0x109 => {
                for c in valore.to_be_bytes().into_iter().filter(|&c| c != 0) {
                    if vendor.n < 16 {
                        vendor.metti(c)
                    }
                }
            }
            0x10B => firmware = Some(firmware.unwrap_or(0) | u64::from(valore) << 32),
            0x10C => firmware = Some(firmware.unwrap_or(0) | u64::from(valore)),
            _ => {}
        }
    }
    vendor.senza_spazi();
    produttore.map(|produttore| Proprieta { produttore, vendor, firmware })
}

fn cifra(c: u8) -> Option<u8> {
    char::from(c).to_digit(16).map(|d| d as u8)
}

/// Nonce (64 cifre esadecimali) seguito dallo SHA-256 del corpo: la quote copre H(nonce || H(corpo)).
pub fn qualifica(nonce: &[u8], corpo: &[u8; 32]) -> Option<[u8; 64]> {
    if nonce.len() != 64 {
        return None;
    }
    let mut dati = [0; 64];
    for (d, c) in dati.iter_mut().zip(nonce.chunks_exact(2)) {
        *d = cifra(c[0])? << 4 | cifra(c[1])?
    }
    dati[32..].copy_from_slice(corpo);
    Some(dati)
}

/// PCP_KEY_ATTESTATION_BLOB: sei numeri e tre parti, e le misure devono tornare esatte.
pub fn chiave_attestata_valida(blob: &[u8]) -> bool {
    let Some(testa) = blob.get(..24) else { return false };
    let [intestazione, attestazione, firma, chiave] = [8, 12, 16, 20].map(|i| u64::from(le32(&testa[i..])));
    le32(testa) == 0x5344_414B
        && intestazione >= 24
        && attestazione != 0
        && firma != 0
        && chiave != 0
        && intestazione + attestazione + firma + chiave == blob.len() as u64
}
