//! ac_driver/rust/servizio/src/bios.rs
//! ===================================
//! Schede madri modificate: sezione `bios_impronta`. Impronta degli eventi del PCR0 nel registro TCG (il firmware misurato
//! all'avvio), modello della scheda e mouse PS/2 presenti. Il server li confronta con gli altri PC con la stessa scheda.
//! Funzioni coperte: D187
use crate::json::{Json, Segnali};
use crate::win::cripto::sha256;
use crate::win::dispositivi::{Insieme, MOUSE};
use crate::win::{sistema, tpm::Tbs};
use iyac_analisi::{identita::mouse_ps2, smbios, tcg};

const PCR0_BYTE: usize = tcg::PCR0_EVENTI_MAX as usize * 68;

pub fn scrivi(j: &mut Json, s: &mut Segnali) {
    let registro = Tbs::apri().and_then(|t| t.registro());
    let mut eventi = alloc::vec![0; PCR0_BYTE];
    let pcr0 = registro.as_ref().and_then(|l| tcg::pcr0(l, &mut eventi));
    let impronta = pcr0.as_ref().filter(|p| p.eventi > 0 && !p.troncato).and_then(|p| sha256(&eventi[..p.byte]));
    let scheda = sistema::smbios().and_then(|t| smbios::scheda(t.get(8..)?));
    let ps2 = Insieme::presenti(&MOUSE)
        .map(|i| i.dispositivi(64).filter(|d| d.id_hardware().is_some_and(|v| v.iter().any(|h| mouse_ps2(h)))).count());
    s.se(registro.is_some() && pcr0.is_none(), "bios_log_tcg_non_valido");
    j.og("bios_impronta", |j| {
        j.c("log_tcg_letto", registro.is_some());
        j.c("log_tcg_valido", pcr0.is_some());
        j.c("algoritmo", pcr0.as_ref().map(|p| p.algoritmo));
        j.c("eventi_pcr0", pcr0.as_ref().map_or(0, |p| p.eventi));
        j.c("pcr0_sha256", impronta);
        match &scheda {
            None => j.c("scheda", None::<u32>),
            Some((produttore, prodotto)) => j.og("scheda", |j| {
                j.c("produttore", produttore);
                j.c("prodotto", prodotto);
            }),
        }
        j.c("mouse_ps2", ps2.map(|n| n > 0));
        j.c("mouse_ps2_presenti", ps2.unwrap_or(0));
    });
}
