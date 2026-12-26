//! ac_driver/rust/servizio/build.rs
//! ================================
//! Opzioni del linker di Windows: CET (shadow stack), DLL solo da System32, libreria C statica.
//! Funzioni coperte: D237

fn main() {
    println!("cargo:rerun-if-changed=build.rs");
    if std::env::var("CARGO_CFG_TARGET_ENV").as_deref() == Ok("msvc") {
        for opzione in
            ["/SUBSYSTEM:CONSOLE", "/CETCOMPAT", "/DEPENDENTLOADFLAG:0x800", "/HIGHENTROPYVA", "/NXCOMPAT", "/DYNAMICBASE"]
        {
            println!("cargo:rustc-link-arg-bins={opzione}");
        }
    }
}
