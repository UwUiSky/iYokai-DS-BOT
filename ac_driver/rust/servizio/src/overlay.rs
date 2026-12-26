//! ac_driver/rust/servizio/src/overlay.rs
//! ======================================
//! Overlay nascosti: chi tiene aperti gli oggetti degli overlay noti e quali pipe ci sono (dal servizio), finestre sopra il gioco,
//! impostazioni e cattura di prova (dal Desktop, che vede lo schermo: segnale debole, D164). Mai la memoria di un altro processo.
//! Funzioni coperte: D188, D197
use crate::avvio::torneo_aperto;
use crate::json::{Json, Segnali};
use crate::win::cripto::{Sha256, sha256};
use crate::win::file::{self, File};
use crate::win::filo::Blocco;
use crate::win::oggetti::{self, Tabella};
use crate::win::{Handle, larghi, processi, sistema, sistema::tick, unisci};
use alloc::string::String;
use alloc::vec::Vec;
use iyac_analisi::overlay::*;
use iyac_analisi::testi::Testo;

const DATI_MAX: usize = 64 * 1024;
const OGNI_MS: u64 = 30_000;
const TROVATI_MAX: usize = 64;
const PROPRIETARI_MAX: usize = 8;
/// Nomi più lunghi di così (con lo zero) non sono di nessun overlay noto.
const NOME_MAX: usize = 64;
/// L'ultimo inventario del Desktop aveva la forma sbagliata.
const FORMA_SBAGLIATA: u32 = 5;

struct Vista {
    hwnd: u64,
    pid: u32,
    exe: Vec<u8>,
    classe: Vec<u8>,
    affinita: u32,
    flags: u32,
    giudizio: u32,
    copre: u32,
    viste: u32,
    primo: u64,
    ultimo: u64,
    cattura: Cattura,
}
struct Proprietario {
    pid: u32,
    exe: String,
    estraneo: bool,
}
struct Trovato {
    overlay: Testo<64>,
    oggetto: String,
    tipo: Tipo,
    apribile: bool,
    proprietari: Vec<Proprietario>,
}
struct Dentro {
    gioco: u32,
    dati: Dati,
    dati_sha: Option<Sha256>,
    finestre: Vec<Vista>,
    finestre_scartate: u32,
    giri: u32,
    giri_falliti: u32,
    gioco_visto: bool,
    trovati: Vec<Trovato>,
    non_apribili: u32,
    scansioni: u32,
    scansioni_fallite: u32,
    pipe: usize,
    /// Quando (tick) l'ultima ricerca degli handle.
    ultima: Option<u64>,
    aiutante_errore: u32,
    /// Impostazioni del client di gioco, e di quale programma.
    cliente: Option<(Impostazioni, Option<usize>)>,
}
static STATO: Blocco<Option<alloc::boxed::Box<Dentro>>> = Blocco::nuovo(None);

fn con<R>(f: impl FnOnce(&mut Dentro) -> R) -> R {
    STATO.con(|s| {
        f(s.get_or_insert_with(|| {
            alloc::boxed::Box::new(Dentro {
                gioco: 0,
                dati: Dati::VUOTI,
                dati_sha: None,
                finestre: Vec::new(),
                finestre_scartate: 0,
                giri: 0,
                giri_falliti: 0,
                gioco_visto: false,
                trovati: Vec::new(),
                non_apribili: 0,
                scansioni: 0,
                scansioni_fallite: 0,
                pipe: 0,
                ultima: None,
                aiutante_errore: 0,
                cliente: None,
            })
        }))
    })
}
pub fn libera() {
    STATO.con(|s| *s = None);
}
/// Il processo del gioco, detto dal Desktop.
pub fn imposta_gioco(pid: u32) {
    con(|s| s.gioco = pid);
}

/// Un oggetto con il nome di un overlay noto, appena aperto.
struct Candidato {
    trovato: Trovato,
    aperto: Option<Handle>,
}

