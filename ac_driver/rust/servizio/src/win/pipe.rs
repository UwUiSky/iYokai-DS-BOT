//! ac_driver/rust/servizio/src/win/pipe.rs
//! =======================================
//! La pipe locale col Desktop: SYSTEM e utenti interattivi (che non possono creare istanze), rete negata, client remoti rifiutati,
//! prima istanza obbligatoria e sempre un'altra in attesa, così il nome non resta mai libero (SC4-5). Il client deve essere
//! l'eseguibile del Desktop registrato dall'installatore. Una richiesta per connessione, con tetti di byte e di tempo.
//! Funzioni coperte: D165
use super::filo::Evento;
use super::{Handle, azzera, errore, registro, sc, z};
use crate::json::Json;
use alloc::vec::Vec;
use core::ptr::null_mut;
use windows_sys::Win32::Foundation::*;
use windows_sys::Win32::Globalization::{CSTR_EQUAL, CompareStringOrdinal};
use windows_sys::Win32::Security::Authorization::{ConvertStringSecurityDescriptorToSecurityDescriptorW, SDDL_REVISION_1};
use windows_sys::Win32::Security::{PSECURITY_DESCRIPTOR, SECURITY_ATTRIBUTES};
use windows_sys::Win32::Storage::FileSystem::*;
use windows_sys::Win32::System::IO::{CancelIoEx, GetOverlappedResult, OVERLAPPED};
use windows_sys::Win32::System::Pipes::*;
use windows_sys::Win32::System::RemoteDesktop::ProcessIdToSessionId;
use windows_sys::Win32::System::Threading::*;

/// Gli utenti interattivi leggono e scrivono, ma senza FILE_APPEND_DATA (0x4), che su una pipe è FILE_CREATE_PIPE_INSTANCE.
const REGOLE: &[u16] = larga!("D:P(D;;GA;;;NU)(A;;GA;;;SY)(A;;0x0012018B;;;IU)");
const ISTANZE: u32 = 2;
const USCITA_BYTE: u32 = 64 * 1024;
const TEMPO_MS: u32 = 10_000;

pub enum Fine {
    /// Il client se n'è andato: la stessa istanza torna in attesa.
    Riprova,
    /// Stop del servizio o tempo scaduto.
    Basta,
}

/// Il descrittore di sicurezza dato da Windows, da liberare con LocalFree.
struct Descrittore(PSECURITY_DESCRIPTOR);
impl Drop for Descrittore {
    fn drop(&mut self) {
        // SAFETY: è nostro e si libera una volta sola.
        unsafe { LocalFree(self.0) };
    }
}

pub struct Pipe {
    istanza: Handle,
    nome: &'static [u16],
    regole: Descrittore,
    evento: Evento,
    richiesta: Vec<u8>,
}

fn istanza(nome: &[u16], regole: &Descrittore, richiesta: usize, prima: bool) -> Result<Handle, u32> {
    let sa = SECURITY_ATTRIBUTES {
        nLength: size_of::<SECURITY_ATTRIBUTES>() as u32,
        lpSecurityDescriptor: regole.0,
        bInheritHandle: 0,
    };
    let apri = PIPE_ACCESS_DUPLEX | FILE_FLAG_OVERLAPPED | if prima { FILE_FLAG_FIRST_PIPE_INSTANCE } else { 0 };
    let modo = PIPE_TYPE_MESSAGE | PIPE_READMODE_MESSAGE | PIPE_WAIT | PIPE_REJECT_REMOTE_CLIENTS;
    // SAFETY: nome chiuso da zero, regole vive per tutta la chiamata.
    Handle::da(unsafe { CreateNamedPipeW(z(nome), apri, modo, ISTANZE, USCITA_BYTE, richiesta as u32, 0, &sa) })
        .ok_or_else(errore)
}

impl Pipe {
    /// Se il nome è già di qualcun altro non si parte.
    pub fn nuova(nome: &'static [u16], richiesta_max: usize) -> Result<Self, u32> {
        let mut sd = null_mut();
        // SAFETY: testo chiuso da zero, uscita valida.
        if unsafe { ConvertStringSecurityDescriptorToSecurityDescriptorW(z(REGOLE), SDDL_REVISION_1, &mut sd, null_mut()) } == 0 {
            return Err(errore());
        }
        let regole = Descrittore(sd);
        let evento = Evento::nuovo().ok_or(ERROR_NOT_ENOUGH_MEMORY)?;
        let istanza = istanza(nome, &regole, richiesta_max, true)?;
        Ok(Self { istanza, nome, regole, evento, richiesta: alloc::vec![0; richiesta_max] })
    }

