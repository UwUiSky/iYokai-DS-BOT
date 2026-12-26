//! ac_driver/rust/servizio/src/win/protocollo.rs
//! =============================================
//! Le strutture scambiate col driver: le stesse di `include/iyac_ioctl.h` (ABI 2), con le dimensioni controllate alla costruzione.
//! Funzioni coperte: D165, D187, D188, D189, D190
use super::Dati;

pub const ABI: u32 = 2;
/// Ultimo indice che il driver accetta.
pub const INDICE_MAX: u32 = 4096;

/// Una risposta del driver, con il codice della domanda che la chiede.
pub trait Risposta: Dati {
    const CODICE: u32;
    fn testa(&self) -> Testa;
}

const fn codice(funzione: u32, accesso: u32) -> u32 {
    0x8A1C << 16 | accesso << 14 | funzione << 2
}
const fn legge(funzione: u32) -> u32 {
    codice(funzione, 1)
}
pub const PROTEGGI: u32 = codice(0x905, 2);

macro_rules! strutture {
    ($($nome:ident $(= $codice:expr)?, $byte:expr, { $($campo:ident: $t:ty),* $(,)? })*) => {$(
        #[repr(C)]
        #[derive(Clone, Copy)]
        pub struct $nome { $(pub $campo: $t),* }
        const _: () = assert!(size_of::<$nome>() == $byte);
        // SAFETY: solo interi da 4 byte o meno, e la dimensione dice che non c'è riempimento.
        unsafe impl Dati for $nome {}
        $(impl Risposta for $nome {
            const CODICE: u32 = $codice;
            fn testa(&self) -> Testa { self.testa }
        })?
    )*};
}

strutture! {
    Testa, 8, { byte: u32, versione: u32 }
    U64, 8, { basso: u32, alto: u32 }

    PaginaIn, 16, { testa: Testa, da: u32, riservato: u32 }
    VersioneOut = legge(0x900), 24, { testa: Testa, maggiore: u32, minore: u32, correzione: u32, abi: u32 }
    SistemaOut = legge(0x901), 48, {
        testa: Testa, validi: u32, ci_opzioni: u32, dma_kernel: u32, secure_boot: u32, setup_mode: u32,
        debugger: u32, debugger_assente: u32, ci_stato: i32, dma_stato: i32, secure_boot_stato: i32,
    }
    Pci, 612, {
        flags: u32, bus: u32, indirizzo: u32, problema: u32, config_byte: u32,
        hwid: [u16; 128], classe: [u16; 40], config: [u8; 256],
    }
    PciOut = legge(0x902), 24 + 8 * 612, { testa: Testa, totale: u32, da: u32, n: u32, troncato: u32, voci: [Pci; 8] }
    Acpi, 44, { firma: u32, lunghezza: u32, flags: u32, sha256: [u8; 32] }
    FirmwareOut = legge(0x903), 64 + 64 * 44, {
        testa: Testa, flags: u32, smbios_byte: u32, smbios_sha256: [u8; 32],
        acpi_totale: u32, acpi_n: u32, dmar_flags: u32, ivrs_info: u32, tabelle: [Acpi; 64],
    }
    Modulo, 264, { dimensione: u32, nome_da: u32, percorso: [u8; 256] }
    ModuliOut = legge(0x904), 24 + 16 * 264, { testa: Testa, totale: u32, da: u32, n: u32, troncato: u32, voci: [Modulo; 16] }
    IntegritaOut = legge(0x906), 32, {
        testa: Testa, flags: u32, ob_stato: i32, pid: u32, aperture_processo: u32, aperture_thread: u32, ultimo_pid: u32,
    }
    AvvioOut = legge(0x907), 28, { testa: Testa, flags: u32, caricato: U64, adesso: U64 }
    EventiIn, 16, { testa: Testa, da: u32, riservato: u32 }
    Evento, 288, {
        seq: u32, tipo: u32, pid: u32, padre: u32, tempo: U64, dimensione: u32, flags: u32, percorso: [u16; 128],
    }
    EventiOut = legge(0x908), 48 + 8 * 288, {
        testa: Testa, flags: u32, prossimo: u32, persi: u32, n: u32, stato_processi: i32, stato_immagini: i32,
        immagini_saltate: u32, riservato: u32, adesso: U64, voci: [Evento; 8],
    }
    PciEstesoIn, 20, { testa: Testa, bus: u32, indirizzo: u32, riservato: u32 }
    PciEstesoOut = legge(0x909), 28 + 4096, {
        testa: Testa, flags: u32, bus: u32, indirizzo: u32, byte: u32, stato: i32, config: [u8; 4096],
    }
    SondaIn, 24, { testa: Testa, bus: u32, indirizzo: u32, flags: u32, riservato: u32 }
    SondaOut = legge(0x90A), 132, {
        testa: Testa, flags: u32, bus: u32, indirizzo: u32, bar_validi: u32,
        latenza_prima: u32, latenza_scritta: u32, latenza_dopo: u32, bar: [[u32; 4]; 6],
    }
    SmmOut = legge(0x90B), 664, {
        testa: Testa, flags: u32, core: u32, msr_validi: u32, famiglia: u32, modello: u32, smi: [U64; 64],
        boot_guard: U64, feature_control: U64, smrr_base: U64, smrr_mask: U64, hwcr: U64, smm_addr: U64, smm_mask: U64,
        smramc: u32, tsegmb: u32, bios_cntl_lpc: u32, bios_cntl_spi: u32, pm_base: u32, smi_en: u32, smi_sts: u32,
        pmt_porta: u32, pmt_tick: u32, kbc: u32, finestra_us: u32, finestra_tsc: U64, aperf: U64, mperf: U64,
    }
    CampioneIn, 20, { testa: Testa, durata_us: u32, soglia_us: u32, riservato: u32 }
    CoreBuchi, 76, { flags: u32, n: u32, persi: u32, buchi: [[u32; 2]; 8] }
    CampioneOut = legge(0x90C), 28 + 64 * 76, {
        testa: Testa, flags: u32, core: u32, durata_us: u32, soglia_us: u32, tsc_khz: u32, voci: [CoreBuchi; 64],
    }
    Errore, 16, { indice: u32, sid: u32, motivo: u32, flags: u32 }
    Unita, 300, {
        flags: u32, segmento: u32, stato: u32, controllo: u32, globale: u32, cap: U64,
        eventi_testa: u32, eventi_coda: u32, registri: u32, n: u32, errori: [Errore; 16],
    }
    IommuOut = legge(0x90D), 16 + 8 * 300, { testa: Testa, flags: u32, n: u32, unita: [Unita; 8] }
}

impl Testa {
    pub const fn di<T>() -> Self {
        Self { byte: size_of::<T>() as u32, versione: ABI }
    }
}
impl U64 {
    pub const fn v(self) -> u64 {
        (self.alto as u64) << 32 | self.basso as u64
    }
}
impl PaginaIn {
    pub const fn da(da: u32) -> Self {
        Self { testa: Testa::di::<Self>(), da, riservato: 0 }
    }
}
impl PciEstesoIn {
    pub const fn di(bus: u32, indirizzo: u32) -> Self {
        Self { testa: Testa::di::<Self>(), bus, indirizzo, riservato: 0 }
    }
}

pub const PCI_BUS: u32 = 0x01;
pub const PCI_INDIRIZZO: u32 = 0x02;
pub const PCI_HWID: u32 = 0x04;
pub const PCI_HA_DRIVER: u32 = 0x20;
pub const PCI_PROBLEMA: u32 = 0x40;
pub const PCI_CONFIG: u32 = 0x80;
