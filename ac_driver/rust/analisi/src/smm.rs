//! ac_driver/rust/analisi/src/smm.rs
//! =================================
//! Numeri della SMM: SMI nel tempo, buchi del TSC visti su tutti i core, registri di protezione del firmware. Le soglie sono
//! PROVVISORIE finché non ci sono prove su schede vere: il rapporto manda i numeri e il server confronta con PC uguali.
//! Fa il lavoro di `servizio/smm_analisi.c`. Funzioni coperte: SPEC D.18, D187, D237

/// Radice quadrata con il metodo di Newton: senza libreria standard non c'è `sqrt`.
fn radice(x: f64) -> f64 {
    if x <= 0.0 {
        return 0.0;
    }
    (0..60).fold(if x < 1.0 { 1.0 } else { x }, |y, _| 0.5 * (y + x / y))
}

const FINESTRA: usize = 60;
const REGOLARI_MIN: u32 = 20;

/// Il contatore delle SMI letto a intervalli.
#[derive(Clone)]
pub struct Contatore {
    ultimo: Option<(u64, u64)>,
    intervalli: u32,
    azzerati: u32,
    somma: u64,
    durata_ms: u64,
    massimo: u32,
    anello: [u32; FINESTRA],
    n: usize,
    testa: usize,
}

#[derive(Default)]
pub struct Riassunto {
    pub media_al_secondo: f64,
    pub massimo_al_secondo: f64,
    pub deviazione: f64,
    /// Deviazione diviso media, 0 se la media è 0.
    pub coefficiente: f64,
    pub intervalli: u32,
    /// Intervalli con almeno una SMI, tra gli ultimi.
    pub attivi: u32,
    pub azzerati: u32,
    /// Cadenza regolare e continua.
    pub regolare: bool,
}

impl Contatore {
    pub const NUOVO: Self = Self {
        ultimo: None,
        intervalli: 0,
        azzerati: 0,
        somma: 0,
        durata_ms: 0,
        massimo: 0,
        anello: [0; FINESTRA],
        n: 0,
        testa: 0,
    };

    pub fn aggiungi(&mut self, totale: u64, ms: u64) {
        let Some((prima, prima_ms)) = self.ultimo else {
            self.ultimo = Some((totale, ms));
            return;
        };
        if ms <= prima_ms {
            return; // l'orologio non è andato avanti
        }
        self.ultimo = Some((totale, ms));
        let Some(delta) = totale.checked_sub(prima) else {
            self.azzerati += 1; // contatore ripartito
            return;
        };
        let d = u32::try_from(delta).unwrap_or(u32::MAX);
        self.intervalli += 1;
        self.somma = self.somma.wrapping_add(delta);
        self.durata_ms = self.durata_ms.wrapping_add(ms - prima_ms);
        self.massimo = self.massimo.max(d);
        self.anello[self.testa] = d;
        self.testa = (self.testa + 1) % FINESTRA;
        self.n = FINESTRA.min(self.n + 1);
    }

    /// Quante se ne sono viste in tutto.
    pub fn viste(&self) -> u64 {
        self.somma
    }
    pub fn riassunto(&self) -> Riassunto {
        let mut r = Riassunto { intervalli: self.intervalli, azzerati: self.azzerati, ..Riassunto::default() };
        if self.durata_ms > 0 {
            r.media_al_secondo = self.somma as f64 * 1000.0 / self.durata_ms as f64;
            if self.intervalli > 0 {
                // Gli intervalli durano circa uguale: si divide per la durata media.
                r.massimo_al_secondo = f64::from(self.massimo) * 1000.0 / (self.durata_ms as f64 / f64::from(self.intervalli));
            }
        }
        if self.n == 0 {
            return r;
        }
        let (ultimi, n) = (&self.anello[..self.n], self.n as f64);
        let media = ultimi.iter().fold(0.0, |s, &v| s + f64::from(v)) / n;
        let scarti = ultimi.iter().fold(0.0, |s, &v| {
            let x = f64::from(v) - media;
            s + x * x
        });
        r.attivi = ultimi.iter().filter(|&&v| v > 0).count() as u32;
        r.deviazione = radice(scarti / n);
        r.coefficiente = if media > 0.0 { r.deviazione / media } else { 0.0 };
        // Quasi ogni intervallo ha SMI, in numero simile. Quelle normali sono poche e irregolari.
        r.regolare =
            self.n as u32 >= REGOLARI_MIN && r.attivi * 10 >= self.n as u32 * 8 && media >= 1.0 && r.coefficiente <= 0.35;
        r
    }
}

