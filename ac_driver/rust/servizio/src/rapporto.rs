//! ac_driver/rust/servizio/src/rapporto.rs
//! =======================================
//! Raccoglie i dati, li confronta con l'elenco firmato e scrive il rapporto JSON con i segnali trovati. Il rapporto RIFERISCE: non
//! blocca e non decide nulla, decidono i moderatori.
//! Funzioni coperte: D165, D205
use crate::avvio::{self, torneo_aperto};
use crate::elenco::{Elenco, Stato};
use crate::json::{Json, Larga, Segnali};
use crate::nomi::DRIVER;
use crate::pcie::{Pagina, pagine};
use crate::win::cripto::{Firma, sha256};
use crate::win::protocollo::{self as p, FirmwareOut, IntegritaOut, ModuliOut, Modulo, Pci, PciOut, SistemaOut};
use crate::win::tpm::Tbs;
use crate::win::{driver, file, fino_a_zero, sc, sistema, unisci};
use crate::{bios, dma, eventi, hwid, input, manomissione, overlay, pcie, smm, torneo, tpm};
use alloc::vec::Vec;
use iyac_analisi::smbios;
use iyac_analisi::testi::{le16, le32};

fn sistema(j: &mut Json, s: &mut Segnali) {
    /// Bit di `validi`.
    const CI: u32 = 1;
    const DMA: u32 = 2;
    const AVVIO_SICURO: u32 = 4;
    const SETUP: u32 = 8;
    /// Opzioni pubbliche di Code Integrity.
    const FIRME_DI_PROVA: u32 = 0x02;
    const DEBUG: u32 = 0x80;
    const HVCI: u32 = 0x400;

    let Some(o) = driver::leggi::<SistemaOut>() else {
        j.c("sistema", None::<u32>);
        s.metti("sistema_non_letto");
        return;
    };
    let vale = |bit: u32, v: u32| (o.validi & bit != 0).then_some(v);
    let ci = vale(CI, o.ci_opzioni);
    let dma = vale(DMA, o.dma_kernel).map(|v| v != 0);
    let sicuro = vale(AVVIO_SICURO, o.secure_boot).map(|v| v != 0);
    let setup = vale(SETUP, o.setup_mode).map(|v| v != 0);
    let debugger = o.debugger != 0 || o.debugger_assente == 0;
    let tipo = sc::tipo_avvio(DRIVER);
    j.og("sistema", |j| {
        j.c("ci_opzioni", ci);
        j.c("dma_kernel", dma);
        j.c("secure_boot", sicuro);
        j.c("setup_mode", setup);
        j.c("debugger_kernel", debugger);
        j.c("driver_avvio", tipo.unwrap_or(u32::MAX));
    });
    s.se(ci.is_some_and(|v| v & FIRME_DI_PROVA != 0), "test_signing_attivo");
    s.se(ci.is_some_and(|v| v & DEBUG != 0), "debug_di_avvio_attivo");
    s.se(ci.is_some_and(|v| v & HVCI == 0), "hvci_spento");
    s.se(dma == Some(false), "protezione_dma_kernel_spenta");
    s.se(sicuro == Some(false), "secure_boot_spento");
    s.se(sicuro.is_none(), "secure_boot_non_leggibile");
    s.se(setup == Some(true), "uefi_in_setup_mode");
    s.se(debugger, "debugger_kernel_attivo");
    // Con un torneo aperto l'avvio con Windows è voluto (D188).
    s.se(tipo != Some(sc::AVVIO_RICHIESTA) && !torneo_aperto(), "driver_non_a_richiesta");
}

/// Il driver è partito con Windows? Il server accetta la sessione solo se sì.
fn copertura(j: &mut Json, s: &mut Segnali) {
    let c = avvio::copertura();
    j.c("copertura", c);
    s.se(c.aperto && !c.con_windows, "copertura_avvio_assente");
}

