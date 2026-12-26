//! ac_driver/rust/analisi/src/identita.rs
//! ======================================
//! Quali dispositivi identificano il PC e quando contano: niente USB, SD, dischi virtuali o rimovibili; finestre di tempo,
//! aggiornamenti di Windows, installazioni in setupapi.dev.log, percorsi dei driver. Mai una chiamata a Windows.
//! Fa il lavoro della parte D205-bis di `servizio/tpm_analisi.c`. Funzioni coperte: SPEC D.18, D205, D237

use crate::testi::{Testo, contiene, inizia_con};

const ORA_FILETIME: u64 = 36_000_000_000;
/// 10 anni: oltre, il numero non dice di più.
const ORE_MAX: u64 = 87_600;

fn comincia_con_uno(istanza: &[u8], prefissi: &[&[u8]]) -> bool {
    prefissi.iter().any(|p| inizia_con(istanza, p))
}

fn contiene_vicino(istanza: &[u8], ago: &[u8]) -> bool {
    contiene(&istanza[..istanza.len().min(511 + ago.len())], ago)
}

/// L'istanza non è un pezzo fisso della macchina: USB, SD, disco virtuale.
pub fn istanza_esterna(istanza: &[u8]) -> bool {
    istanza.is_empty()
        || comincia_con_uno(istanza, &[b"USBSTOR\\", b"USB\\", b"SD\\", b"SDBUS\\"])
        || contiene_vicino(istanza, b"PROD_VIRTUAL_DISK")
        || contiene_vicino(istanza, b"VHD")
}

/// Un nodo della catena dei padri rende esterno il dispositivo: rimovibile, sotto USB o SD, o creato dal software.
pub fn antenato_esterno(istanza: &[u8], rimovibile: bool) -> bool {
    rimovibile || comincia_con_uno(istanza, &[b"USB\\", b"USBSTOR\\", b"SD\\", b"SDBUS\\", b"ROOT\\"])
}

/// Il modello del disco («PROD_...» in maiuscolo): stesso modello vuol dire stesso disco rienumerato.
pub fn disco_modello(istanza: &[u8]) -> Option<Testo<64>> {
    let dopo = istanza.iter().take(256).position(|&c| c == b'\\')?;
    let inizio = (dopo..istanza.len().min(256)).find(|&i| inizia_con(&istanza[i..], b"PROD_"))?;
    let nome = istanza[inizio..].split(|&c| c == b'&' || c == b'\\').next()?;
    let mut t = Testo::<64>::tagliato(nome);
    t.b.make_ascii_uppercase();
    (t.n > 5).then_some(t)
}

pub fn nella_finestra(quando: u64, soglia: u64, fine: u64) -> bool {
    quando > soglia && quando <= fine
}

/// Ore da `inizio` a `dopo`, con tetto. Tempi in FILETIME; 0 vuol dire che manca.
pub fn ore_dopo(inizio: u64, dopo: u64) -> Option<u32> {
    (inizio != 0 && dopo >= inizio).then(|| ((dopo - inizio) / ORA_FILETIME).min(ORE_MAX) as u32)
}

/// La data di installazione è di un aggiornamento di Windows: c'è la chiave Source OS o il profilo è più vecchio di un giorno.
pub fn aggiornamento_funzionalita(source_os: bool, profilo: u64, installata: u64) -> bool {
    source_os || (profilo != 0 && installata != 0 && profilo.saturating_add(24 * ORA_FILETIME) < installata)
}

/// Scheda di rete fisica (NCF_PHYSICAL, non NCF_VIRTUAL) sul bus PCI.
pub fn mac_fisico(caratteristiche: u32, istanza: &[u8]) -> bool {
    caratteristiche & 5 == 4 && inizia_con(istanza, b"PCI\\")
}

/// Un ID hardware di un mouse PS/2: ACPI\\PNP0F13, *PNP0F03 o ACPI\\VEN_PNP&DEV_0Fxx.
pub fn mouse_ps2(hwid: &[u16]) -> bool {
    (0..hwid.len().min(256)).any(|i| inizia_con_w(&hwid[i..], b"PNP0F") || inizia_con_w(&hwid[i..], b"VEN_PNP&DEV_0F"))
}

#[derive(Default)]
pub struct Setupapi {
    /// Installazioni di dispositivi dopo la soglia, e quante di un TPM o di un disco.
    pub sezioni: u32,
    pub tpm: u32,
    pub disco: u32,
    /// Ora locale AAAAMMGGhhmmss del primo TPM dopo la soglia, 0 se nessuno.
    pub primo: u64,
}

