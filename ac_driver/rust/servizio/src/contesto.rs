//! ac_driver/rust/servizio/src/contesto.rs
//! =======================================
//! Lo stato di una sessione del servizio e i fili che la seguono: si accendono con lei e si fermano prima di lasciare il driver.
//! Funzioni coperte: D188
use crate::elenco::Elenco;
use crate::torneo::Sfida;
use crate::win::cripto::{Firma, cancella_chiave_vecchia};
use crate::win::driver;
use crate::win::filo::{Blocco, Evento, Filo};
use crate::win::sistema::tick;
use crate::{avvio, dma, eventi, input, manomissione, overlay, pcie, smm, tpm};
use alloc::vec::Vec;

#[derive(Default)]
pub struct Contesto {
    pub elenco: Elenco,
    /// La chiave del torneo: nasce con il comando SESSIONE.
    pub firma: Option<Firma>,
    pub sfida: Sfida,
    pub inizio: u64,
    pub ultima: u64,
    pub finito: bool,
    /// L'avviso di manomissione già pronto: i segreti non ci sono più.
    pub avviso: Option<Vec<u8>>,
}

static FILI: Blocco<Vec<Filo>> = Blocco::nuovo(Vec::new());

/// Ogni 5 secondi ciò che si deve seguire nel tempo. Non decide nulla: legge e accumula.
fn campiona(ferma: &Evento) {
    while ferma.passa(5000) {
        eventi::aggiorna();
        overlay::campiona();
        pcie::campiona();
        avvio::vigila();
    }
}

impl Contesto {
    /// `None`: il driver non c'è, niente sessione.
    pub fn apri() -> Option<Self> {
        let ora = tick();
        let mut c = Self::default();
        (c.inizio, c.ultima) = (ora, ora);
        // Prima di tutto si guarda se stesso. Se è manomesso non ha ancora segreti: il resto funziona, così nessuno resta bloccato.
        manomissione::controlla(&mut c, true, None);
        if !avvio::driver_avvia() {
            return None;
        }
        driver::proteggi(); // se non riesce il rapporto lo dirà
        cancella_chiave_vecchia();
        let fili = [campiona, smm::segui, input::segui, dma::segui];
        FILI.con(|f| *f = fili.into_iter().filter_map(Filo::avvia).collect());
        Some(c)
    }
}
/// Ferma i fili: dopo, il driver si può chiudere.
pub fn ferma_fili() {
    drop(FILI.con(core::mem::take));
}
impl Drop for Contesto {
    fn drop(&mut self) {
        ferma_fili();
        eventi::libera();
        overlay::libera();
        avvio::driver_ferma();
        self.firma = None;
        tpm::chiudi();
    }
}