fn integrita(j: &mut Json, s: &mut Segnali) {
    const PROTETTO: u32 = 2;
    let Some(o) = driver::leggi::<IntegritaOut>() else {
        j.c("integrita", None::<u32>);
        s.metti("integrita_non_letta");
        return;
    };
    j.og("integrita", |j| {
        j.c("protezione_attiva", o.flags & PROTETTO != 0);
        j.c("ob_stato", o.ob_stato);
        j.c("aperture_processo_ridotte", o.aperture_processo);
        j.c("aperture_thread_ridotte", o.aperture_thread);
        j.c("ultimo_pid", o.ultimo_pid);
    });
    s.se(o.flags & PROTETTO == 0, "protezione_processo_non_attiva");
    s.se(o.aperture_processo != 0 || o.aperture_thread != 0, "tentativi_sul_processo_ac");
}

fn firmware(j: &mut Json, s: &mut Segnali) {
    const SMBIOS: u32 = 0x01;
    const ELENCO_ACPI: u32 = 0x02;
    const DMAR: u32 = 0x04;
    const IVRS: u32 = 0x08;
    const IMPRONTA: u32 = 0x01;
    const DOPPIA: u32 = 0x08;

    let Some(o) = driver::leggi::<FirmwareOut>() else {
        j.c("firmware", None::<u32>);
        s.metti("firmware_non_letto");
        return;
    };
    let ha = |bit: u32| o.flags & bit != 0;
    let tabella = sistema::smbios();
    // La stessa tabella vista dal kernel e dallo spazio utente.
    let (kernel, utente) = (ha(SMBIOS).then_some(o.smbios_sha256), tabella.as_deref().and_then(sha256));
    let coerente = kernel.zip(utente).map(|(k, u)| k == u);
    let noto = tabella.as_ref().and_then(|t| smbios::bios(t.get(8..)?));
    let tbs = Tbs::apri();
    let registro = tbs.as_ref().and_then(Tbs::registro);
    j.og("firmware", |j| {
        j.c("smbios_sha256", kernel);
        j.c("smbios_lunghezza", o.smbios_byte);
        j.c("smbios_utente_sha256", utente);
        j.c("smbios_coerente", coerente);
        match &noto {
            None => j.c("bios", None::<u32>),
            Some(b) => j.og("bios", |j| {
                j.c("produttore", &b.produttore);
                j.c("versione", &b.versione);
                j.c("data", &b.data);
            }),
        }
        j.c("tpm_presente", tbs.is_some());
        j.c("log_tcg_lunghezza", registro.as_ref().map(Vec::len));
        j.c("log_tcg_sha256", registro.as_deref().and_then(sha256));
        j.c("dmar", ha(DMAR));
        j.c("dmar_flag", o.dmar_flags);
        j.c("ivrs", ha(IVRS));
        j.c("ivrs_info", o.ivrs_info);
        j.c("acpi_totale", o.acpi_totale);
        j.li("acpi", |j| {
            for t in o.tabelle.iter().take(o.acpi_n as usize) {
                let firma = t.firma.to_le_bytes().map(|c| if c.is_ascii_graphic() && c != b'"' && c != b'\\' { c } else { b'?' });
                j.og_voce(|j| {
                    j.c("firma", &firma[..]);
                    j.c("lunghezza", t.lunghezza);
                    j.c("sha256", (t.flags & IMPRONTA != 0).then_some(t.sha256));
                    j.c("doppia", t.flags & DOPPIA != 0);
                });
            }
        });
    });
    s.se(coerente == Some(false), "smbios_diverso_tra_kernel_e_utente");
    s.se(tbs.is_none(), "tpm_assente");
    s.se(tbs.is_some() && registro.is_none(), "log_tcg_non_letto");
    s.se(!ha(DMAR) && !ha(IVRS) && ha(ELENCO_ACPI), "iommu_non_dichiarato_dal_firmware");
}

