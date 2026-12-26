//! ac_driver/rust/servizio/src/smm.rs
//! ==================================
//! Tracce di un cheat nel firmware: conteggio delle SMI nel tempo, tempo rubato, registri di protezione letti dal driver, WSMT,
//! protezioni di Windows, processi col privilegio sulle variabili UEFI e i NOMI di quelle variabili. Solo a torneo aperto; si
//! riferiscono fatti. Mai la memoria di altri processi, mai scritture di variabili UEFI.
//! Funzioni coperte: D187
use crate::avvio::torneo_aperto;
use crate::eventi::senza_utente;
use crate::json::{Json, Larga, Segnali, bit};
use crate::win::filo::{Blocco, Evento};
use crate::win::protocollo::{CampioneIn, CampioneOut, SmmOut, Testa};
use crate::win::{driver, file, inizia, larghi, processi, sistema::tick, uefi, wmi};
use alloc::boxed::Box;
use alloc::vec::Vec;
use iyac_analisi::smm::{self as an, BUCHI_PER_CORE, Buco, Contatore, Core, Registri};
use iyac_analisi::testi::le32;

const PASSO_MS: u32 = 1000;
const MISURA_OGNI_MS: u64 = 30_000;
const UEFI_OGNI_MS: u64 = 120_000;
const UEFI_NOTE_MAX: usize = 2048;
const UEFI_ELENCO_MAX: usize = 300;
const UEFI_NUOVE_MAX: usize = 16;
const UEFI_NOME_MAX: usize = 48;
const PRIVILEGIATI_MAX: usize = 32;

/// Bit di `SmmOut::flags`.
mod f {
    pub const INTEL: u32 = 0x0001;
    pub const AMD: u32 = 0x0002;
    pub const HYPERVISOR: u32 = 0x0004;
    pub const SMI_VALIDE: u32 = 0x0008;
    pub const CON_PRESTAZIONI: u32 = 0x0010;
    pub const OCCUPATO: u32 = 0x0020;
    pub const PCI: u32 = 0x0040;
    pub const SMI_EN: u32 = 0x0080;
    pub const BASE_ACPI: u32 = 0x0100;
    pub const TIMER: u32 = 0x0200;
    pub const APERF: u32 = 0x0400;
    pub const KBC: u32 = 0x0800;
}
/// Bit di `SmmOut::msr_validi`.
mod msr {
    pub const BOOT_GUARD: u32 = 0x0001;
    pub const FEATURE: u32 = 0x0002;
    pub const SMRR_MASK: u32 = 0x0008;
    pub const HWCR: u32 = 0x0010;
}
const CORE_IN_RITARDO: u32 = 0x01;
const CORE_FINITO: u32 = 0x02;

/// L'insieme dei nomi delle variabili UEFI: si confrontano le impronte, l'ordine non conta.
struct Nomi {
    prime: Vec<u64>,
    firma: u64,
    cambi: u32,
}
struct Stato {
    smi: Contatore,
    ultimo: Option<Box<SmmOut>>,
    letture: u32,
    fallite: u32,
    misure: u32,
    misure_fallite: u32,
    core_validi: u32,
    globali_ultima: u32,
    globali: u32,
    durata_max: u32,
    durata_tot: u32,
    tsc_khz: u32,
    uefi: Option<Nomi>,
}
const NUOVO: Stato = Stato {
    smi: Contatore::NUOVO,
    ultimo: None,
    letture: 0,
    fallite: 0,
    misure: 0,
    misure_fallite: 0,
    core_validi: 0,
    globali_ultima: 0,
    globali: 0,
    durata_max: 0,
    durata_tot: 0,
    tsc_khz: 0,
    uefi: None,
};
static STATO: Blocco<Stato> = Blocco::nuovo(NUOVO);