/// «AAAA/MM/GG hh:mm:ss» come numero AAAAMMGGhhmmss.
fn ora(p: &[u8]) -> Option<u64> {
    p.get(..19)?.iter().zip(b"0000/00/00 00:00:00").try_fold(0, |v, (&c, &forma)| match forma {
        b'0' => c.is_ascii_digit().then(|| v * 10 + u64::from(c - b'0')),
        _ => (c == forma).then_some(v),
    })
}

/// setupapi.dev.log: sezioni «Device Install» cominciate dopo `soglia`. Solo conteggi.
pub fn setupapi(testo: &[u8], soglia: u64) -> Setupapi {
    let (mut r, mut sezione) = (Setupapi::default(), None);
    for riga in testo.split(|&c| c == b'\n') {
        if riga.len() > 6 && riga.starts_with(b">>>  [") {
            sezione = contiene(riga, b"[DEVICE INSTALL").then_some(riga);
        } else if let Some(inizio) = riga.strip_prefix(b">>>  Section start ").filter(|r| !r.is_empty()) {
            let Some(testa) = sezione.take() else { continue };
            let quando = ora(inizio).unwrap_or(0);
            if quando <= soglia {
                continue;
            }
            let tpm = contiene(testa, b"MSFT0101");
            r.sezioni += 1;
            r.tpm += u32::from(tpm);
            r.disco += u32::from(contiene(testa, b"SCSI\\DISK") || contiene(testa, b"NVME"));
            if tpm && (r.primo == 0 || quando < r.primo) {
                r.primo = quando
            }
        }
    }
    r
}

fn inizia_con_w(s: &[u16], prefisso: &[u8]) -> bool {
    s.len() >= prefisso.len() && s.iter().zip(prefisso).all(|(&c, p)| u8::try_from(c).is_ok_and(|c| c.eq_ignore_ascii_case(p)))
}

/// Un percorso UTF-16 a misura fissa, terminatore compreso.
pub struct Percorso<const N: usize> {
    pub c: [u16; N],
    pub n: usize,
}

/// `ImagePath` di un servizio come percorso di file, senza virgolette, argomenti e scorciatoie. `windows`: «C:\Windows».
pub fn percorso_driver<const N: usize>(immagine: &[u16], windows: &[u16]) -> Option<Percorso<N>> {
    const SPAZIO: u16 = b' ' as u16;
    const BARRA: u16 = b'\\' as u16;
    if windows.first().is_none_or(|&c| c == 0) || windows.get(1) != Some(&u16::from(b':')) {
        return None;
    }
    let windows = &windows[..windows.len().min(1024)];
    let mut p = &immagine[immagine.iter().take_while(|&&c| c == SPAZIO).count()..];
    if let [prima, dopo @ ..] = p
        && *prima == u16::from(b'"')
    {
        p = dopo.split(|&c| c == u16::from(b'"')).next()?;
        p = &p[..p.len().min(1024)];
    } else {
        // Senza virgolette gli argomenti dopo «.sys » si tolgono. Lo spazio può stare subito dopo il tetto.
        let taglio = (0..p.len().min(1024).saturating_sub(4))
            .find(|&i| inizia_con_w(&p[i..], b".sys ") || inizia_con_w(&p[i..], b".exe "));
        p = &p[..taglio.map_or(p.len().min(1024), |i| i + 4)];
    }
    if p.is_empty() {
        return None;
    }
    if inizia_con_w(p, b"\\??\\") {
        p = &p[4..]
    }
    let radice =
        [&b"\\SystemRoot\\"[..], b"%SystemRoot%\\", b"%windir%\\"].into_iter().find(|r| p.len() > r.len() && inizia_con_w(p, r));
    let pezzi: [&[u16]; 3] = match (radice, p) {
        (Some(r), _) => [windows, &[BARRA], &p[r.len()..]],
        (None, [_, due, _, ..]) if *due == u16::from(b':') => [p, &[], &[]],
        (None, [BARRA, ..]) => [&windows[..2], p, &[]],
        _ => [windows, &[BARRA], p],
    };
    let mut r = Percorso { c: [0; N], n: 0 };
    for &c in pezzi.into_iter().flatten() {
        if r.n + 1 >= N {
            return None;
        }
        r.c[r.n] = c;
        r.n += 1;
    }
    Some(r)
}
