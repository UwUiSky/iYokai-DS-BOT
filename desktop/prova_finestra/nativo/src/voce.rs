//! desktop/prova_finestra/nativo/src/voce.rs
//! =========================================
//! Ciò che un lettore di schermo sa della finestra (UI Automation): ogni pezzo con ruolo, nome, posto e azione. I campi di Windows
//! (il filtro) si raccontano da soli.
//! Funzioni coperte: D237 (#189)

#![allow(non_upper_case_globals)] // i nomi sono quelli di Windows

use windows::{
    Win32::{
        Foundation::{E_FAIL, HWND, POINT},
        Graphics::Gdi::{ClientToScreen, ScreenToClient},
        System::{Com::SAFEARRAY, Ole::{SafeArrayCreateVector, SafeArrayPutElement}, Variant::{VARIANT, VT_I4}},
        UI::Accessibility::*,
    },
    core::{BOOL, BSTR, Error, IUnknown, IUnknownImpl, Interface, Result, implement},
};

use crate::{con, dati::PAGINE, esegui, scegli_pagina, scegli_riga, vista::{Pezzo, Vista}};

const RADICE: i32 = -25; // UiaRootObjectId

/// La risposta a WM_GETOBJECT: None se la domanda non è di UI Automation.
pub fn rispondi(finestra: HWND, w: windows::Win32::Foundation::WPARAM, l: windows::Win32::Foundation::LPARAM) -> Option<windows::Win32::Foundation::LRESULT> {
    if l.0 as i32 != RADICE {
        return None;
    }
    let r: IRawElementProviderSimple = Radice(finestra).into();
    Some(unsafe { UiaReturnRawElementProvider(finestra, w, l, &r) })
}

/// La tastiera ha portato la scelta qui: il lettore di schermo lo dice.
pub fn annuncia(p: Pezzo) {
    unsafe {
        if UiaClientsAreListening().as_bool() {
            let e: IRawElementProviderSimple = Uno(p).into();
            let _ = UiaRaiseAutomationEvent(&e, UIA_AutomationFocusChangedEventId);
        }
    }
}

fn manca() -> Error {
    Error::empty() // «non c'è»: per UI Automation è un puntatore nullo con esito buono
}

fn leggi<T>(f: impl FnOnce(&mut Vista) -> T) -> Result<T> {
    con(f).ok_or_else(|| E_FAIL.into())
}

fn figli(v: &Vista, di: Option<Pezzo>) -> Vec<Pezzo> {
    match di {
        None => {
            let mut f = vec![Pezzo::Nav, Pezzo::Titolo];
            f.extend((0..v.bottoni.len()).map(Pezzo::Bottone));
            if v.pagina == 1 {
                f.push(Pezzo::Elenco);
            }
            f
        }
        Some(Pezzo::Nav) => (0..PAGINE.len()).map(Pezzo::Voce).collect(),
        Some(Pezzo::Elenco) => (0..v.visibili.len()).map(Pezzo::Riga).collect(),
        _ => vec![],
    }
}

fn padre(p: Pezzo) -> Option<Pezzo> {
    match p {
        Pezzo::Voce(_) => Some(Pezzo::Nav),
        Pezzo::Riga(_) => Some(Pezzo::Elenco),
        _ => None,
    }
}

fn accanto(v: &Vista, p: Pezzo, passo: isize) -> Option<Pezzo> {
    match p {
        Pezzo::Voce(i) => i.checked_add_signed(passo).filter(|&i| i < PAGINE.len()).map(Pezzo::Voce),
        Pezzo::Riga(i) => i.checked_add_signed(passo).filter(|&i| i < v.visibili.len()).map(Pezzo::Riga),
        _ => {
            let f = figli(v, None);
            let i = f.iter().position(|&x| x == p)?.checked_add_signed(passo)?;
            f.get(i).copied()
        }
    }
}

fn numero(v: &Vista, p: Pezzo) -> i32 {
    match p {
        Pezzo::Nav => 1,
        Pezzo::Titolo => 2,
        Pezzo::Elenco => 3,
        Pezzo::Bottone(i) => 10 + 10 * v.pagina.min(2) as i32 + i as i32,
        Pezzo::Voce(i) => 100 + i as i32,
        Pezzo::Riga(i) => 1000 + v.riga(i).map_or(0, |a| a.id as i32),
    }
}

fn area(v: &Vista, p: Pezzo) -> UiaRect {
    let (a, mut o) = (v.area(p), POINT::default());
    unsafe {
        let _ = ClientToScreen(v.finestra, &mut o);
    }
    let s = f64::from(v.scala);
    UiaRect { left: f64::from(o.x) + f64::from(a.x) * s, top: f64::from(o.y) + f64::from(a.y) * s, width: f64::from(a.l) * s, height: f64::from(a.a) * s }
}

