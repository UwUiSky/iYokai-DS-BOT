//! desktop/prova_finestra/nativo/src/lettore.rs
//! ============================================
//! Il video in una finestra a parte con WebView2: nasce quando serve, e chiudendola si spegne tutto il motore.
//! Funzioni coperte: D237 (#189)

use std::{cell::RefCell, num::NonZeroIsize};

use raw_window_handle::{HandleError, HasWindowHandle, RawWindowHandle, Win32WindowHandle, WindowHandle};
use windows::{
    Win32::{
        Foundation::{HWND, LPARAM, LRESULT, RECT, WPARAM},
        System::LibraryLoader::GetModuleHandleW,
        UI::WindowsAndMessaging::*,
    },
    core::w,
};
use wry::{Rect, WebView, WebViewBuilder, dpi::{PhysicalPosition, PhysicalSize}};

use crate::{barra, dati};

thread_local!(static VISTA: RefCell<Option<WebView>> = const { RefCell::new(None) });

struct Manico(HWND);

impl HasWindowHandle for Manico {
    fn window_handle(&self) -> Result<WindowHandle<'_>, HandleError> {
        let n = NonZeroIsize::new(self.0.0 as isize).ok_or(HandleError::Unavailable)?;
        Ok(unsafe { WindowHandle::borrow_raw(RawWindowHandle::Win32(Win32WindowHandle::new(n))) })
    }
}

fn area(f: HWND) -> Rect {
    let mut r = RECT::default();
    unsafe {
        let _ = GetClientRect(f, &mut r);
    }
    Rect { position: PhysicalPosition::new(0, 0).into(), size: PhysicalSize::new(r.right.max(1) as u32, r.bottom.max(1) as u32).into() }
}

unsafe extern "system" fn messaggi(f: HWND, m: u32, w: WPARAM, l: LPARAM) -> LRESULT {
    match m {
        WM_SIZE => VISTA.with(|v| {
            if let Ok(v) = v.try_borrow()
                && let Some(v) = v.as_ref()
            {
                let _ = v.set_bounds(area(f));
            }
        }),
        WM_DESTROY => {
            let vecchia = VISTA.with(|v| v.borrow_mut().take());
            drop(vecchia);
        }
        _ => {}
    }
    unsafe { DefWindowProcW(f, m, w, l) }
}

pub fn apri() {
    if VISTA.with(|v| v.borrow().is_some()) {
        return;
    }
    let url = dati::argomento("--lettore").unwrap_or_else(|| "https://player.twitch.tv/?channel=twitch&parent=localhost".into());
    unsafe {
        let Ok(qui) = GetModuleHandleW(None) else { return };
        let classe = WNDCLASSW {
            lpfnWndProc: Some(messaggi),
            hInstance: qui.into(),
            hIcon: barra::icona(0),
            hCursor: LoadCursorW(None, IDC_ARROW).unwrap_or_default(),
            lpszClassName: w!("iYokaiLettore"),
            ..Default::default()
        };
        RegisterClassW(&classe); // la seconda volta la classe c'è già: va bene così
        let come = WS_OVERLAPPEDWINDOW | WS_VISIBLE | WS_CLIPCHILDREN;
        let Ok(f) = CreateWindowExW(WINDOW_EX_STYLE(0), w!("iYokaiLettore"), w!("iYokai Lettore Nativo"), come, CW_USEDEFAULT, CW_USEDEFAULT, 1116, 719, None, None, Some(qui.into()), None)
        else {
            return;
        };
        let origine = url.clone();
        let nata = WebViewBuilder::new().with_url(&url).with_bounds(area(f)).with_navigation_handler(move |dove| dove == origine).build_as_child(&Manico(f));
        match nata {
            Ok(v) => VISTA.with(|x| *x.borrow_mut() = Some(v)),
            Err(_) => {
                let _ = DestroyWindow(f);
            }
        }
    }
}
