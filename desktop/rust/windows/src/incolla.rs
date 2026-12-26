//! desktop/rust/windows/src/incolla.rs
//! ===================================
//! «Incolla in Discord»: trova le finestre di Discord, ne porta una in primo piano e preme Ctrl+V. Mai Invio, mai testo.
//! Funzioni coperte: D182, #189

use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
    INPUT, INPUT_0, INPUT_KEYBOARD, KEYBDINPUT, KEYEVENTF_KEYUP, SendInput, VK_CONTROL, VK_V,
};
use windows_sys::Win32::UI::WindowsAndMessaging::{GetWindowTextLengthW, SW_RESTORE, SetForegroundWindow, ShowWindow};

use crate::finestre::{Finestra, eseguibile};

const DISCORD: [&str; 4] = ["discord.exe", "discordptb.exe", "discordcanary.exe", "discorddevelopment.exe"];

/// Quelle visibili e con un titolo, dalla più in alto.
pub fn finestre_di_discord() -> Vec<Finestra> {
    let vera = |f: &Finestra| f.visibile() && unsafe { GetWindowTextLengthW(f.0) } > 0;
    let sua = |f: &Finestra| eseguibile(f.pid()).is_some_and(|e| DISCORD.contains(&e.as_str()));
    Finestra::tutte().into_iter().filter(vera).filter(sua).collect()
}

pub fn porta_in_primo_piano(f: Finestra) {
    if f.ridotta() {
        unsafe { ShowWindow(f.0, SW_RESTORE) };
    }
    unsafe { SetForegroundWindow(f.0) };
}

/// Ctrl giù, V giù, V su, Ctrl su. Falso se Windows non li ha accettati tutti.
pub fn premi_ctrl_v() -> bool {
    let tasto = |codice, flag| INPUT {
        r#type: INPUT_KEYBOARD,
        Anonymous: INPUT_0 { ki: KEYBDINPUT { wVk: codice, dwFlags: flag, ..Default::default() } },
    };
    let su = KEYEVENTF_KEYUP;
    let eventi = [tasto(VK_CONTROL, 0), tasto(VK_V, 0), tasto(VK_V, su), tasto(VK_CONTROL, su)];
    unsafe { SendInput(eventi.len() as u32, eventi.as_ptr(), size_of::<INPUT>() as i32) as usize == eventi.len() }
}