fn ruolo(p: Pezzo) -> UIA_CONTROLTYPE_ID {
    match p {
        Pezzo::Nav => UIA_TabControlTypeId,
        Pezzo::Voce(_) => UIA_TabItemControlTypeId,
        Pezzo::Titolo => UIA_TextControlTypeId,
        Pezzo::Bottone(_) => UIA_ButtonControlTypeId,
        Pezzo::Elenco => UIA_ListControlTypeId,
        Pezzo::Riga(_) => UIA_ListItemControlTypeId,
    }
}

#[implement(IRawElementProviderSimple, IRawElementProviderFragment, IRawElementProviderFragmentRoot)]
struct Radice(HWND);

impl IRawElementProviderSimple_Impl for Radice_Impl {
    fn ProviderOptions(&self) -> Result<ProviderOptions> {
        Ok(ProviderOptions_ServerSideProvider | ProviderOptions_UseComThreading)
    }
    fn GetPatternProvider(&self, _: UIA_PATTERN_ID) -> Result<IUnknown> {
        Err(manca())
    }
    fn GetPropertyValue(&self, _: UIA_PROPERTY_ID) -> Result<VARIANT> {
        Ok(VARIANT::default())
    }
    fn HostRawElementProvider(&self) -> Result<IRawElementProviderSimple> {
        unsafe { UiaHostProviderFromHwnd(self.0) }
    }
}

impl IRawElementProviderFragment_Impl for Radice_Impl {
    fn Navigate(&self, verso: NavigateDirection) -> Result<IRawElementProviderFragment> {
        let f = leggi(|v| figli(v, None))?;
        let p = match verso {
            NavigateDirection_FirstChild => f.first(),
            NavigateDirection_LastChild => f.last(),
            _ => None,
        };
        p.map(|&p| Uno(p).into()).ok_or_else(manca)
    }
    fn GetRuntimeId(&self) -> Result<*mut SAFEARRAY> {
        Ok(std::ptr::null_mut())
    }
    fn BoundingRectangle(&self) -> Result<UiaRect> {
        Ok(UiaRect::default())
    }
    fn GetEmbeddedFragmentRoots(&self) -> Result<*mut SAFEARRAY> {
        Ok(std::ptr::null_mut())
    }
    fn SetFocus(&self) -> Result<()> {
        Ok(())
    }
    fn FragmentRoot(&self) -> Result<IRawElementProviderFragmentRoot> {
        Ok(self.to_interface())
    }
}

impl IRawElementProviderFragmentRoot_Impl for Radice_Impl {
    fn ElementProviderFromPoint(&self, x: f64, y: f64) -> Result<IRawElementProviderFragment> {
        let mut p = POINT { x: x as i32, y: y as i32 };
        unsafe {
            let _ = ScreenToClient(self.0, &mut p);
        }
        leggi(|v| v.sotto(p.x as f32 / v.scala, p.y as f32 / v.scala))?.map(|p| Uno(p).into()).ok_or_else(manca)
    }
    fn GetFocus(&self) -> Result<IRawElementProviderFragment> {
        leggi(|v| v.fuoco)?.map(|p| Uno(p).into()).ok_or_else(manca)
    }
}

#[implement(IRawElementProviderSimple, IRawElementProviderFragment, IInvokeProvider, ISelectionItemProvider, IScrollItemProvider)]
struct Uno(Pezzo);

impl IRawElementProviderSimple_Impl for Uno_Impl {
    fn ProviderOptions(&self) -> Result<ProviderOptions> {
        Ok(ProviderOptions_ServerSideProvider | ProviderOptions_UseComThreading)
    }
    fn GetPatternProvider(&self, quale: UIA_PATTERN_ID) -> Result<IUnknown> {
        match (self.0, quale) {
            (Pezzo::Bottone(_), UIA_InvokePatternId) => self.to_interface::<IInvokeProvider>().cast(),
            (Pezzo::Voce(_) | Pezzo::Riga(_), UIA_SelectionItemPatternId) => self.to_interface::<ISelectionItemProvider>().cast(),
            (Pezzo::Riga(_), UIA_ScrollItemPatternId) => self.to_interface::<IScrollItemProvider>().cast(),
            _ => Err(manca()),
        }
    }
    fn GetPropertyValue(&self, quale: UIA_PROPERTY_ID) -> Result<VARIANT> {
        let p = self.0;
        leggi(|v| match quale {
            UIA_ControlTypePropertyId => VARIANT::from(ruolo(p).0),
            UIA_NamePropertyId => VARIANT::from(BSTR::from(v.nome(p))),
            UIA_IsControlElementPropertyId | UIA_IsContentElementPropertyId => VARIANT::from(true),
            UIA_IsKeyboardFocusablePropertyId => VARIANT::from(!matches!(p, Pezzo::Titolo)),
            UIA_HasKeyboardFocusPropertyId => VARIANT::from(v.fuoco == Some(p) || matches!((v.fuoco, p), (Some(Pezzo::Elenco), Pezzo::Riga(i)) if v.scelto == Some(i))),
            UIA_IsEnabledPropertyId => VARIANT::from(!matches!(p, Pezzo::Bottone(i) if v.bottoni.get(i).is_some_and(|b| !v.attivo(b.0)))),
            UIA_IsOffscreenPropertyId => {
                let (a, e) = (v.area(p), v.area(Pezzo::Elenco));
                VARIANT::from(matches!(p, Pezzo::Riga(_)) && (a.y + a.a <= e.y || a.y >= e.y + e.a))
            }
            UIA_PositionInSetPropertyId if matches!(p, Pezzo::Riga(_) | Pezzo::Voce(_)) => VARIANT::from(if let Pezzo::Riga(i) | Pezzo::Voce(i) = p { i as i32 + 1 } else { 0 }),
            UIA_SizeOfSetPropertyId if matches!(p, Pezzo::Riga(_)) => VARIANT::from(v.visibili.len() as i32),
            _ => VARIANT::default(),
        })
    }
    fn HostRawElementProvider(&self) -> Result<IRawElementProviderSimple> {
        Err(manca())
    }
}