/// Le quattro cifre dopo `VEN_` o `DEV_` nell'ID hardware.
fn campo(hwid: &[u16], nome: &[u16]) -> Option<u32> {
    let nome = fino_a_zero(nome);
    let dopo = &hwid[hwid.windows(nome.len()).position(|w| w == nome)? + nome.len()..];
    dopo.get(..4)?.iter().try_fold(0, |n, &c| Some(n << 4 | char::from_u32(c.into())?.to_digit(16)?))
}
fn dispositivo(j: &mut Json, r: &Pci, e: &Elenco, s: &mut Segnali) {
    let ha = |bit: u32| r.flags & bit != 0;
    let hwid = fino_a_zero(&r.hwid[..r.hwid.len() - 1]);
    let da_hwid = campo(hwid, larga!("VEN_")).zip(campo(hwid, larga!("DEV_")));
    let c = (ha(p::PCI_CONFIG) && r.config_byte >= 64).then_some(&r.config);
    // Senza configurazione restano i numeri dell'ID hardware: controlli e classe valgono zero.
    let vuota = [0; 256];
    let b = c.unwrap_or(&vuota);
    let id = c.map_or(da_hwid.unwrap_or_default(), |b| (le16(b), le16(&b[2..])));
    let classe = le32(&b[8..]) >> 8;
    let base = classe >> 16;
    let scheda = c.is_some() && b[0x0E] & 0x7F == 0;
    let sotto = if scheda { (le16(&b[0x2C..]), le16(&b[0x2E..])) } else { (0, 0) };

    let mut suoi = Segnali::default();
    suoi.se(c.is_none(), "config_non_leggibile");
    if e.stato == Stato::Ok {
        let noto = e.schede.iter().any(|&(v, d)| (v.into(), d.into()) == id);
        suoi.se(noto, "id_in_elenco_dma");
        s.se(noto, "dispositivo_dma_noto");
        suoi.se(e.produttori.iter().any(|&v| u32::from(v) == id.0), "produttore_fpga");
    }
    // Controlli di coerenza. Sono indizi: ogni scheda vera può averne uno.
    suoi.se(!ha(p::PCI_HA_DRIVER) && !(c.is_some() && base == 0x06), "senza_driver");
    suoi.se(ha(p::PCI_PROBLEMA) && r.problema != 0, "dispositivo_con_problema");
    let storto = c.is_some() && ha(p::PCI_HWID) && da_hwid.is_some_and(|h| h != id);
    suoi.se(storto, "hwid_incoerente");
    s.se(storto, "pci_incoerente");
    if scheda {
        suoi.se(matches!(sotto.0, 0 | 0xFFFF), "sottosistema_vuoto");
        let senza_bar = b[0x10..0x28].iter().all(|&b| b == 0);
        suoi.se(b[4] & 4 != 0 && senza_bar, "bus_master_senza_bar");
    }
    suoi.se(c.is_some() && base == 0xFF, "classe_non_assegnata");

    let indirizzo = ha(p::PCI_INDIRIZZO).then_some(r.indirizzo);
    j.og_voce(|j| {
        j.c("bus", ha(p::PCI_BUS).then_some(r.bus));
        j.c("dispositivo", indirizzo.map(|i| i >> 16));
        j.c("funzione", indirizzo.map(|i| i & 0xFFFF));
        j.c("ven", id.0);
        j.c("dev", id.1);
        j.c("sub_ven", sotto.0);
        j.c("sub_dev", sotto.1);
        j.c("classe", classe);
        j.c("rev", b[8]);
        j.c("driver", ha(p::PCI_HA_DRIVER));
        j.c("problema", ha(p::PCI_PROBLEMA).then_some(r.problema));
        j.c("hwid", Larga(hwid));
        j.c("segnali", &suoi);
    });
}
fn dispositivi(j: &mut Json, e: &Elenco, s: &mut Segnali) {
    let mut esito = (0, false);
    j.li("pci", |j| esito = pagine::<PciOut>(|r| dispositivo(j, r, e, s)));
    j.c("pci_totale", esito.0);
    j.c("pci_letto", esito.1);
    s.se(!esito.1, "pci_non_letto");
}

