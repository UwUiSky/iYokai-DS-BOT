//! ac_driver/rust/servizio/src/manomissione.rs
//! ===========================================
//! Il servizio guarda se stesso: un debugger agganciato a lui o il suo codice cambiato in memoria sono una manomissione. Reazione
//! unica: l'avviso per lo staff si firma una volta, poi chiave di firma, AIK del TPM e sfida si azzerano, e il servizio si ferma
//! dopo averlo consegnato. Nessun file toccato, nessun ban, nessuna decisione (D164, D190, D210, D213).
//! Funzioni coperte: anti-manomissione del servizio
use crate::contesto::Contesto;
use crate::json::{Json, Segnali, hex};
use crate::nomi::E_MANOMESSO;
use crate::win::cripto::Firma;
use crate::win::{se_stesso, sistema};
use alloc::vec::Vec;
use core::sync::atomic::{AtomicU32, Ordering};
use iyac_analisi::autocontrollo::{Esito, INTEGRITA, segnali};

/// Gli indizi trovati: non si tolgono più fino alla fine del processo.
static INDIZI: AtomicU32 = AtomicU32::new(0);
pub const GENERICO: &[u8] = br#"{"errore":"servizio_manomesso"}"#;

pub fn manomesso() -> bool {
    INDIZI.load(Ordering::SeqCst) != 0
}

/// Il testo da firmare seguito da firma, chiave e fornitore, come nel rapporto.
pub fn coda_firmata(j: &mut Json, firma: &Firma, f: &[u8; 64]) {
    j.grezzo("\nFIRMA ");
    j.grezzo(hex(f));
    j.grezzo("\nCHIAVE ");
    j.grezzo(hex(&firma.pubblica));
    j.grezzo("\nFORNITORE ");
    j.grezzo(firma.fornitore());
    j.grezzo("\n");
}

fn avviso(indizi: u32, firma: Option<&Firma>, nonce: Option<&[u8]>) -> Vec<u8> {
    let mut j = Json::nuovo(1535);
    j.grezzo("{");
    j.c("errore", "servizio_manomesso");
    j.c("codice", E_MANOMESSO);
    j.c("ora_unix", sistema::ora_unix());
    if let Some(n) = nonce {
        j.c("nonce", n);
    }
    j.li("segnali", |j| segnali(indizi).for_each(|s| j.voce(s)));
    j.grezzo("}");
    if let Some(firma) = firma
        && let Some(f) = firma.firma(j.testo())
    // l'ultima firma: poi la chiave muore
    {
        coda_firmata(&mut j, firma, &f);
    }
    if j.troppo { GENERICO.to_vec() } else { j.testo().to_vec() }
}

/// Misura (il codice solo se `integrita`). Alla prima manomissione prepara l'avviso e azzera ogni segreto.
pub fn controlla(c: &mut Contesto, integrita: bool, nonce: Option<&[u8]>) -> bool {
    let mut trovati = se_stesso::debugger();
    if integrita && se_stesso::codice() == Esito::Diversa {
        trovati |= INTEGRITA;
    }
    let prima = INDIZI.fetch_or(trovati, Ordering::SeqCst);
    if trovati != 0 && c.avviso.is_none() {
        c.avviso = Some(avviso(prima | trovati, c.firma.as_ref(), nonce));
        c.firma = None;
        crate::tpm::chiudi();
        c.sfida.azzera();
    }
    c.avviso.is_some()
}
pub fn metti_segnali(s: &mut Segnali) {
    segnali(INDIZI.load(Ordering::SeqCst)).for_each(|n| s.metti(n));
}