/// Una variabile UEFI: GUID e nome (UTF-16, byte come arrivano).
struct Variabile<'a> {
    guid: &'a [u8],
    nome: &'a [u8],
}
impl Variabile<'_> {
    /// FNV-1a a 64 bit di GUID e nome.
    fn impronta(&self) -> u64 {
        let somma = |h: u64, &b: &u8| (h ^ u64::from(b)).wrapping_mul(0x100_0000_01B3);
        self.guid.iter().chain(self.nome).fold(0xCBF2_9CE4_8422_2325, somma)
    }
    fn guid(&self) -> Vec<u16> {
        let g = self.guid;
        let (a, b, c) = (le32(g), le32(&g[4..]) & 0xFFFF, le32(&g[4..]) >> 16);
        let coda = g[10..].iter().fold(alloc::string::String::new(), |t, b| scritto!("{t}{b:02X}"));
        larghi(&scritto!("{{{a:08X}-{b:04X}-{c:04X}-{:02X}{:02X}-{coda}}}", g[8], g[9]))
    }
}
/// Ogni voce dice dove sta la successiva (0 = ultima); si resta sempre dentro il blocco.
fn variabili(b: &[u8]) -> impl Iterator<Item = Variabile<'_>> {
    const TESTA: usize = 4 + 16;
    const NOME_MAX: usize = 2048;
    let mut resto = Some(b);
    core::iter::from_fn(move || {
        let v = resto.take()?;
        let avanti = le32(v.get(..TESTA)?) as usize;
        let voce = v.get(..if avanti == 0 { v.len() } else { avanti })?;
        let nome = voce.get(TESTA..)?;
        resto = if avanti == 0 { None } else { v.get(avanti..) };
        let nome = &nome[..nome.len().min(NOME_MAX)];
        let fino = nome.as_chunks::<2>().0.iter().take_while(|c| **c != [0, 0]).count();
        Some(Variabile { guid: &v[4..TESTA], nome: &nome[..2 * fino] })
    })
}

impl Stato {
    fn contatori(&mut self) {
        let Some(o) = driver::leggi::<SmmOut>() else {
            self.fallite += 1;
            return;
        };
        self.letture += 1;
        let Some(core) = o.smi.get(..o.core as usize) else { return };
        if o.flags & f::SMI_VALIDE != 0 {
            // Le SMI fermano tutti i core: il contatore è lo stesso su ognuno, si prende il più alto.
            self.smi.aggiungi(core.iter().map(|v| v.v()).max().unwrap_or(0), tick());
        }
        self.ultimo = Some(o);
    }
    fn buchi(&mut self) {
        let domanda = CampioneIn { testa: Testa::di::<CampioneIn>(), durata_us: 0, soglia_us: 0, riservato: 0 };
        let r = driver::leggi_con::<_, CampioneOut>(&domanda);
        let Some((r, voci)) = r.as_ref().and_then(|r| Some((r, r.voci.get(..r.core as usize)?))) else {
            self.misure_fallite += 1;
            return;
        };
        let core: Vec<Core> = voci
            .iter()
            .map(|c| Core {
                valido: c.flags & (CORE_FINITO | CORE_IN_RITARDO) == CORE_FINITO,
                visti: c.n.min(BUCHI_PER_CORE as u32),
                buchi: c.buchi.map(|[inizio_us, durata_us]| Buco { inizio_us, durata_us }),
            })
            .collect();
        let b = an::buchi(&core);
        self.misure += 1;
        self.core_validi = b.core_validi;
        self.globali_ultima = b.globali;
        self.globali += b.globali;
        self.durata_tot = self.durata_tot.wrapping_add(b.durata_tot_us);
        self.durata_max = self.durata_max.max(b.durata_max_us);
        self.tsc_khz = r.tsc_khz;
    }
    fn nomi(&mut self) {
        let Some(b) = uefi::variabili() else { return };
        let mut prime: Vec<u64> = variabili(&b).map(|v| v.impronta()).collect();
        let firma = prime.iter().fold(0, |f, h| f ^ h);
        match &mut self.uefi {
            Some(n) => {
                n.cambi += u32::from(n.firma != firma);
                n.firma = firma;
            }
            None => {
                prime.truncate(UEFI_NOTE_MAX);
                self.uefi = Some(Nomi { prime, firma, cambi: 0 });
            }
        }
    }
}

/// Fuori dal torneo non si legge nulla.
pub fn segui(ferma: &Evento) {
    let (mut misura, mut nomi) = (None, None);
    let tocca = |ultima: &mut Option<u64>, ogni: u64, ora: u64| {
        let si = ultima.is_none_or(|u| ora - u >= ogni);
        if si {
            *ultima = Some(ora);
        }
        si
    };
    while ferma.passa(PASSO_MS) {
        if !torneo_aperto() {
            continue;
        }
        let ora = tick();
        STATO.con(|s| {
            s.contatori();
            if tocca(&mut misura, MISURA_OGNI_MS, ora) {
                s.buchi();
            }
            if tocca(&mut nomi, UEFI_OGNI_MS, ora) {
                s.nomi();
            }
        });
    }
    STATO.con(|s| *s = NUOVO); // fine della sessione: si dimentica tutto
}

