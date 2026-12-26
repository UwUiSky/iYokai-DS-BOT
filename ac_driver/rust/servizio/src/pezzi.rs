//! ac_driver/rust/servizio/src/pezzi.rs
//! ====================================
//! I pezzi che uno spoofer deve cambiare per sembrare un PC nuovo: RAM e processore, monitor (EDID) e contaore dei dischi NVMe.
//! Nel rapporto modelli, numeri e lo SHA-256 dei seriali, mai i seriali. Le risposte DDC le legge il Desktop (segnale debole).
//! Funzioni coperte: D231, D235
use crate::avvio::torneo_aperto;
use crate::json::Json;
use crate::win::cripto::{Sha256, sha256};
use crate::win::dispositivi::{Insieme, MONITOR};
use crate::win::domande::Domanda;
use crate::win::{azzera, file::File, filo::Blocco, sistema};
use iyac_analisi::pezzi::{EDID_MAX, RAM_MAX, Ram, SCHERMI_BYTE, cpu_uguale, edid, edid_struttura, nvme, ram, schermi_validi};
use iyac_analisi::testi::{Testo, le32};

const MONITOR_MAX: usize = 8;

/// L'ultima lettura accettata, a zero se non è arrivata.
static SCHERMI: Blocco<[u8; SCHERMI_BYTE]> = Blocco::nuovo([0; SCHERMI_BYTE]);
pub fn dal_desktop(b: &[u8]) -> bool {
    let Some(b) = b.first_chunk().filter(|_| torneo_aperto() && schermi_validi(b)) else { return false };
    SCHERMI.con(|s| *s = *b);
    true
}

/// SHA-256 di `pezzo:modello:seriale`; il testo di passaggio si cancella.
pub fn impronta(prefisso: &[u8], modello: &[u8], seriale: &[u8]) -> Option<Sha256> {
    if seriale.is_empty() {
        return None;
    }
    let mut t = [prefisso, b":", modello, b":", seriale].concat();
    let r = sha256(&t);
    azzera(&mut t);
    r
}

fn monitor(j: &mut Json) {
    let Some(insieme) = Insieme::presenti(&MONITOR) else { return };
    let letti = insieme.dispositivi(u32::MAX).filter_map(|d| {
        let k = d.chiave_dispositivo()?;
        let mut b = [0; EDID_MAX];
        let n = k.binario(larga!("EDID"), &mut b)?; // senza EDID è uno schermo generico o remoto
        Some((b, n, k.sotto(larga!("EDID_OVERRIDE")).is_some()))
    });
    for (b, n, sostituito) in letti.take(MONITOR_MAX) {
        let mut struttura = [0; EDID_MAX];
        let e = edid(&b[..n]);
        let quanti = edid_struttura(&b[..n], &mut struttura);
        let modello = e.as_ref().map_or(&[][..], |e| &e.modello[..]);
        let seriale = e.as_ref().and_then(|e| e.seriale.as_ref()).and_then(|(numero, testo)| {
            let mut t = scritto!("{numero:08X}:").into_bytes();
            t.extend_from_slice(testo.s());
            let r = impronta(b"monitor", modello, &t);
            azzera(&mut t);
            r
        });
        j.og_voce(|j| {
            j.c("modello", modello);
            j.c("seriale_sha256", seriale);
            j.c("nome", e.as_ref().map_or(&Testo::VUOTO, |e| &e.nome));
            j.c("struttura", if quanti == 0 { None } else { sha256(&struttura[..quanti]) });
            j.c("valido", e.as_ref().is_some_and(|e| e.valido));
            j.c("sostituito", sostituito);
        });
    }
}

/// `tabella`: SMBIOS senza la testa di Windows.
pub fn scrivi(j: &mut Json, tabella: Option<&[u8]>) {
    let mut banchi = [const { Ram { modello: Testo::VUOTO, seriale: Testo::VUOTO, mb: 0 } }; RAM_MAX];
    let n = tabella.map_or(0, |t| ram(t, &mut banchi));
    let uguale = tabella.map_or(-1, |t| cpu_uguale(t, sistema::firma_cpu()));
    j.og("pezzi", |j| {
        j.c("cpu_coerente", (uguale >= 0).then_some(uguale == 1));
        j.li("ram", |j| {
            for b in &mut banchi[..n] {
                j.og_voce(|j| {
                    j.c("modello", &b.modello);
                    j.c("mb", b.mb);
                    j.c("seriale_sha256", impronta(b"ram", b.modello.s(), b.seriale.s()));
                });
                azzera(&mut b.seriale.b);
            }
        });
        j.li("monitor", monitor);
        let s = SCHERMI.con(|s| *s);
        j.li("ddc", |j| {
            for s in s[12..].chunks_exact(16).take(le32(&s[8..]) as usize) {
                j.og_voce(|j| {
                    j.c("modello", &s[..7]);
                    j.c("modello_ddc", le32(&s[8..]));
                    j.c("controllore", le32(&s[12..]));
                });
            }
        });
    });
}

/// Ore di vita, accensioni e byte scritti di un disco NVMe (registro di salute).
pub fn contaore(j: &mut Json, disco: &File) {
    const SALUTE: usize = 512;
    const DATI: usize = 40; // STORAGE_PROTOCOL_SPECIFIC_DATA
    const DIM: usize = 8 + DATI + SALUTE + 64;
    let mut q = [0; DIM];
    // StorageDeviceProtocolSpecificProperty, domanda semplice, NVMe, pagina di registro 2 (salute), dove e quanti byte.
    for (i, v) in [50, 0, 3, 2, 2, 0, DATI as u32, SALUTE as u32].into_iter().enumerate() {
        q[4 * i..4 * i + 4].copy_from_slice(&u32::to_le_bytes(v));
    }
    let mut r = [0; DIM];
    let mut letto = || {
        let n = disco.chiedi(Domanda::ProprietaDisco, &q, &mut r)?;
        let (dove, quanti) = (le32(&r[24..]) as usize, le32(&r[28..]) as usize);
        nvme(r[..n].get(8usize.checked_add(dove)?..)?.get(..SALUTE).filter(|_| n >= 8 + DATI && quanti >= SALUTE)?)
    };
    let v = letto();
    j.c("ore", v.map(|v| v.0));
    j.c("cicli", v.map(|v| v.1));
    j.c("scritti", v.map(|v| v.2));
}
