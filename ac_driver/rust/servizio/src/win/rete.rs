//! ac_driver/rust/servizio/src/win/rete.rs
//! =======================================
//! Le schede di rete (nome del dispositivo e MAC). Mai indirizzi IP.
//! Funzioni coperte: D190
use alloc::vec::Vec;
use core::ffi::CStr;
use core::ptr::null;
use windows_sys::Win32::Foundation::NO_ERROR;
use windows_sys::Win32::NetworkManagement::IpHelper::*;
use windows_sys::Win32::Networking::WinSock::AF_UNSPEC;

pub struct Scheda {
    /// «{GUID}», come `NetCfgInstanceId` nel registro.
    pub nome: Vec<u16>,
    /// Ha un indirizzo fisico, di qualunque tipo.
    pub fisica: bool,
    /// Il MAC da 6 byte di Ethernet e Wi-Fi.
    pub mac: Option<[u8; 6]>,
}
pub fn schede() -> Vec<Scheda> {
    let mut b = alloc::vec![0u64; 8 * 1024];
    let mut n = size_of_val(&b[..]) as u32;
    let opzioni = GAA_FLAG_SKIP_ANYCAST | GAA_FLAG_SKIP_MULTICAST | GAA_FLAG_SKIP_DNS_SERVER | GAA_FLAG_INCLUDE_ALL_INTERFACES;
    let mut r = Vec::new();
    // SAFETY: blocco allineato con la sua grandezza vera; la catena e i nomi stanno dentro il blocco, chiusi da Windows.
    unsafe {
        let testa = b.as_mut_ptr().cast::<IP_ADAPTER_ADDRESSES_LH>();
        if GetAdaptersAddresses(AF_UNSPEC.into(), opzioni, null(), testa, &mut n) != NO_ERROR {
            return r;
        }
        let mut p = testa.cast_const();
        while let Some(a) = p.as_ref() {
            p = a.Next;
            let nome = CStr::from_ptr(a.AdapterName.cast()).to_bytes().iter().map(|&c| c.into()).collect();
            let di_rete = matches!(a.IfType, IF_TYPE_ETHERNET_CSMACD | IF_TYPE_IEEE80211) && a.PhysicalAddressLength == 6;
            let mac = a.PhysicalAddress.first_chunk().copied().filter(|_| di_rete);
            r.push(Scheda { nome, fisica: a.PhysicalAddressLength > 0, mac });
        }
    }
    r
}