fn registri(o: &SmmOut) -> Registri {
    let msr = |bit: u32, v: u64| (o.msr_validi & bit != 0).then_some(v);
    let letto = |v: u32| (v != u32::MAX).then_some(v);
    Registri {
        intel: o.flags & f::INTEL != 0,
        amd: o.flags & f::AMD != 0,
        boot_guard: msr(msr::BOOT_GUARD, o.boot_guard.v()),
        feature_control: msr(msr::FEATURE, o.feature_control.v()),
        smrr_mask: msr(msr::SMRR_MASK, o.smrr_mask.v()),
        hwcr: msr(msr::HWCR, o.hwcr.v()),
        smramc: letto(o.smramc).filter(|_| o.flags & f::PCI != 0),
        // Prima il controller SPI (dopo Skylake), poi l'LPC.
        bios_cntl: letto(o.bios_cntl_spi).or(letto(o.bios_cntl_lpc)),
        smi_en: (o.flags & f::SMI_EN != 0).then_some(o.smi_en),
    }
}

impl Stato {
    fn scrivi(&self, j: &mut Json, o: &SmmOut, s: &mut Segnali) {
        let ha = |bit: u32| o.flags & bit != 0;
        j.og("cpu", |j| {
            j.c(
                "produttore",
                if ha(f::INTEL) {
                    "intel"
                } else if ha(f::AMD) {
                    "amd"
                } else {
                    "altro"
                },
            );
            j.c("famiglia", o.famiglia);
            j.c("modello", o.modello);
            j.c("hypervisor", ha(f::HYPERVISOR));
            j.c("core", o.core);
        });
        let r = self.smi.riassunto();
        let mille = |v: f64| (v * 1000.0) as u64;
        j.og("smi", |j| {
            j.c("contatore_valido", ha(f::SMI_VALIDE));
            j.c("con_contatore_prestazioni", ha(f::CON_PRESTAZIONI));
            j.c("contatore_occupato", ha(f::OCCUPATO));
            j.c("totale_viste", self.smi.viste());
            j.c("media_al_secondo_x1000", mille(r.media_al_secondo));
            j.c("massimo_al_secondo_x1000", mille(r.massimo_al_secondo));
            j.c("deviazione_x1000", mille(r.deviazione));
            j.c("coefficiente_x1000", mille(r.coefficiente));
            j.c("intervalli", r.intervalli);
            j.c("intervalli_con_smi", r.attivi);
            j.c("contatore_azzerato", r.azzerati);
            j.c("regolare", r.regolare);
            j.c("letture", self.letture);
            j.c("letture_fallite", self.fallite);
        });
        s.se(!ha(f::SMI_VALIDE), "smi_non_contate");
        s.se(r.regolare, "smi_regolari_e_continue");
        j.og("buchi", |j| {
            j.c("misure", self.misure);
            j.c("misure_fallite", self.misure_fallite);
            j.c("core_validi", self.core_validi);
            j.c("globali_ultima", self.globali_ultima);
            j.c("globali_totali", self.globali);
            j.c("lunghezza_max_us", self.durata_max);
            j.c("lunghezza_tot_us", self.durata_tot);
            j.c("tsc_khz", self.tsc_khz);
        });
        s.se(self.misure == 0, "tempo_rubato_non_misurato");
        s.se(self.globali != 0, "buchi_su_tutti_i_core");

        let reg = registri(o);
        let protezioni = an::protezioni(&reg);
        an::NOMI.iter().for_each(|n| s.se(protezioni & n.0 != 0, n.1));
        j.og("registri", |j| {
            j.c("msr_letti", o.msr_validi);
            j.c("boot_guard", o.boot_guard.v());
            j.c("smm_feature_control", o.feature_control.v());
            j.c("smrr_mask", o.smrr_mask.v());
            j.c("amd_hwcr", o.hwcr.v());
            j.c("host_smramc", reg.smramc);
            j.c("bios_cntl", reg.bios_cntl);
            j.c("smi_en", reg.smi_en);
            j.c("pm_base", o.pm_base);
            j.c("protezioni", bit(protezioni, &an::NOMI));
        });
        j.og("tempo_secondario", |j| {
            let se = |bit: u32, v: u64| ha(bit).then_some(v);
            j.c("timer_acpi", ha(f::TIMER));
            j.c("pmt_ticks", se(f::TIMER, o.pmt_tick.into()));
            j.c("tsc_ticks", se(f::TIMER, o.finestra_tsc.v()));
            j.c("finestra_us", o.finestra_us);
            j.c("aperf", se(f::APERF, o.aperf.v()));
            j.c("mperf", se(f::APERF, o.mperf.v()));
            j.c("kbc_0x64", se(f::KBC, o.kbc.into()));
        });
        j.c("base_acpi_confermata", ha(f::BASE_ACPI));
    }
}

