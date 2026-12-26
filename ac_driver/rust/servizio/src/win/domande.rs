//! ac_driver/rust/servizio/src/win/domande.rs
//! ==========================================
//! Domande ai driver di Windows su dischi, USB e HID: solo richieste che leggono, senza puntatori nei dati.
//! Funzioni coperte: D205, D231
use super::file::File;
use core::ptr::null_mut;
use windows_sys::Win32::Devices::HumanInterfaceDevice::*;
use windows_sys::Win32::System::IO::DeviceIoControl;

#[derive(Clone, Copy)]
#[repr(u32)]
pub enum Domanda {
    /// IOCTL_VOLUME_GET_VOLUME_DISK_EXTENTS
    DischiDelVolume = 0x0056_0000,
    /// IOCTL_STORAGE_GET_DEVICE_NUMBER
    NumeroDisco = 0x002D_1080,
    /// IOCTL_STORAGE_QUERY_PROPERTY
    ProprietaDisco = 0x002D_1400,
    /// IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX
    PortaUsb = 0x0022_0448,
    /// IOCTL_USB_GET_DESCRIPTOR_FROM_NODE_CONNECTION
    DescrittoreUsb = 0x0022_0410,
}

impl File {
    /// I byte scritti in `esce`.
    pub fn chiedi(&self, cosa: Domanda, entra: &[u8], esce: &mut [u8]) -> Option<usize> {
        let mut n = 0;
        // SAFETY: lunghezze dalle stesse fette; le domande dell'elenco non portano puntatori.
        let ok = unsafe {
            let (pe, pu) = (entra.as_ptr().cast(), esce.as_mut_ptr().cast());
            DeviceIoControl(self.0.h(), cosa as u32, pe, entra.len() as u32, pu, esce.len() as u32, &mut n, null_mut()) != 0
        };
        ok.then(|| (n as usize).min(esce.len()))
    }
    /// Le capacità della collezione HID principale, se il file è un dispositivo HID.
    pub fn hid(&self) -> Option<iyac_analisi::input::Hid> {
        let mut c = HIDP_CAPS::default();
        // SAFETY: i dati preparati sono di Windows, si usano solo se dati e si liberano.
        let ok = unsafe {
            let mut p = PHIDP_PREPARSED_DATA::default();
            HidD_GetPreparsedData(self.0.h(), &mut p) != 0 && {
                let r = HidP_GetCaps(p, &mut c);
                HidD_FreePreparsedData(p);
                r == HIDP_STATUS_SUCCESS
            }
        };
        ok.then(|| iyac_analisi::input::Hid {
            pagina: c.UsagePage.into(),
            uso: c.Usage.into(),
            lunghezza: c.InputReportByteLength.into(),
            pulsanti: c.NumberInputButtonCaps.into(),
            valori: c.NumberInputValueCaps.into(),
            nodi: c.NumberLinkCollectionNodes.into(),
        })
    }
}