pub const BUCHI_PER_CORE: usize = 8;
pub const CORE_MAX: usize = 64;

/// Un buco nel tempo di un core: inizio e durata in microsecondi.
#[derive(Clone, Copy, Default)]
pub struct Buco {
    pub inizio_us: u32,
    pub durata_us: u32,
}

/// `visti`: i buchi contati, anche quelli oltre i primi `BUCHI_PER_CORE`. `valido`: il core ha misurato tutta la finestra.
#[derive(Clone, Copy, Default)]
pub struct Core {
    pub valido: bool,
    pub visti: u32,
    pub buchi: [Buco; BUCHI_PER_CORE],
}
impl Core {
    fn buchi(&self) -> &[Buco] {
        &self.buchi[..BUCHI_PER_CORE.min(self.visti as usize)]
    }
}

#[derive(Default)]
pub struct Buchi {
    pub core_validi: u32,
    pub totali: u32,
    /// Sullo stesso istante di quasi tutti i core: sono SMI (o l'hypervisor).
    pub globali: u32,
    /// Interruzioni normali.
    pub solo_un_core: u32,
    pub durata_max_us: u32,
    pub durata_tot_us: u32,
}

fn si_sovrappongono(a: &Buco, b: &Buco) -> bool {
    const TOLLERANZA_US: u64 = 2; // i core non leggono nello stesso nanosecondo
    let fine = |x: &Buco| u64::from(x.inizio_us) + u64::from(x.durata_us) + TOLLERANZA_US;
    u64::from(a.inizio_us) < fine(b) && u64::from(b.inizio_us) < fine(a)
}

pub fn buchi(core: &[Core]) -> Buchi {
    let validi = || core.iter().take(CORE_MAX).filter(|c| c.valido);
    let mut r = Buchi { core_validi: validi().count() as u32, ..Buchi::default() };
    r.totali = validi().fold(0, |n, c| n.saturating_add(c.visti));
    if r.core_validi < 2 {
        return r; // con un solo core non si distingue una SMI da un'interruzione
    }
    let necessari = (r.core_validi * 9).div_ceil(10);
    for buco in validi().next().map_or(&[][..], Core::buchi) {
        let vedono = validi().filter(|c| c.buchi().iter().any(|b| si_sovrappongono(buco, b))).count() as u32;
        if vedono >= necessari {
            r.globali += 1;
            r.durata_tot_us = r.durata_tot_us.saturating_add(buco.durata_us);
            r.durata_max_us = r.durata_max_us.max(buco.durata_us);
        }
    }
    r.solo_un_core = r.totali.saturating_sub(r.globali * r.core_validi);
    r
}

/// Registri di protezione: `None` se non si sono letti.
#[derive(Default)]
pub struct Registri {
    pub intel: bool,
    pub amd: bool,
    pub boot_guard: Option<u64>,
    pub feature_control: Option<u64>,
    pub smrr_mask: Option<u64>,
    pub hwcr: Option<u64>,
    pub smramc: Option<u32>,
    pub bios_cntl: Option<u32>,
    pub smi_en: Option<u32>,
}

