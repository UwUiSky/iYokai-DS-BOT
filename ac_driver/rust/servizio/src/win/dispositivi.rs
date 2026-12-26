//! ac_driver/rust/servizio/src/win/dispositivi.rs
//! ==============================================
//! L'elenco dei dispositivi di Windows (SetupAPI e cfgmgr32), in sola lettura.
//! Funzioni coperte: D205, D231
use super::registro::Chiave;
use super::z;
use alloc::vec::Vec;
use core::mem::offset_of;
use core::ptr::{null, null_mut};
use windows_sys::Win32::Devices::DeviceAndDriverInstallation::*;
use windows_sys::Win32::Devices::Properties::*;
use windows_sys::Win32::Foundation::{DEVPROPKEY, FILETIME};
use windows_sys::Win32::System::Registry::KEY_READ;
pub use windows_sys::core::GUID;

const fn classe(da: u32) -> GUID {
    GUID { data1: da, data2: 0xE325, data3: 0x11CE, data4: [0xBF, 0xC1, 0x08, 0x00, 0x2B, 0xE1, 0x03, 0x18] }
}
pub const DISCHI: GUID = classe(0x4D36_E967);
pub const MONITOR: GUID = classe(0x4D36_E96E);
pub const MOUSE: GUID = classe(0x4D36_E96F);
pub const RETE: GUID = classe(0x4D36_E972);
pub const TPM: GUID = GUID::from_u128(0xD94EE5D8_D189_4994_83D2_F68D7D41B0E6);
pub const INTERFACCIA_DISCO: GUID = GUID::from_u128(0x53F56307_B6BF_11D0_94F2_00A0C91EFB8B);
pub const INTERFACCIA_USB: GUID = GUID::from_u128(0xA5DCBF10_6530_11D2_901F_00C04FB951ED);
pub const INTERFACCIA_HUB: GUID = GUID::from_u128(0xF18A0E88_C30C_11D0_8815_00A0C906BED8);
pub const INTERFACCIA_HID: GUID = GUID::from_u128(0x4D1E55B2_F16F_11CF_88CB_001111000030);

const DATE: GUID = GUID::from_u128(0x83DA6326_97A6_4088_9453_A1923F573B29);
pub const PRIMA_INSTALLAZIONE: DEVPROPKEY = DEVPROPKEY { fmtid: DATE, pid: 101 };
pub const ULTIMA_RIMOZIONE: DEVPROPKEY = DEVPROPKEY { fmtid: DATE, pid: 103 };

