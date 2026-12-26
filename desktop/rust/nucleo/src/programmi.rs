//! desktop/rust/nucleo/src/programmi.rs
//! ====================================
//! Riga di comando per Windows, processo del gioco del torneo e impronta del PC.
//! Funzioni coperte: D183, D197, D198, #182

use sha2::{Digest, Sha256};

use crate::aggiornamenti::esadecimale;

const SALE: &str = "iyokai-desktop-impronta-v1";
const LETTERE_MIN: usize = 3;

/// Gli argomenti in una riga sola, come li rilegge un programma di Windows: virgolette dove c'è uno spazio, barre raddoppiate prima.
pub fn riga_di_comando(argomenti: &[String]) -> String {
    let mut riga = String::new();
    for (i, a) in argomenti.iter().enumerate() {
        let virgolette = a.is_empty() || a.contains([' ', '\t']);
        let mut barre = 0;
        riga.push_str(if i > 0 { " " } else { "" });
        riga.push_str(if virgolette { "\"" } else { "" });
        for c in a.chars() {
            match c {
                '\\' => barre += 1,
                '"' => {
                    riga.extend(std::iter::repeat_n('\\', barre + 1));
                    barre = 0;
                }
                _ => barre = 0,
            }
            riga.push(c);
        }
        if virgolette {
            riga.extend(std::iter::repeat_n('\\', barre));
            riga.push('"');
        }
    }
    riga
}

fn lettere(s: &str) -> String {
    s.to_lowercase().chars().filter(|c| c.is_ascii_lowercase() || c.is_ascii_digit()).collect()
}

/// Il processo il cui eseguibile ha il nome del gioco, o viceversa.
pub fn pid_del_gioco(gioco: &str, processi: &[(String, u32)]) -> Option<u32> {
    let gioco = lettere(gioco);
    let suo = |exe: &str| {
        let exe = exe.to_lowercase();
        let nome = lettere(exe.strip_suffix(".exe").unwrap_or(&exe));
        nome.len() >= LETTERE_MIN && (gioco.contains(&nome) || nome.contains(&gioco))
    };
    let trovati = processi.iter().filter(|(exe, _)| gioco.len() >= LETTERE_MIN && suo(exe));
    trovati.map(|p| p.1).min()
}

/// L'identificativo del PC non esce mai: solo questa impronta.
pub fn impronta(identificativo: &str) -> String {
    esadecimale(&Sha256::digest(format!("{SALE}|{identificativo}")))
}