impl IRawElementProviderFragment_Impl for Uno_Impl {
    fn Navigate(&self, verso: NavigateDirection) -> Result<IRawElementProviderFragment> {
        let p = self.0;
        if verso == NavigateDirection_Parent {
            return match padre(p) {
                Some(p) => Ok(Uno(p).into()),
                None => self.FragmentRoot()?.cast(),
            };
        }
        leggi(|v| match verso {
            NavigateDirection_NextSibling => accanto(v, p, 1),
            NavigateDirection_PreviousSibling => accanto(v, p, -1),
            NavigateDirection_FirstChild => figli(v, Some(p)).first().copied(),
            NavigateDirection_LastChild => figli(v, Some(p)).last().copied(),
            _ => None,
        })?
        .map(|p| Uno(p).into())
        .ok_or_else(manca)
    }
    fn GetRuntimeId(&self) -> Result<*mut SAFEARRAY> {
        let n = leggi(|v| numero(v, self.0))?;
        unsafe {
            let s = SafeArrayCreateVector(VT_I4, 0, 2);
            if s.is_null() {
                return Err(E_FAIL.into());
            }
            for (i, x) in [UiaAppendRuntimeId as i32, n].iter().enumerate() {
                SafeArrayPutElement(s, &(i as i32), std::ptr::from_ref(x).cast())?;
            }
            Ok(s)
        }
    }
    fn BoundingRectangle(&self) -> Result<UiaRect> {
        leggi(|v| area(v, self.0))
    }
    fn GetEmbeddedFragmentRoots(&self) -> Result<*mut SAFEARRAY> {
        Ok(std::ptr::null_mut())
    }
    fn SetFocus(&self) -> Result<()> {
        leggi(|v| {
            v.fuoco = Some(padre(self.0).unwrap_or(self.0));
            v.ridisegna();
        })
    }
    fn FragmentRoot(&self) -> Result<IRawElementProviderFragmentRoot> {
        Ok(Radice(leggi(|v| v.finestra)?).into())
    }
}

impl IInvokeProvider_Impl for Uno_Impl {
    fn Invoke(&self) -> Result<()> {
        if let Pezzo::Bottone(i) = self.0 {
            esegui(i);
        }
        Ok(())
    }
}

impl ISelectionItemProvider_Impl for Uno_Impl {
    fn Select(&self) -> Result<()> {
        match self.0 {
            Pezzo::Voce(i) => scegli_pagina(i),
            Pezzo::Riga(i) => scegli_riga(i),
            _ => {}
        }
        Ok(())
    }
    fn AddToSelection(&self) -> Result<()> {
        self.Select()
    }
    fn RemoveFromSelection(&self) -> Result<()> {
        Ok(())
    }
    fn IsSelected(&self) -> Result<BOOL> {
        leggi(|v| match self.0 {
            Pezzo::Voce(i) => v.pagina == i,
            Pezzo::Riga(i) => v.scelto == Some(i),
            _ => false,
        })
        .map(Into::into)
    }
    fn SelectionContainer(&self) -> Result<IRawElementProviderSimple> {
        padre(self.0).map(|p| Uno(p).into()).ok_or_else(manca)
    }
}

impl IScrollItemProvider_Impl for Uno_Impl {
    fn ScrollIntoView(&self) -> Result<()> {
        if let Pezzo::Riga(i) = self.0 {
            leggi(|v| {
                v.mostra_riga(i);
                v.ridisegna();
            })?;
        }
        Ok(())
    }
}