impl Pagina for ModuliOut {
    type Voce = Modulo;
    fn voci(&self) -> Option<(u32, u32, &[Modulo])> {
        Some((self.totale, self.da, self.voci.get(..self.n as usize)?))
    }
}
/// Il percorso di un modulo del kernel come lo apre lo spazio utente.
fn percorso_modulo(b: &[u8]) -> Option<Vec<u16>> {
    let largo: Vec<u16> = b.iter().map(|&c| c.into()).collect();
    let kernel = [larga!(r"\SystemRoot\"), larga!(r"\??\"), larga!(r"\Device\")].iter().any(|p| crate::win::inizia(&largo, p));
    match largo.first() {
        _ if kernel => Some(unisci(&[larga!(r"\\?\GLOBALROOT"), &largo])),
        Some(0x5C) => Some(unisci(&[&file::unita_sistema()?, &largo])),
        _ => None,
    }
}
fn moduli(j: &mut Json, e: &Elenco, s: &mut Segnali) {
    let mut esito = (0, false);
    j.li("moduli", |j| {
        esito = pagine::<ModuliOut>(|m| {
            let percorso = &m.percorso[..m.percorso[..255].iter().position(|&c| c == 0).unwrap_or(255)];
            let sha = percorso_modulo(percorso).and_then(|p| file::sha256(&p));
            let vulnerabile = e.stato == Stato::Ok && sha.is_some_and(|s| e.driver.contains(&s));
            s.se(vulnerabile, "driver_vulnerabile_caricato");
            j.og_voce(|j| {
                j.c("percorso", percorso);
                j.c("dimensione", m.dimensione);
                j.c("sha256", sha);
                j.c("vulnerabile_noto", vulnerabile);
            });
        });
    });
    j.c("moduli_totale", esito.0);
    s.se(!esito.1, "moduli_non_letti");
}

pub fn costruisci(e: &Elenco, nonce: &[u8], firma: Option<&Firma>, tetto: usize) -> Json {
    let mut j = Json::nuovo(tetto);
    let mut s = Segnali::default();
    j.grezzo("{");
    j.c("versione", 1u32);
    j.c("nonce", nonce);
    j.c("ora_unix", sistema::ora_unix());
    j.og("driver", |j| {
        let [maggiore, minore, correzione, abi] = avvio::versione();
        j.c("versione", &scritto!("{maggiore}.{minore}.{correzione}")[..]);
        j.c("abi", abi);
        j.c("variante", torneo::calcola_variante());
    });
    sistema(&mut j, &mut s);
    copertura(&mut j, &mut s);
    eventi::scrivi(&mut j, &mut s);
    integrita(&mut j, &mut s);
    firmware(&mut j, &mut s);
    dispositivi(&mut j, e, &mut s);
    pcie::scrivi(&mut j, &mut s);
    smm::scrivi(&mut j, &mut s);
    overlay::scrivi(&mut j, &mut s);
    input::scrivi(&mut j, e, &mut s);
    dma::scrivi(&mut j, &mut s);
    bios::scrivi(&mut j, &mut s);
    // La quote del TPM copre il testo scritto fin qui: il server lo rifà fino a `,"tpm":{"presente":`.
    let corpo = if j.troppo { None } else { sha256(j.testo()) };
    tpm::scrivi(&mut j, nonce, corpo.as_ref(), firma);
    hwid::scrivi(&mut j);
    moduli(&mut j, e, &mut s);
    j.og("elenco", |j| {
        j.c("stato", e.stato.nome());
        j.c("data", (e.stato == Stato::Ok).then_some(&e.data[..]));
        j.c("sha256", e.sha256);
    });
    s.se(e.stato != Stato::Ok, "elenco_non_valido");
    manomissione::metti_segnali(&mut s);
    j.c("segnali", &s);
    j.grezzo("}");
    if j.troppo {
        j.svuota();
        j.grezzo("{");
        j.c("versione", 1u32);
        j.c("nonce", nonce);
        j.c("errore", "rapporto_troppo_grande");
        j.grezzo("}");
    }
    j
}
