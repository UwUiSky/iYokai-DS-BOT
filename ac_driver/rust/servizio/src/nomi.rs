//! ac_driver/rust/servizio/src/nomi.rs
//! ===================================
//! Nomi, tetti e codici d'errore del servizio: gli stessi di `servizio/iyac_servizio.h`.
//! Funzioni coperte: D188, D197, D210
pub const SERVIZIO: &[u16] = larga!("iYokaiAC");
pub const DRIVER: &[u16] = larga!("iYokaiAcDrv");
pub const PIPE: &[u16] = larga!(r"\\.\pipe\iyokai-ac");

/// La nostra chiave di registro e i suoi valori.
pub const CHIAVE: &[u16] = larga!(r"SOFTWARE\iYokai\AC");
pub const DESKTOP_EXE: &[u16] = larga!("DesktopExe");
pub const TORNEO_APERTO: &[u16] = larga!("TorneoAperto");
pub const TORNEO_SCADENZA: &[u16] = larga!("TorneoScadenza");
pub const TORNEO_FIRMATO: &[u16] = larga!("TorneoFirmato");
pub const RIAVVIO_RINVII: &[u16] = larga!("RiavvioRinvii");
pub const RIAVVIO_FORZATO: &[u16] = larga!("RiavvioForzato");
pub const ELENCO_DATA: &[u16] = larga!("ElencoData");

pub const SESSIONE_MAX_MS: u64 = 8 * 3_600_000;
pub const FERMO_MAX_MS: u64 = 15 * 60_000;
pub const RICHIESTA_MAX: usize = 70 * 1024;
pub const RAPPORTO_MAX: usize = 1 << 20;
/// Il driver è «partito con Windows» se si è caricato entro questi secondi dall'accensione del kernel.
pub const AVVIO_ENTRO_S: u64 = 90;

pub const E_TORNEO_CHIUSO: u32 = 0x2000_0001;
pub const E_RINVIO_USATO: u32 = 0x2000_0002;
/// Il driver è già partito con Windows: niente riavvio forzato.
pub const E_RIAVVIO_INUTILE: u32 = 0x2000_0003;
pub const E_SENZA_SEGRETO: u32 = 0x2000_0004;
pub const E_TORNEO_DIVERSO: u32 = 0x2000_0005;
pub const E_NON_AUTORIZZATO: u32 = 0x2000_0006;
pub const E_NON_CONSOLE: u32 = 0x2000_0007;
/// Chiave pubblica del server non configurata in questa build.
pub const E_CHIAVE_TORNEO: u32 = 0x2000_0008;
pub const E_MANOMESSO: u32 = 0x2000_0009;