pub const P_BIOS_SCRIVIBILE: u32 = 0x0001;
pub const P_BIOS_SENZA_BLE: u32 = 0x0002;
pub const P_BIOS_SENZA_SMM_BWP: u32 = 0x0004;
pub const P_SMRAM_APERTA: u32 = 0x0008;
pub const P_SMRAM_NON_BLOCCATA: u32 = 0x0010;
pub const P_SMRAM_NON_ATTIVA: u32 = 0x0020;
pub const P_FEATURE_NON_BLOCCATA: u32 = 0x0040;
pub const P_CODE_CHECK_SPENTO: u32 = 0x0080;
pub const P_SMRR_NON_ATTIVO: u32 = 0x0100;
/// Il processore supporta Boot Guard ma non verifica l'avvio.
pub const P_BOOT_GUARD_SPENTO: u32 = 0x0200;
pub const P_AMD_NON_BLOCCATA: u32 = 0x0400;
pub const P_SMI_TIMER_SW: u32 = 0x0800;
pub const P_SMI_PERIODICHE: u32 = 0x1000;
/// SMI dalla porta 0xB2: normale sulle schede con programmi del produttore.
pub const P_SMI_APM: u32 = 0x2000;
pub const P_SMI_USB_LEGACY: u32 = 0x4000;

pub const NOMI: [(u32, &str); 15] = [
    (P_BIOS_SCRIVIBILE, "bios_scrivibile"),
    (P_BIOS_SENZA_BLE, "bios_senza_blocco_scrittura"),
    (P_BIOS_SENZA_SMM_BWP, "bios_senza_smm_bwp"),
    (P_SMRAM_APERTA, "smram_aperta"),
    (P_SMRAM_NON_BLOCCATA, "smram_non_bloccata"),
    (P_SMRAM_NON_ATTIVA, "smram_non_attiva"),
    (P_FEATURE_NON_BLOCCATA, "smm_feature_non_bloccata"),
    (P_CODE_CHECK_SPENTO, "smm_code_check_spento"),
    (P_SMRR_NON_ATTIVO, "smrr_non_attivo"),
    (P_BOOT_GUARD_SPENTO, "boot_guard_spento"),
    (P_AMD_NON_BLOCCATA, "smm_non_bloccata_amd"),
    (P_SMI_TIMER_SW, "smi_timer_software"),
    (P_SMI_PERIODICHE, "smi_periodiche"),
    (P_SMI_APM, "smi_da_porta_b2"),
    (P_SMI_USB_LEGACY, "smi_usb_legacy"),
];

/// Maschera di protezioni che mancano. Un registro non letto non è mai una colpa.
pub fn protezioni(r: &Registri) -> u32 {
    let se = |vero: bool, bit: u32| if vero { bit } else { 0 };
    let mut p = 0;
    if r.intel {
        p |= r.bios_cntl.map_or(0, |v| {
            se(v & 0x01 != 0, P_BIOS_SCRIVIBILE) | se(v & 0x02 == 0, P_BIOS_SENZA_BLE) | se(v & 0x20 == 0, P_BIOS_SENZA_SMM_BWP)
        });
        p |= r.smramc.map_or(0, |v| {
            se(v & 0x40 != 0, P_SMRAM_APERTA) | se(v & 0x10 == 0, P_SMRAM_NON_BLOCCATA) | se(v & 0x08 == 0, P_SMRAM_NON_ATTIVA)
        });
        p |= r.feature_control.map_or(0, |v| se(v & 1 == 0, P_FEATURE_NON_BLOCCATA) | se(v & 4 == 0, P_CODE_CHECK_SPENTO));
        p |= r.smrr_mask.map_or(0, |v| se(v & 0x800 == 0, P_SMRR_NON_ATTIVO));
        // MSR 0x13A: bit 32 = il processore supporta Boot Guard, bit 5 = avvio verificato.
        p |= r.boot_guard.map_or(0, |v| se(v >> 32 & 1 != 0 && v & 0x20 == 0, P_BOOT_GUARD_SPENTO));
    }
    if r.amd {
        p |= r.hwcr.map_or(0, |v| se(v & 1 == 0, P_AMD_NON_BLOCCATA));
    }
    p | r.smi_en.map_or(0, |v| {
        se(v & 1 << 6 != 0, P_SMI_TIMER_SW)
            | se(v & 1 << 14 != 0, P_SMI_PERIODICHE)
            | se(v & 1 << 5 != 0, P_SMI_APM)
            | se(v & (1 << 3 | 1 << 17) != 0, P_SMI_USB_LEGACY)
    })
}