pub struct Insieme(HDEVINFO);
impl Drop for Insieme {
    fn drop(&mut self) {
        // SAFETY: è nostro e si libera una volta sola.
        unsafe { SetupDiDestroyDeviceInfoList(self.0) };
    }
}
impl Insieme {
    fn da(guid: Option<&GUID>, opzioni: u32) -> Option<Self> {
        // SAFETY: GUID vivo per tutta la chiamata, o vuoto con DIGCF_ALLCLASSES.
        let h = unsafe { SetupDiGetClassDevsW(guid.map_or(null(), core::ptr::from_ref), null(), null_mut(), opzioni) };
        (h != -1).then(|| Self(h))
    }
    pub fn presenti(classe: &GUID) -> Option<Self> {
        Self::da(Some(classe), DIGCF_PRESENT)
    }
    /// Anche i dispositivi che adesso non ci sono.
    pub fn tutti(classe: &GUID) -> Option<Self> {
        Self::da(Some(classe), 0)
    }
    pub fn interfacce(guid: &GUID) -> Option<Self> {
        Self::da(Some(guid), DIGCF_PRESENT | DIGCF_DEVICEINTERFACE)
    }
    /// Presenti di ogni classe.
    pub fn ogni_presente() -> Option<Self> {
        Self::da(None, DIGCF_PRESENT | DIGCF_ALLCLASSES)
    }
    fn vuoto() -> SP_DEVINFO_DATA {
        SP_DEVINFO_DATA { cbSize: size_of::<SP_DEVINFO_DATA>() as u32, ..Default::default() }
    }
    pub fn dispositivi(&self, massimo: u32) -> impl Iterator<Item = Dispositivo<'_>> {
        (0..massimo).map_while(|i| {
            let mut info = Self::vuoto();
            // SAFETY: struttura con la sua grandezza.
            (unsafe { SetupDiEnumDeviceInfo(self.0, i, &mut info) } != 0).then_some(Dispositivo { insieme: self, info })
        })
    }
    /// I percorsi da aprire con il dispositivo di ognuno.
    pub fn percorsi(&self, guid: &GUID, massimo: u32) -> impl Iterator<Item = (Dispositivo<'_>, Vec<u16>)> {
        (0..massimo)
            .map_while(|i| {
                let mut d =
                    SP_DEVICE_INTERFACE_DATA { cbSize: size_of::<SP_DEVICE_INTERFACE_DATA>() as u32, ..Default::default() };
                // SAFETY: struttura con la sua grandezza.
                (unsafe { SetupDiEnumDeviceInterfaces(self.0, null(), guid, i, &mut d) } != 0).then_some(d)
            })
            .filter_map(|d| {
                const DA: usize = offset_of!(SP_DEVICE_INTERFACE_DETAIL_DATA_W, DevicePath);
                let mut b = [0u64; 130]; // la struttura e 512 caratteri
                let mut info = Self::vuoto();
                // SAFETY: blocco allineato con la sua grandezza vera; il percorso è chiuso da zero dentro il blocco, che nasce a zero.
                unsafe {
                    let p = b.as_mut_ptr().cast::<SP_DEVICE_INTERFACE_DETAIL_DATA_W>();
                    (*p).cbSize = size_of::<SP_DEVICE_INTERFACE_DETAIL_DATA_W>() as u32;
                    if SetupDiGetDeviceInterfaceDetailW(self.0, &d, p, size_of_val(&b) as u32, null_mut(), &mut info) == 0 {
                        return None;
                    }
                    let percorso = core::slice::from_raw_parts(p.cast::<u8>().add(DA).cast::<u16>(), (size_of_val(&b) - DA) / 2);
                    Some((Dispositivo { insieme: self, info }, super::unisci(&[percorso])))
                }
            })
    }
}

pub struct Dispositivo<'a> {
    insieme: &'a Insieme,
    info: SP_DEVINFO_DATA,
}
impl Dispositivo<'_> {
    pub fn nodo(&self) -> Nodo {
        Nodo(self.info.DevInst)
    }
    /// Una data del dispositivo (FILETIME).
    pub fn data(&self, chiave: &DEVPROPKEY) -> Option<u64> {
        let (mut tipo, mut t) = (0, FILETIME::default());
        let n = size_of::<FILETIME>() as u32;
        // SAFETY: uscita della grandezza dichiarata; vale solo se il tipo è quello.
        let ok = unsafe {
            SetupDiGetDevicePropertyW(self.insieme.0, &self.info, chiave, &mut tipo, (&raw mut t).cast(), n, null_mut(), 0) != 0
        };
        (ok && tipo == DEVPROP_TYPE_FILETIME).then(|| super::sistema::ft(&t))
    }
    fn proprieta(&self, quale: u32, out: &mut [u8]) -> bool {
        let (p, n) = (out.as_mut_ptr(), out.len() as u32);
        // SAFETY: lunghezza dalla fetta.
        unsafe { SetupDiGetDeviceRegistryPropertyW(self.insieme.0, &self.info, quale, null_mut(), p, n, null_mut()) != 0 }
    }
    /// Gli ID hardware, dal più preciso.
    pub fn id_hardware(&self) -> Option<Vec<Vec<u16>>> {
        let mut b = [0u8; 2048];
        if !self.proprieta(SPDRP_HARDWAREID, &mut b[..2044]) {
            return None;
        }
        let largo: Vec<u16> = b.as_chunks::<2>().0.iter().map(|&c| u16::from_le_bytes(c)).collect();
        Some(largo.split(|&c| c == 0).take_while(|t| !t.is_empty()).map(<[u16]>::to_vec).collect())
    }
    /// Per USB è la porta dell'hub.
    pub fn indirizzo(&self) -> Option<u32> {
        self.numero(SPDRP_ADDRESS)
    }
    pub fn bus(&self) -> Option<u32> {
        self.numero(SPDRP_BUSNUMBER)
    }
    fn numero(&self, quale: u32) -> Option<u32> {
        let mut b = [0; 4];
        self.proprieta(quale, &mut b).then_some(u32::from_le_bytes(b))
    }
    fn chiave(&self, quale: u32) -> Option<Chiave> {
        // SAFETY: insieme e dispositivo validi.
        let k = unsafe { SetupDiOpenDevRegKey(self.insieme.0, &self.info, DICS_FLAG_GLOBAL, 0, quale, KEY_READ) };
        (k as isize != -1 && !k.is_null()).then(|| Chiave::da(k))
    }
    pub fn chiave_dispositivo(&self) -> Option<Chiave> {
        self.chiave(DIREG_DEV)
    }
    pub fn chiave_driver(&self) -> Option<Chiave> {
        self.chiave(DIREG_DRV)
    }
}