impl Dentro {
    /// `dati\overlay_noti.txt` accanto al servizio: si legge una volta, con tetto.
    fn carica(&mut self) {
        if self.dati_sha.is_some() {
            return;
        }
        let leggi = || {
            let exe = file::questo_exe()?;
            let cartella = &exe[..=exe.iter().rposition(|&c| c == u16::from(b'\\'))?];
            let mut b = alloc::vec![0; DATI_MAX];
            let n = File::leggi(&unisci(&[cartella, larga!(r"dati\overlay_noti.txt")]))?.prendi(&mut b).filter(|&n| n > 0)?;
            b.truncate(n);
            Some(b)
        };
        if let Some(b) = leggi() {
            self.dati.carica(&b);
            self.dati_sha = sha256(&b);
        }
    }
    fn oggetto_noto(&self, tipo: Tipo, nome: &str) -> Option<&Oggetto> {
        self.dati.oggetti.iter().find(|o| o.tipo == tipo && corrisponde(o.modello.s(), nome.as_bytes()))
    }

    /// Apre gli oggetti con il nome di un overlay noto nelle due cartelle dove stanno.
    fn candidati(&self, sessione: u32) -> Vec<Candidato> {
        let mut r = Vec::new();
        for cartella in [larghi(r"\BaseNamedObjects"), larghi(&scritto!(r"\Sessions\{sessione}\BaseNamedObjects"))] {
            oggetti::elenca(&cartella, |nome, tipo| {
                let tipo = [("Section", Tipo::Sezione), ("Event", Tipo::Evento), ("Mutant", Tipo::Mutex)]
                    .into_iter()
                    .find(|t| tipo.iter().copied().eq(t.0.bytes().map(u16::from)));
                let Some((_, tipo)) = tipo.filter(|_| !nome.is_empty() && nome.len() < NOME_MAX && r.len() < TROVATI_MAX) else {
                    return;
                };
                let testo = String::from_utf16_lossy(nome);
                let Some(noto) = self.oggetto_noto(tipo, &testo).filter(|_| testo.len() < NOME_MAX) else { return };
                let aperto = oggetti::apri(tipo, &unisci(&[&cartella, larga!(r"\"), nome]));
                let trovato = Trovato { overlay: noto.nome, oggetto: testo, tipo, apribile: false, proprietari: Vec::new() };
                r.push(Candidato { trovato, aperto });
            });
        }
        r
    }
    fn proprietario(&self, pid: u32, overlay: Option<usize>) -> Proprietario {
        // Processo protetto: si dice, non è un'accusa.
        let Some(p) = processi::percorso(pid) else { return Proprietario { pid, exe: "?".into(), estraneo: false } };
        let exe = String::from_utf16_lossy(p.rsplit(|&c| c == u16::from(b'\\')).next().unwrap_or(&p));
        let suo = pid == self.gioco || (overlay.is_some() && self.dati.programma_noto(exe.as_bytes()) == overlay);
        Proprietario { pid, exe, estraneo: !suo }
    }
    /// Prima si aprono gli oggetti, poi si legge la tabella degli handle: così i nostri ci sono e dicono quale oggetto è.
    fn cerca_oggetti(&mut self) {
        self.trovati.clear();
        self.non_apribili = 0;
        if self.dati.oggetti.is_empty() {
            return;
        }
        let candidati = sistema::sessione_console().map(|s| self.candidati(s));
        let Some((candidati, tabella)) = candidati.and_then(|c| Some((c, Tabella::leggi()?))) else {
            self.scansioni_fallite += 1;
            return;
        };
        for Candidato { mut trovato, aperto } in candidati {
            match &aperto {
                None => self.non_apribili += 1,
                Some(h) => {
                    if let Some(oggetto) = tabella.oggetto(h) {
                        trovato.apribile = true;
                        let di = self.dati.programmi.iter().position(|p| p.nome.s().eq_ignore_ascii_case(trovato.overlay.s()));
                        for pid in tabella.proprietari(oggetto) {
                            let gia = trovato.proprietari.iter().any(|p| p.pid == pid);
                            if !gia && trovato.proprietari.len() < PROPRIETARI_MAX {
                                trovato.proprietari.push(self.proprietario(pid, di));
                            }
                        }
                    }
                }
            }
            self.trovati.push(trovato);
        }
        self.scansioni += 1;
    }
    /// Pipe degli overlay: si vede solo se esistono, non chi le tiene.
    fn cerca_pipe(&mut self) {
        if let Some(c) = file::elenca(larga!(r"\\.\pipe\")) {
            self.pipe = c.filter(|v| self.oggetto_noto(Tipo::Pipe, &String::from_utf16_lossy(&v.nome)).is_some()).count();
        }
    }

    /// Unisce l'inventario del Desktop a ciò che si sa già.
    fn incorpora(&mut self, a: &Aiutante, ora: u64) {
        self.gioco_visto = a.gioco_visto;
        for f in a.finestre() {
            let gia = self.finestre.iter().position(|v| (v.hwnd, v.pid) == (f.hwnd, f.pid));
            let i = gia.unwrap_or(self.finestre.len());
            if i == FINESTRE_MAX {
                self.finestre_scartate += 1;
                continue;
            }
            if gia.is_none() {
                self.finestre.push(Vista {
                    hwnd: f.hwnd,
                    pid: f.pid,
                    exe: f.exe.to_vec(),
                    classe: f.classe.to_vec(),
                    affinita: 0,
                    flags: 0,
                    giudizio: 0,
                    copre: 0,
                    viste: 0,
                    primo: ora,
                    ultimo: ora,
                    cattura: Cattura::NonProvata,
                });
            }
            let v = &mut self.finestre[i];
            v.affinita |= f.affinita;
            v.flags |= f.flags;
            v.copre = v.copre.max(f.copre);
            v.giudizio |= giudica_finestra(f.flags);
            if f.cattura != Cattura::NonProvata {
                v.cattura = f.cattura;
            }
            v.viste += 1;
            v.ultimo = ora;
        }
        self.giri += 1;
        self.cliente = a.impostazioni_lette.then_some((a.impostazioni, a.programma));
    }

    fn finestre(&self, j: &mut Json, s: &mut Segnali) {
        let cliente_spento = self.cliente.as_ref().filter(|c| c.0.overlay_spento() == Some(true)).and_then(|c| c.1);
        for f in &self.finestre {
            let ha = |bit: u32| f.flags & bit != 0;
            j.og_voce(|j| {
                j.c("pid", f.pid);
                j.c("exe", &f.exe[..]);
                j.c("classe", &f.classe[..]);
                j.c("affinita", f.affinita);
                j.c("copertura_percento", f.copre);
                j.c("esclusa_dalla_cattura", ha(F_ESCLUSA_CATTURA));
                j.c("trasparente", ha(F_TRASPARENTE));
                j.c("in_primo_piano", ha(F_IN_PRIMO_PIANO));
                j.c("programma_noto", ha(F_PROGRAMMA_NOTO));
                j.c("cattura", u32::try_from(f.cattura as i32).ok());
                j.c("viste", f.viste);
                j.c("primo_ms", f.primo);
                j.c("ultimo_ms", f.ultimo);
            });
            NOMI.iter().for_each(|n| s.se(f.giudizio & n.0 != 0, n.1));
            // La prova è l'esclusione stessa.
            let nera = f.giudizio & S_ESCLUSA_SUL_GIOCO != 0 && f.cattura == Cattura::Nera;
            s.se(nera, "overlay_escluso_non_catturabile");
            let sua = cliente_spento.is_some() && self.dati.programma_noto(&f.exe) == cliente_spento;
            s.se(f.giudizio != 0 && sua, "overlay_cliente_spento_ma_finestra_sul_gioco");
        }
    }
    fn oggetti(&self, j: &mut Json, s: &mut Segnali) {
        for t in &self.trovati {
            j.og_voce(|j| {
                j.c("overlay", &t.overlay);
                j.c("oggetto", &t.oggetto[..]);
                j.c("tipo", t.tipo as u32);
                j.c("apribile", t.apribile);
                j.li("proprietari", |j| {
                    for p in &t.proprietari {
                        s.se(p.estraneo, "overlay_toccato_da_estraneo");
                        j.og_voce(|j| {
                            j.c("pid", p.pid);
                            j.c("exe", &p.exe[..]);
                            j.c("estraneo", p.estraneo);
                        });
                    }
                });
            });
        }
    }
    fn scrivi(&self, j: &mut Json, s: &mut Segnali) {
        j.c("letto", self.giri > 0);
        j.c("dati_letti", self.dati_sha.is_some());
        j.c("dati_sha256", self.dati_sha);
        j.c("righe_scartate", self.dati.righe_scartate);
        j.c("gioco_pid", self.gioco);
        j.c("gioco_con_finestra", self.gioco_visto);
        j.c("giri", self.giri);
        j.c("scansioni", self.scansioni);
        j.c("scansioni_fallite", self.scansioni_fallite);
        j.c("oggetti_non_apribili", self.non_apribili);
        j.c("pipe_presenti", self.pipe);
        j.c("finestre_scartate", self.finestre_scartate);
        j.c("aiutante_errore", self.aiutante_errore);
        j.c("giri_falliti", self.giri_falliti);
        j.og("cliente", |j| {
            let imp = self.cliente.as_ref().map(|c| &c.0);
            j.c("letto", imp.is_some());
            j.c("overlay_spento", imp.and_then(Impostazioni::overlay_spento));
            j.li("voci", |j| {
                for v in imp.iter().flat_map(|i| i.voci.iter()) {
                    j.og_voce(|j| {
                        j.c("chiave", &v.chiave);
                        j.c("valore", &v.valore);
                    });
                }
            });
        });
        j.li("finestre", |j| self.finestre(j, s));
        j.li("oggetti", |j| self.oggetti(j, s));
        s.se(self.giri == 0, "overlay_non_letto");
        s.se(self.aiutante_errore == FORMA_SBAGLIATA, "overlay_aiutante_risposta_non_valida");
        s.se(self.dati_sha.is_none(), "overlay_dati_assenti");
        s.se(self.scansioni_fallite != 0 && self.scansioni == 0, "overlay_handle_non_letti");
        s.se(self.gioco == 0, "gioco_non_indicato");
    }
}

/// L'inventario del Desktop: solo a torneo aperto e solo con la forma giusta.
pub fn dal_desktop(b: &[u8]) -> bool {
    if !torneo_aperto() || b.len() != AIUTANTE_BYTE {
        return false;
    }
    con(|s| {
        s.carica();
        let a = aiutante(b, s.dati.programmi.len());
        match &a {
            Some(a) => {
                s.aiutante_errore = 0;
                s.incorpora(a, tick());
            }
            None => {
                s.aiutante_errore = FORMA_SBAGLIATA;
                s.giri_falliti += 1;
            }
        }
        a.is_some()
    })
}
/// Handle e pipe ogni 30 secondi, solo a torneo aperto.
pub fn campiona() {
    if !torneo_aperto() {
        return;
    }
    con(|s| {
        s.carica();
        let ora = tick();
        if s.ultima.is_none_or(|u| ora - u >= OGNI_MS) {
            s.ultima = Some(ora);
            s.cerca_oggetti();
            s.cerca_pipe();
        }
    });
}
pub fn scrivi(j: &mut Json, s: &mut Segnali) {
    j.og("overlay", |j| {
        if torneo_aperto() {
            con(|o| o.scrivi(j, s));
        } else {
            j.c("letto", false);
            j.c("fuori_torneo", true);
        }
    });
}