    /// Fa partire un'operazione e aspetta che finisca, che scada il tempo o che il servizio si fermi. Quando torna, Windows non usa
    /// più né `OVERLAPPED` né i dati dati a `parte`.
    fn operazione(&self, ms: u32, parte: impl FnOnce(HANDLE, *mut OVERLAPPED) -> i32) -> Result<usize, Fine> {
        let h = self.istanza.h();
        self.evento.spegni();
        let mut o = OVERLAPPED { hEvent: self.evento.0.h(), ..Default::default() };
        let subito = parte(h, &mut o) != 0;
        let mut n = 0;
        // SAFETY: `o` resta viva finché l'operazione non è finita: se non è finita da sola la si annulla e si aspetta.
        unsafe {
            if !subito {
                match errore() {
                    ERROR_IO_PENDING => {}
                    ERROR_PIPE_CONNECTED => return Ok(0),
                    _ => return Err(Fine::Riprova), // anche ERROR_MORE_DATA: messaggio troppo grande, rifiutato
                }
                if WaitForMultipleObjects(2, [o.hEvent, sc::evento_ferma()].as_ptr(), 0, ms) != WAIT_OBJECT_0 {
                    CancelIoEx(h, &o);
                    GetOverlappedResult(h, &o, &mut n, 1);
                    return Err(Fine::Basta);
                }
            }
            if GetOverlappedResult(h, &o, &mut n, 0) != 0 { Ok(n as usize) } else { Err(Fine::Riprova) }
        }
    }
    pub fn aspetta(&mut self, ms: u32) -> Result<(), Fine> {
        // SAFETY: `operazione` tiene viva la struttura.
        let r = self.operazione(ms, |h, o| unsafe { ConnectNamedPipe(h, o) });
        if matches!(r, Err(Fine::Riprova)) {
            self.scollega();
        }
        r.map(|_| ())
    }
    fn scollega(&self) {
        // SAFETY: handle valido.
        unsafe { DisconnectNamedPipe(self.istanza.h()) };
    }

    /// Serve il client collegato. La prossima istanza nasce prima, così nessuno può prendere il nome nel frattempo.
    pub fn servi(&mut self, chiave: &[u16], valore: &[u16], gestisci: impl FnOnce(&[u8], u32) -> Json) -> Result<(), u32> {
        let prossima = istanza(self.nome, &self.regole, self.richiesta.len(), false);
        if let Some(sessione) = self.client(chiave, valore) {
            let mut richiesta = core::mem::take(&mut self.richiesta);
            self.scambia(&mut richiesta, sessione, gestisci);
            azzera(&mut richiesta);
            self.richiesta = richiesta;
        }
        self.scollega();
        self.istanza = prossima?;
        Ok(())
    }
    fn scambia(&self, richiesta: &mut [u8], sessione: u32, gestisci: impl FnOnce(&[u8], u32) -> Json) {
        // SAFETY (qui e sotto): lunghezze dalle stesse fette, che restano vive finché `operazione` non torna.
        let letti = self
            .operazione(TEMPO_MS, |h, o| unsafe { ReadFile(h, richiesta.as_mut_ptr(), richiesta.len() as u32, null_mut(), o) });
        let Some(testo) = letti.ok().and_then(|n| richiesta.get(..n)) else { return };
        let risposta = gestisci(testo, sessione);
        let t = risposta.testo();
        let _ = self.operazione(TEMPO_MS, |h, o| unsafe { WriteFile(h, t.as_ptr(), t.len() as u32, null_mut(), o) });
        // Si aspetta che il client chiuda: così ha letto tutto.
        let _ = self.operazione(TEMPO_MS, |h, o| unsafe { ReadFile(h, richiesta.as_mut_ptr(), 1, null_mut(), o) });
    }

    /// La sessione del client, se è il Desktop registrato e non sta nella sessione 0. Senza registrazione nessuno è ammesso.
    fn client(&self, chiave: &[u16], valore: &[u16]) -> Option<u32> {
        let atteso = registro::leggi_testo::<{ MAX_PATH as usize * 4 }>(chiave, valore, 0).filter(|t| !t.is_empty())?;
        let (mut pid, mut sessione) = (0, 0);
        let mut b = [0u16; MAX_PATH as usize * 2];
        let mut n = b.len() as u32;
        // SAFETY: uscite valide, lunghezze vere.
        unsafe {
            if GetNamedPipeClientProcessId(self.istanza.h(), &mut pid) == 0 || pid == 0 {
                return None;
            }
            if ProcessIdToSessionId(pid, &mut sessione) == 0 || sessione == 0 {
                return None;
            }
            let p = Handle::da(OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid))?;
            if QueryFullProcessImageNameW(p.h(), 0, b.as_mut_ptr(), &mut n) == 0 {
                return None;
            }
            let n = (n as usize).min(b.len()) as i32;
            (CompareStringOrdinal(b.as_ptr(), n, atteso.as_ptr(), atteso.len() as i32, 1) == CSTR_EQUAL).then_some(sessione)
        }
    }
}