/// Un nodo dell'albero dei dispositivi.
#[derive(Clone, Copy, PartialEq, Eq)]
pub struct Nodo(u32);
impl Nodo {
    pub fn istanza(self) -> Option<Vec<u16>> {
        let mut b = [0u16; MAX_DEVICE_ID_LEN as usize + 1];
        // SAFETY: un carattere in meno della grandezza vera: lo zero in fondo c'è sempre.
        let r = unsafe { CM_Get_Device_IDW(self.0, b.as_mut_ptr(), MAX_DEVICE_ID_LEN, 0) };
        (r == CR_SUCCESS && b[0] != 0).then(|| super::fino_a_zero(&b).to_vec())
    }
    pub fn padre(self) -> Option<Self> {
        let mut p = 0;
        // SAFETY: uscita valida.
        (unsafe { CM_Get_Parent(&mut p, self.0, 0) } == CR_SUCCESS).then_some(Self(p))
    }
    pub fn ha_figli(self) -> bool {
        let mut f = 0;
        // SAFETY: uscita valida.
        unsafe { CM_Get_Child(&mut f, self.0, 0) == CR_SUCCESS }
    }
    pub fn rimovibile(self) -> bool {
        let (mut cap, mut n) = (0u32, 4);
        // SAFETY: uscita da 4 byte.
        let r = unsafe {
            CM_Get_DevNode_Registry_PropertyW(self.0, CM_DRP_CAPABILITIES, null_mut(), (&raw mut cap).cast(), &mut n, 0)
        };
        r == CR_SUCCESS && cap & CM_DEVCAP_REMOVABLE != 0
    }
    pub fn presente(self) -> bool {
        let (mut stato, mut problema) = (0, 0);
        // SAFETY: uscite valide.
        unsafe { CM_Get_DevNode_Status(&mut stato, &mut problema, self.0, 0) == CR_SUCCESS }
    }
    /// Il percorso da aprire per l'interfaccia `guid` di questo nodo.
    pub fn interfaccia(self, guid: &GUID) -> Option<Vec<u16>> {
        let mut id = self.istanza()?;
        id.push(0);
        let (presenti, mut n) = (CM_GET_DEVICE_INTERFACE_LIST_PRESENT, 0);
        // SAFETY: prima si chiede quanto serve, poi si dà un blocco di quella grandezza.
        unsafe {
            if CM_Get_Device_Interface_List_SizeW(&mut n, guid, z(&id), presenti) != CR_SUCCESS || !(2..=4096).contains(&n) {
                return None;
            }
            let mut b = alloc::vec![0u16; n as usize];
            let r = CM_Get_Device_Interface_ListW(guid, z(&id), b.as_mut_ptr(), n, presenti);
            (r == CR_SUCCESS && b[0] != 0).then(|| super::unisci(&[&b]))
        }
    }
}