fn scrivi_wsmt(j: &mut Json, s: &mut Segnali) {
    let bandiere = uefi::wsmt().map(|t| le32(&t[36..]));
    j.og("wsmt", |j| {
        j.c("presente", bandiere.is_some());
        if let Some(b) = bandiere {
            j.c("buffer_fissi", b & 1 != 0);
            j.c("puntatori_annidati", b & 2 != 0);
            j.c("risorse_di_sistema", b & 4 != 0);
        }
    });
    s.se(bandiere.is_none(), "wsmt_assente");
    s.se(bandiere.is_some_and(|b| b & 7 != 7), "wsmt_incompleto");
}
fn scrivi_device_guard(j: &mut Json, s: &mut Segnali) {
    let d = wmi::device_guard();
    j.og("device_guard", |j| {
        j.c("letto", d.is_some());
        if let Some(d) = &d {
            j.c("vbs", d.vbs);
            j.c("hvci", d.ha(2));
            j.c("secure_launch", d.ha(3));
            j.c("smm_misurata", d.ha(4));
        }
    });
    s.se(d.is_none(), "device_guard_non_letto");
    s.se(d.as_ref().is_some_and(|d| !d.ha(3)), "secure_launch_spento");
    s.se(d.as_ref().is_some_and(|d| !d.ha(4)), "protezione_smm_windows_spenta");
}
fn scrivi_privilegiati(j: &mut Json, s: &mut Segnali) {
    let pronti =
        file::cartella_windows().and_then(|w| Some((w, processi::con_privilegio(larga!("SeSystemEnvironmentPrivilege"))?)));
    let Some((windows, processi)) = pronti else {
        j.li("privilegio_uefi", |_| {});
        s.metti("processi_privilegio_uefi_non_letti");
        return;
    };
    let windows = crate::win::unisci(&[&windows, larga!(r"\")]);
    let di_windows = |p: &processi::Processo| inizia(&p.percorso, &windows);
    s.se(!processi.iter().all(di_windows), "privilegio_uefi_in_programma_esterno");
    j.li("privilegio_uefi", |j| {
        for p in processi.iter().take(PRIVILEGIATI_MAX) {
            j.og_voce(|j| {
                j.c("pid", p.pid);
                j.c("nome", Larga(&p.nome[..p.nome.len().min(64)]));
                j.c("percorso", Larga(&senza_utente(&p.percorso)));
                j.c("di_windows", di_windows(p));
            });
        }
    });
    j.c("privilegio_uefi_totale", processi.len());
}
fn scrivi_uefi(j: &mut Json, s: &mut Segnali) {
    let (prime, cambi) = STATO.con(|s| s.uefi.as_ref().map(|n| (n.prime.clone(), n.cambi))).unzip();
    let cambi = cambi.unwrap_or(0);
    let blocco = uefi::variabili();
    s.se(blocco.is_none(), "variabili_uefi_non_lette");
    s.se(blocco.is_some() && cambi != 0, "variabili_uefi_cambiate_in_sessione");
    j.og("uefi", |j| {
        j.c("letto", blocco.is_some());
        let Some(b) = blocco else { return };
        let totale = variabili(&b).count();
        let mut nuove = 0;
        j.c("totale", totale);
        j.c("cambi_nella_sessione", cambi);
        j.li("variabili", |j| {
            for v in variabili(&b).take(UEFI_ELENCO_MAX) {
                let nuova = prime.as_ref().is_some_and(|p| !p.contains(&v.impronta()));
                let nome: Vec<u16> =
                    v.nome.as_chunks::<2>().0.iter().take(UEFI_NOME_MAX).map(|&c| u16::from_le_bytes(c)).collect();
                j.og_voce(|j| {
                    j.c("guid", Larga(&v.guid()));
                    j.c("nome", Larga(&nome));
                    if nuova && nuove < UEFI_NUOVE_MAX {
                        j.c("nuova", true);
                    }
                });
                nuove += usize::from(nuova);
            }
        });
        j.c("nuove_dopo_l_avvio", nuove);
        j.c("troncato", totale > UEFI_ELENCO_MAX);
    });
}

pub fn scrivi(j: &mut Json, s: &mut Segnali) {
    if !torneo_aperto() {
        j.og("smm", |j| {
            j.c("letto", false);
            j.c("fuori_torneo", true);
        });
        return;
    }
    STATO.con(|st| {
        j.og("smm", |j| {
            j.c("letto", st.ultimo.is_some());
            match &st.ultimo {
                Some(o) => st.scrivi(j, o, s),
                None => s.metti("firmware_smm_non_letto"),
            }
        });
    });
    scrivi_wsmt(j, s);
    scrivi_device_guard(j, s);
    scrivi_privilegiati(j, s);
    scrivi_uefi(j, s);
}
