//! desktop/rust/nucleo/src/cartella_sicura.rs
//! ==========================================
//! Il giudizio sui permessi di Windows (testo SDDL) delle cartelle usate dal programma elevato, di quella installata e dei rapporti.
//! Ciò che non si capisce vale sempre «non sicuro».
//! Funzioni coperte: D197, D198, D199, D200

use crate::Errore;

const CARTELLA_NON_SICURA: Errore = Errore("cartella_non_sicura");
const TRUSTED_INSTALLER: &str = "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464";
/// Lettura (elenco, dati, attributi, sicurezza) e cancellazione: niente scrittura.
const DIRITTI_RAPPORTI_UTENTE: &str = "0x130089";
const CANCELLA: u32 = 0x10000;
/// Scrivi dati (0x2), aggiungi (0x4), attributi estesi (0x10), cancella figli (0x40), attributi (0x100), cancella, DAC, proprietario,
/// scrittura e tutto generici.
const SCRITTURA: u32 = 0x2 | 0x4 | 0x10 | 0x40 | 0x100 | CANCELLA | 0x40000 | 0x80000 | 0x4000_0000 | 0x1000_0000;
const DIRITTI: [(&str, u32); 25] = [
    ("GA", 0x1000_0000),
    ("GR", 0x8000_0000),
    ("GW", 0x4000_0000),
    ("GX", 0x2000_0000),
    ("RC", 0x20000),
    ("SD", CANCELLA),
    ("WD", 0x40000),
    ("WO", 0x80000),
    ("CC", 0x1),
    ("DC", 0x2),
    ("LC", 0x4),
    ("SW", 0x8),
    ("RP", 0x10),
    ("WP", 0x20),
    ("DT", 0x40),
    ("LO", 0x80),
    ("CR", 0x100),
    ("FA", 0x1F_01FF),
    ("FR", 0x12_0089),
    ("FW", 0x12_0116),
    ("FX", 0x12_00A0),
    ("KA", 0xF_003F),
    ("KR", 0x2_0019),
    ("KW", 0x2_0006),
    ("KX", 0x2_0019),
];

fn di_sistema(sid: &str) -> bool {
    matches!(sid, "SY" | "BA" | "S-1-5-18" | "S-1-5-32-544")
}
fn fidato(sid: &str) -> bool {
    di_sistema(sid) || sid == TRUSTED_INSTALLER
}
fn tutto(diritti: &str) -> bool {
    matches!(diritti, "FA" | "0x1f01ff")
}

/// `S-1-5-21-` e tre o quattro numeri: una persona, non un gruppo di sistema.
fn di_utente(sid: &str) -> bool {
    let numero = |p: &str| (1..=10).contains(&p.len()) && p.bytes().all(|c| c.is_ascii_digit());
    sid.strip_prefix("S-1-5-21-").is_some_and(|r| (3..=4).contains(&r.split('-').count()) && r.split('-').all(numero))
}

struct Sddl<'a> {
    proprietario: &'a str,
    flag: &'a str,
    ace: Vec<Vec<&'a str>>,
}

/// `O:<sid>[G:<sid>]D:<flag>(<ace>)...[S:...]`. `None` se la forma è un'altra.
fn leggi(testo: &str, tetto: usize) -> Option<Sddl<'_>> {
    if testo.chars().count() > tetto {
        return None;
    }
    let (primo, mut resto) = testo.strip_prefix("O:")?.split_once(':')?;
    let proprietario = if let Some(p) = primo.strip_suffix('G') {
        let (gruppo, dopo) = resto.split_once(':')?;
        resto = dopo;
        gruppo.strip_suffix('D').filter(|g| !g.contains(['(', ')']))?;
        p
    } else {
        primo.strip_suffix('D')?
    };
    if proprietario.is_empty() || proprietario.contains(['(', ')']) {
        return None;
    }
    let mut fine = resto.bytes().take_while(u8::is_ascii_uppercase).count();
    if resto[fine..].starts_with(':') && resto[..fine].ends_with('S') {
        fine -= 1; // la «S» è di `S:`, la parte dei controlli
    }
    let (flag, mut resto) = resto.split_at(fine);
    let mut ace = Vec::new();
    while let Some(dentro) = resto.strip_prefix('(') {
        let (voce, dopo) = dentro.split_once(')')?;
        if voce.contains('(') {
            return None;
        }
        ace.push(voce.split(';').collect());
        resto = dopo;
    }
    let coda = resto.is_empty() || resto.strip_prefix("S:").is_some_and(|r| !r.contains('\n'));
    coda.then_some(Sddl { proprietario, flag, ace })
}

/// I diritti di un ACE come numero: `0x...` oppure sigle di due lettere.
fn maschera(diritti: &str) -> Option<u32> {
    if let Some(cifre) = diritti.strip_prefix("0x").or_else(|| diritti.strip_prefix("0X")) {
        return if cifre.starts_with('+') { None } else { u32::from_str_radix(cifre, 16).ok() };
    }
    diritti.as_bytes().chunks(2).try_fold(0, |m, c| DIRITTI.iter().find(|d| d.0.as_bytes() == c).map(|d| m | d.1))
}

/// Cartelle di lavoro del programma elevato: proprietario e accesso solo di SYSTEM e Administrators, niente permessi ereditati.
pub fn sddl_sicuro(testo: &str) -> bool {
    leggi(testo, 2000).is_some_and(|s| {
        di_sistema(s.proprietario)
            && s.flag.contains('P')
            && !s.ace.is_empty()
            && s.ace.iter().all(|a| matches!(a[..], ["A", _, diritti, _, _, sid] if di_sistema(sid) && tutto(diritti)))
    })
}

/// Cartella installata: nessun utente normale ci può scrivere. Gli ACE di rifiuto e quelli solo per i figli (IO) non contano.
pub fn sddl_non_scrivibile_dagli_utenti(testo: &str) -> bool {
    let innocuo = |a: &Vec<&str>| {
        let [tipo, flag, diritti, _, _, sid, ..] = a[..] else { return false };
        match tipo {
            "D" | "OD" | "AU" | "AL" | "ML" => true,
            "A" => flag.contains("IO") || fidato(sid) || maschera(diritti).is_some_and(|m| m & SCRITTURA == 0),
            _ => false,
        }
    };
    leggi(testo, 6000)
        .is_some_and(|s| fidato(s.proprietario) && !testo.contains("NO_ACCESS_CONTROL") && s.ace.iter().all(innocuo))
}

/// I permessi della cartella dei rapporti: SYSTEM e Administrators tutto, l'utente legge e cancella.
pub fn sddl_rapporti(sid: &str) -> Result<String, Errore> {
    if !di_utente(sid) {
        return Err(CARTELLA_NON_SICURA);
    }
    Ok(format!("O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;{DIRITTI_RAPPORTI_UTENTE};;;{sid})"))
}

pub fn sddl_rapporti_sicuro(testo: &str, sid_utente: &str) -> bool {
    let giusto = |a: &Vec<&str>| match a[..] {
        ["A", _, diritti, _, _, sid] if di_sistema(sid) => tutto(diritti),
        ["A", _, diritti, _, _, sid] => sid == sid_utente && maschera(diritti).is_some_and(|m| m & SCRITTURA & !CANCELLA == 0),
        _ => false,
    };
    di_utente(sid_utente)
        && leggi(testo, 2000)
            .is_some_and(|s| di_sistema(s.proprietario) && s.flag.contains('P') && !s.ace.is_empty() && s.ace.iter().all(giusto))
}
