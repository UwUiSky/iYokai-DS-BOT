//! ac_driver/rust/analisi/src/dma.rs
//! =================================
//! Errori dell'IOMMU confrontati nel tempo e identità delle schede di rete (come `servizio/dma_analisi.c`).
//! Funzioni coperte: SPEC D.18, D190, D237

/// 8 unità per 16 registri.
pub const ERRORI_MAX: usize = 128;

#[derive(Clone, Copy, PartialEq, Eq, Default)]
pub struct Errore {
    pub unita: u32,
    pub indice: u32,
    pub sid: u32,
    pub motivo: u32,
}

#[derive(Clone, Copy)]
pub struct Foto {
    n: usize,
    e: [Errore; ERRORI_MAX],
}
impl Foto {
    pub const VUOTA: Self = Self { n: 0, e: [Errore { unita: 0, indice: 0, sid: 0, motivo: 0 }; ERRORI_MAX] };
    pub fn aggiungi(&mut self, e: Errore) {
        if let Some(posto) = self.e.get_mut(self.n) {
            *posto = e;
            self.n += 1
        }
    }
    pub fn errori(&self) -> &[Errore] {
        &self.e[..self.n]
    }
}

/// Errori presenti in `prima` che in `dopo` non ci sono più. Al contrario: quelli nuovi.
pub fn spariti(prima: &Foto, dopo: &Foto) -> u32 {
    prima.errori().iter().filter(|e| !dopo.errori().contains(e)).count() as u32
}

/// Errori spariti senza nessuna voce WHEA nuova: qualcuno li ha cancellati. Se Windows ha scritto, li ha gestiti lui.
pub fn cancellati_senza_whea(prima: &Foto, dopo: &Foto, whea_prima: u64, whea_dopo: u64) -> u32 {
    if whea_prima == whea_dopo { spariti(prima, dopo) } else { 0 }
}

/// Tra due letture, da 20 a 119 secondi.
pub fn attesa_secondi(casuale: u32) -> u32 {
    20 + casuale % 100
}

/// Il costruttore di un DSN: i 24 bit alti dell'EUI-64.
pub fn dsn_oui(alto: u32) -> u32 {
    alto >> 8
}
pub fn dsn_vuoto(basso: u32, alto: u32) -> bool {
    matches!((basso, alto), (0, 0) | (u32::MAX, u32::MAX))
}
pub fn mac_oui(mac: &[u8; 6]) -> u32 {
    u32::from_be_bytes([0, mac[0], mac[1], mac[2]])
}
pub fn mac_locale(mac: &[u8; 6]) -> bool {
    mac[0] & 2 != 0
}
/// Né vuoto, né broadcast, né multicast.
pub fn mac_valido(mac: &[u8; 6]) -> bool {
    *mac != [0; 6] && mac[0] & 1 == 0
}
/// Il DSN di una scheda di rete di solito è il MAC con FF FE (o FF FF) in mezzo.
pub fn dsn_da_mac(basso: u32, alto: u32, mac: &[u8; 6]) -> bool {
    alto == mac_oui(mac) << 8 | 0xFF
        && basso >> 24 >= 0xFE
        && basso & 0xFF_FFFF == u32::from_be_bytes([0, mac[3], mac[4], mac[5]])
}
