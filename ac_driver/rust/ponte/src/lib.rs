//! ac_driver/rust/ponte/src/lib.rs
//! ===============================
//! Il Rust visto dalle prove: la stessa domanda va al C (`tests/confronto_rust.c`) e a questa funzione, e ognuno scrive i suoi
//! risultati in fila. Nessun programma dell'utente contiene questo file. Funzioni coperte: SPEC D.18, D237
#![no_std]

use iyac_analisi::*;

#[panic_handler]
fn fermati(_: &core::panic::PanicInfo) -> ! {
    #[cfg(windows)]
    unsafe {
        core::arch::asm!("int 0x29", in("ecx") 7, options(noreturn)) // __fastfail(FAST_FAIL_FATAL_APP_EXIT)
    }
    #[cfg(not(windows))]
    unsafe {
        core::arch::asm!("ud2", options(noreturn))
    }
}

/// Numeri da 8 byte e testi chiusi da zero, uno dopo l'altro.
struct Esito<'a> {
    out: &'a mut [u8],
    n: usize,
}
impl Esito<'_> {
    fn byte(&mut self, b: &[u8]) {
        self.out[self.n..self.n + b.len()].copy_from_slice(b);
        self.n += b.len();
    }
    fn num(&mut self, v: impl Into<u64>) {
        self.byte(&v.into().to_le_bytes())
    }
    fn testo(&mut self, s: &[u8]) {
        self.byte(s);
        self.byte(&[0])
    }
}

/// Legge l'ingresso un pezzo alla volta; finito l'ingresso, zeri.
struct Domanda<'a>(&'a [u8]);
impl Domanda<'_> {
    fn byte<const N: usize>(&mut self) -> [u8; N] {
        let mut b = [0; N];
        let n = N.min(self.0.len());
        b[..n].copy_from_slice(&self.0[..n]);
        self.0 = &self.0[n..];
        b
    }
    fn n8(&mut self) -> u8 {
        self.byte::<1>()[0]
    }
    fn n16(&mut self) -> u16 {
        u16::from_le_bytes(self.byte())
    }
    fn n32(&mut self) -> u32 {
        u32::from_le_bytes(self.byte())
    }
    fn n64(&mut self) -> u64 {
        u64::from_le_bytes(self.byte())
    }
}

fn fino_a_zero(d: &[u8]) -> &[u8] {
    d.split(|&c| c == 0).next().unwrap_or_default()
}
fn largo<'a>(d: &[u8], posto: &'a mut [u16; 1500]) -> &'a [u16] {
    let mut n = 0;
    for (p, c) in posto.iter_mut().zip(d.chunks_exact(2)) {
        *p = u16::from_le_bytes([c[0], c[1]]);
        if *p == 0 {
            break;
        }
        n += 1
    }
    &posto[..n]
}

fn ram(d: &[u8], e: &mut Esito) {
    let mut banchi = [pezzi::Ram { modello: testi::Testo::VUOTO, seriale: testi::Testo::VUOTO, mb: 0 }; 16];
    let n = pezzi::ram(d, &mut banchi);
    e.num(n as u64);
    for b in &banchi[..n] {
        e.testo(b.modello.s());
        e.testo(b.seriale.s());
        e.num(b.mb);
    }
    if d.len() >= 12 {
        e.num(pezzi::cpu_uguale(d, Domanda(&d[8..]).n32()) as u64)
    }
}

fn monitor(d: &[u8], e: &mut Esito) {
    let m = pezzi::edid(d);
    e.num(m.is_some());
    if let Some(m) = m {
        e.num(m.valido);
        e.testo(&m.modello);
        e.testo(m.nome.s());
        e.num(m.seriale.is_some());
        if let Some((numero, testo)) = m.seriale {
            e.num(numero);
            e.testo(testo.s());
        }
    }
    let mut s = [0; pezzi::EDID_MAX];
    let n = pezzi::edid_struttura(d, &mut s);
    e.num(n as u64);
    e.byte(&s[..n]);
}

/// I controlli dopo la firma: con i valori del messaggio stesso, poi con uno diverso alla volta.
fn messaggio(d: &[u8], e: &mut Esito) {
    let m = torneo::leggi(d);
    e.num(m.is_some());
    let Some(m) = m else { return };
    e.num(m.azione as u64);
    e.num(m.torneo);
    e.num(m.scadenza);
    e.num(m.firmata as u64);
    for b in [m.build, m.sessione, m.nonce] {
        e.byte(&b)
    }
    e.byte(&m.firma);
    let altro = [0x5A; 32];
    let giusto = |ora| torneo::Atteso {
        azione: m.azione,
        torneo: m.torneo,
        build: &m.build,
        sessione: &m.sessione,
        nonce: Some(&m.nonce),
        ora,
    };
    let mut prova = |a: torneo::Atteso| e.num(torneo::controlla(&m, &a).map_or_else(|r| r as u64, |()| 0));
    for d in [0, 1, 600, 900, 901, 72 * 3600 + 300, 72 * 3600 + 301] {
        prova(giusto(m.scadenza.saturating_sub(d)))
    }
    let prima = m.scadenza.wrapping_sub(1);
    prova(torneo::Atteso { nonce: None, ..giusto(m.scadenza + 1) });
    prova(torneo::Atteso { azione: m.azione + 1, ..giusto(prima) });
    prova(torneo::Atteso { torneo: 0, ..giusto(prima) });
    prova(torneo::Atteso { build: &altro, ..giusto(prima) });
    prova(torneo::Atteso { sessione: &altro, ..giusto(prima) });
    prova(torneo::Atteso { nonce: Some(&altro), ..giusto(prima) });
}
fn firmware(d: &[u8], e: &mut Esito) {
    let b = smbios::bios(d);
    e.num(b.is_some());
    if let Some(b) = b {
        for t in [b.produttore, b.versione, b.data] {
            e.testo(t.s())
        }
        e.num(b.maggiore);
        e.num(b.minore);
    }
    let s = smbios::scheda(d);
    e.num(s.is_some());
    if let Some((produttore, prodotto)) = s {
        e.testo(produttore.s());
        e.testo(prodotto.s());
    }
    let i = smbios::identita(d);
    e.num(i.is_some());
    let i = i.unwrap_or_default();
    for t in [i.sistema, i.scheda] {
        e.num(t.is_some());
        e.testo(t.as_ref().map_or(&[], |t| t.s()));
    }
    e.num(i.uuid.is_some());
    e.byte(&i.uuid.unwrap_or_default());
    e.num(i.segnaposto);
    if i.sistema.is_some() || i.scheda.is_some() {
        e.num(i.telaio)
    }
}

fn schermi(d: &[u8], e: &mut Esito) {
    e.num(pezzi::schermi_validi(d))
}

fn dischi(d: &[u8], e: &mut Esito) {
    let s = pezzi::nvme(d);
    e.num(s.is_some());
    let (ore, cicli, scritti) = s.unwrap_or_default();
    for v in [ore, cicli, scritti] {
        e.num(v)
    }
}

fn registro_di_avvio(d: &[u8], e: &mut Esito) {
    let mut out = [0; 400];
    for max in [400, 72] {
        let p = tcg::pcr0(d, &mut out[..max]);
        e.num(p.is_some());
        if let Some(p) = p {
            e.num(p.algoritmo);
            e.num(p.eventi);
            e.num(p.troncato);
            e.num(p.byte as u64);
            e.byte(&out[..p.byte]);
        }
    }
    let mut eventi = [tcg::EventoPcr { pcr: 0, digest: [0; 32] }; 5];
    let p = tcg::pcr_sha256(d, &mut eventi);
    e.num(p.is_some());
    if let Some(p) = p {
        e.num(p.localita);
        e.num(p.troncato);
        e.num(p.eventi as u64);
        for v in &eventi[..p.eventi] {
            e.num(v.pcr);
            e.byte(&v.digest);
        }
    }
}

/// Una funzione PCI e la sua porta: la seconda è la prima con qualche byte cambiato.
fn pci(d: &[u8], e: &mut Esito) {
    let mut q = Domanda(d);
    let (casuale, lungo) = (q.n32(), q.n8());
    let mut cfg = [0; pcie::BYTE];
    let n = q.0.len().min(pcie::BYTE);
    cfg[..n].copy_from_slice(&q.0[..n]);
    let misura = [pcie::BYTE, 256, 255, 700][usize::from(lungo & 3)];
    let a = pcie::analizza(&cfg[..misura]);
    e.num(a.lunghezza as u64);
    for v in [a.ha_pcie, a.spazio_esteso, a.catena_vuota, a.catena_rotta, a.vpd, a.rom_abilitata(), a.xilinx7] {
        e.num(v)
    }
    for v in [a.tipo_porta, a.massimo.velocita, a.massimo.larghezza, a.corrente.velocita, a.corrente.larghezza, a.firma] {
        e.num(v)
    }
    for v in [a.ats, a.dsn_zero] {
        e.num(v.map_or(0u32, |v| 1 + u32::from(v)))
    }
    e.num(a.rom.unwrap_or(0));
    e.num(a.aer.is_some());
    e.num(a.aer.unwrap_or_default().0);
    e.num(a.aer.unwrap_or_default().1);
    e.num(a.sriov.is_some());
    let s = a.sriov.unwrap_or_default();
    e.num(s.abilitato);
    for v in [s.totali, s.attivi, s.offset, s.passo, s.id_vf] {
        e.num(v)
    }
    e.num(a.capacita().len() as u64);
    for c in a.capacita() {
        e.num(c.0);
        e.num(c.1);
    }
    e.num(pcie::impronta_stabile(&cfg[..misura]));
    let domanda = pcie::domanda_falsa(&cfg[..misura], &a, casuale);
    e.num(domanda.map_or(0, |d| d.0) as u64);
    e.num(domanda.map_or(0u32, |d| if d.1 { 1 } else { 2 }));
    cfg[casuale as usize % 256] ^= lungo;
    let porta = pcie::analizza(&cfg);
    for v in [
        pcie::confronta(&a, None),
        pcie::confronta(&a, Some(&porta)),
        pcie::confronta(&a, Some(&a)),
        pcie::aer_porta(None),
        pcie::aer_porta(Some(&a)),
    ] {
        e.num(v)
    }
    e.num(pcie::sonda_attesa_secondi(casuale));
    e.num(pcie::sonda_falsa(casuale));
}

fn errori_dma(d: &[u8], e: &mut Esito) {
    let mut q = Domanda(d);
    let (basso, alto, whea, mac) = (q.n32(), q.n32(), q.n8(), q.byte::<6>());
    let vicino = [
        alto.to_le_bytes()[3],
        alto.to_le_bytes()[2],
        alto.to_le_bytes()[1],
        (basso >> 16) as u8,
        (basso >> 8) as u8,
        basso as u8,
    ];
    let mut foto = [dma::Foto::VUOTA; 2];
    while !q.0.is_empty() {
        let v = q.n8();
        foto[usize::from(v & 1)].aggiungi(dma::Errore {
            unita: (v >> 1 & 1).into(),
            indice: (v >> 2 & 3).into(),
            sid: (v >> 4 & 3).into(),
            motivo: (v >> 6).into(),
        });
    }
    let [a, b] = &foto;
    e.num(a.errori().len() as u64);
    e.num(dma::spariti(a, b));
    e.num(dma::spariti(b, a));
    e.num(dma::cancellati_senza_whea(a, b, (whea & 1).into(), (whea >> 1 & 1).into()));
    e.num(dma::attesa_secondi(basso));
    e.num(dma::dsn_oui(alto));
    e.num(dma::dsn_vuoto(basso, alto));
    for m in [mac, vicino] {
        e.num(dma::mac_oui(&m));
        e.num(dma::mac_locale(&m));
        e.num(dma::mac_valido(&m));
        e.num(dma::dsn_da_mac(basso, alto, &m));
    }
}

fn smi(d: &[u8], e: &mut Esito) {
    let (mut q, mut c, mut totale, mut ms) = (Domanda(d), smm::Contatore::NUOVO, 0u64, 0u64);
    while !q.0.is_empty() {
        let (come, quanto) = (q.n8(), q.n16());
        match come & 15 {
            0 => totale = q.n64(),
            1 => ms = q.n64(),
            _ => {
                totale = totale.wrapping_add(quanto.into());
                ms = ms.wrapping_add(990 + u64::from(come))
            }
        }
        c.aggiungi(totale, ms);
    }
    let r = c.riassunto();
    for v in [r.media_al_secondo, r.massimo_al_secondo, r.deviazione, r.coefficiente] {
        e.num(v.to_bits())
    }
    for v in [r.intervalli, r.attivi, r.azzerati, r.regolare.into()] {
        e.num(v)
    }
}

fn buchi(d: &[u8], e: &mut Esito) {
    let mut q = Domanda(d);
    let n = usize::from(q.n8() % 66);
    let mut core = [smm::Core::default(); 66];
    for c in &mut core[..n] {
        let testa = q.n8();
        c.valido = testa & 0x80 == 0;
        c.visti = if testa & 0x7F == 0x7F { q.n32() >> 8 } else { (testa & 15).into() };
        for b in &mut c.buchi {
            let grande = if testa & 0x40 != 0 { 20 } else { 0 };
            *b = smm::Buco { inizio_us: u32::from(q.n8()) << grande, durata_us: u32::from(q.n8()) << grande }
        }
    }
    let r = smm::buchi(&core[..n]);
    for v in [r.core_validi, r.totali, r.globali, r.solo_un_core, r.durata_max_us, r.durata_tot_us] {
        e.num(v)
    }
}

fn protezioni(d: &[u8], e: &mut Esito) {
    let mut q = Domanda(d);
    let (letti, chi) = (q.n8(), q.n8());
    let mut se = |bit: u32| {
        let v = q.n64();
        (letti >> bit & 1 != 0).then_some(v)
    };
    let r = smm::Registri {
        intel: chi & 1 != 0,
        amd: chi & 2 != 0,
        boot_guard: se(0),
        feature_control: se(1),
        smrr_mask: se(2),
        hwcr: se(3),
        smramc: se(4).map(|v| v as u32),
        bios_cntl: se(5).map(|v| v as u32),
        smi_en: se(6).map(|v| v as u32),
    };
    e.num(smm::protezioni(&r));
}

fn elenco_overlay(d: &[u8], e: &mut Esito) {
    let mut o = overlay::Dati::VUOTI;
    o.carica(d);
    e.num(o.righe_scartate);
    e.num(o.programmi.len() as u64);
    for p in o.programmi.iter() {
        e.testo(p.nome.s());
        for elenco in [p.exe.iter().count(), p.cartelle.iter().count()] {
            e.num(elenco as u64)
        }
        for t in p.exe.iter().chain(p.cartelle.iter()) {
            e.testo(t.s())
        }
    }
    e.num(o.oggetti.len() as u64);
    for x in o.oggetti.iter() {
        e.testo(x.nome.s());
        e.num(x.tipo as u32);
        e.testo(x.modello.s());
    }
    for i in 0..d.len().min(200) {
        e.num(o.programma_noto(fino_a_zero(&d[i..])).map_or(u64::MAX, |i| i as u64))
    }
}

/// Un modello con jolly e un nome, separati da zero.
fn jolly(d: &[u8], e: &mut Esito) {
    let modello = fino_a_zero(d);
    e.num(overlay::corrisponde(modello, fino_a_zero(d.get(modello.len() + 1..).unwrap_or_default())))
}

fn impostazioni_discord(d: &[u8], e: &mut Esito) {
    let i = overlay::impostazioni(d);
    e.num(i.scartate);
    e.num(i.voci.len() as u64);
    for v in i.voci.iter() {
        e.testo(v.chiave.s());
        e.testo(v.valore.s());
        e.num(v.tipo as u32);
    }
    e.num(i.overlay_spento().map_or(2, u32::from));
}

fn dal_desktop(d: &[u8], e: &mut Esito) {
    let a = overlay::aiutante(d, 8);
    e.num(a.is_some());
    let Some(a) = a else { return };
    e.num(a.gioco_visto);
    e.num(a.finestre_scartate);
    e.num(a.impostazioni_lette);
    e.num(a.programma.map_or(u32::MAX, |p| p as u32));
    e.num(a.impostazioni.scartate);
    for v in a.impostazioni.voci.iter() {
        e.testo(v.chiave.s());
        e.testo(v.valore.s());
        e.num(v.tipo as u32);
    }
    for f in a.finestre() {
        e.num(f.hwnd);
        for v in [f.pid, f.flags, f.affinita, f.copre, f.cattura as i32 as u32] {
            e.num(v)
        }
        e.testo(f.exe);
        e.testo(f.classe);
    }
}

fn usb(d: &[u8], e: &mut Esito) {
    let mut q = Domanda(d);
    let mut x = input::Dispositivo::default();
    x.classe = input::Classe(q.n8(), q.n8(), q.n8());
    x.velocita = (q.n8() & 3).into();
    let varie = q.n8();
    (x.ha_produttore, x.ha_prodotto) = (varie & 1 != 0, varie & 2 != 0);
    for _ in 0..varie >> 4 {
        let v = q.n8();
        x.aggiungi_hid(input::Hid {
            pagina: (v & 1).into(),
            uso: (v >> 1 & 7).into(),
            lunghezza: (v >> 4).into(),
            pulsanti: 5,
            valori: 3,
            nodi: 1,
        });
    }
    let letto = x.leggi_configurazione(q.0);
    e.num(letto);
    if letto {
        e.num(x.interfacce().len() as u64);
        for i in x.interfacce() {
            for v in [i.classe.0.into(), i.classe.1.into(), i.classe.2.into(), i.endpoint, i.intervallo.into(), i.pacchetto] {
                e.num(v)
            }
        }
    }
    for v in [x.tipo(), x.segnali(varie & 4 != 0, varie & 8 != 0), x.impronta(), x.periodo_endpoint_us()] {
        e.num(v)
    }
    let mut posto = [0; 1500];
    e.num(input::formato_seriale(largo(d, &mut posto)));
}

fn statistiche(s: &movimento::Statistiche, e: &mut Esito) {
    for v in [
        s.rapporti,
        s.intervalli,
        s.media_us,
        s.cv_x1000,
        s.min_us,
        s.tratti,
        s.lineari,
        s.acc_costante,
        s.scatti,
        s.inversioni,
        s.uguali,
        s.movimenti,
    ] {
        e.num(v)
    }
}

fn mouse(d: &[u8], e: &mut Esito) {
    let (mut q, mut m, mut us, mut fermo) = (Domanda(d), movimento::Movimento::default(), 0u64, (0, 0));
    while !q.0.is_empty() {
        let come = q.n8();
        let quante = 1 + u32::from(come >> 4) * 3;
        match come & 15 {
            0 => us = us.saturating_sub(q.n16().into()),
            1 => us = us.saturating_add(q.n32().into()),
            2 => fermo = (q.n32() as i32, q.n32() as i32),
            3 | 4 => fermo = (i32::from(q.n16() as i16), i32::from(q.n16() as i16)),
            _ => fermo = (i32::from(q.n8() as i8), i32::from(q.n8() as i8)),
        }
        for i in 0..quante {
            us = us.saturating_add(125 + u64::from(come & 7) * 125);
            m.aggiungi(us, fermo.0.saturating_add((i & u32::from(come >> 3 & 1)) as i32), fermo.1);
        }
    }
    let s = m.chiudi();
    statistiche(&s, e);
    for p in [0, 125, 1000] {
        e.num(s.segnali(p))
    }
}

fn input_dal_desktop(d: &[u8], e: &mut Esito) {
    let r = movimento::risultato(d);
    e.num(r.is_some());
    let Some(r) = r else { return };
    e.num(r.durata_ms);
    e.num(r.scartati);
    for x in r.dispositivi() {
        e.num(x.vid);
        e.num(x.pid);
        e.num(x.id);
        e.num(x.gamepad);
        statistiche(&x.s, e);
        e.num(x.s.segnali(1000));
    }
}

fn chip_tpm(d: &[u8], e: &mut Esito) {
    e.byte(&tpm::COMANDO_PROPRIETA);
    let p = tpm::proprieta(d);
    e.num(p.is_some());
    if let Some(p) = p {
        e.num(p.produttore);
        e.testo(p.vendor.s());
        e.num(p.firmware.is_some());
        e.num(p.firmware.unwrap_or(0));
    }
    e.num(tpm::chiave_attestata_valida(d));
    let q = tpm::qualifica(fino_a_zero(d), &[7; 32]);
    e.num(q.is_some());
    e.byte(&q.unwrap_or([0; 64]));
}

fn istanze(d: &[u8], e: &mut Esito) {
    let s = identita::setupapi(d, 20_260_101_000_000);
    for v in [s.sezioni, s.tpm, s.disco] {
        e.num(v)
    }
    e.num(s.primo);
    let t = fino_a_zero(d);
    e.num(identita::istanza_esterna(t));
    e.num(identita::antenato_esterno(t, false));
    e.num(identita::mac_fisico(4, t));
    e.num(identita::mac_fisico(5, t));
    let m = identita::disco_modello(t);
    e.num(m.is_some());
    e.testo(m.as_ref().map_or(&[], |m| m.s()));
    e.num(testi::segnaposto(t));
}

fn percorsi(d: &[u8], e: &mut Esito) {
    let (mut posto, mut finestre) = ([0; 1500], [0; 1500]);
    let immagine = largo(d, &mut posto);
    e.num(identita::mouse_ps2(immagine));
    let windows = largo(b"C\0:\0\\\0W\0i\0n\0d\0o\0w\0s\0", &mut finestre);
    let mut scrivi = |p: Option<&[u16]>| {
        e.num(p.is_some());
        for &c in p.unwrap_or_default() {
            e.num(c)
        }
    };
    scrivi(identita::percorso_driver::<260>(immagine, windows).as_ref().map(|p| &p.c[..p.n]));
    scrivi(identita::percorso_driver::<24>(immagine, windows).as_ref().map(|p| &p.c[..p.n]));
}

fn codice(d: &[u8], e: &mut Esito) {
    let mut q = Domanda(d);
    let (maschera, quanti, v) = (q.n8(), q.n8() % 5, q.n8());
    e.num(autocontrollo::segnali((maschera & 0x3F).into()).count() as u64);
    for s in autocontrollo::segnali((maschera & 0x3F).into()) {
        e.testo(s.as_bytes())
    }
    let c_e = v & 1 != 0;
    e.num(autocontrollo::porta_agganciata(c_e.then_some((v >> 1 & 1).into())));
    e.num(autocontrollo::oggetto_agganciato(i32::from(v >> 2) - 1));
    e.num(autocontrollo::flags_agganciati(c_e.then_some((v >> 1 & 1).into())));
    let mut saltare = [(0, 0); 5];
    for s in &mut saltare[..usize::from(quanti)] {
        *s = (q.n8().into(), (q.n8() % 9).into())
    }
    let meta = q.0.len() / 2;
    e.num(autocontrollo::confronta(&q.0[..meta], &q.0[meta..2 * meta], &saltare[..usize::from(quanti)]) as u32);
}

fn numeri(d: &[u8], e: &mut Esito) {
    let mut q = Domanda(d);
    let grandezza = q.n8() % 8;
    let mut lato = || (q.n32() as i32) >> (12 + grandezza);
    let (a, b) = ([lato(), lato(), lato(), lato()], [lato(), lato(), lato(), lato()]);
    e.num(overlay::copertura(a, b));
    let (riuscita, campioni, non_neri) = (q.n8() & 7 != 0, q.n16(), q.n16() >> 3);
    e.num(overlay::cattura_esito(riuscita, campioni.into(), non_neri.into()) as i32 as u32);
    e.num(overlay::giudica_finestra((q.n8() & 0x3F).into()));
    let ore = identita::ore_dopo(q.n64(), q.n64());
    e.num(ore.is_some());
    e.num(ore.unwrap_or(0));
    let (x, y, z) = (q.n8(), q.n8(), q.n8());
    e.num(identita::nella_finestra(x.into(), y.into(), z.into()));
    e.num(identita::aggiornamento_funzionalita(x & 1 != 0, u64::from(y) << 36, u64::from(z) << 36));
    let bit = 1 << (x & 31);
    for nomi in [&pcie::NOMI[..], &smm::NOMI, &overlay::NOMI, &input::NOMI, &movimento::NOMI] {
        e.testo(testi::nome(nomi, bit).as_bytes())
    }
}

const PEZZI: [fn(&[u8], &mut Esito); 24] = [
    ram,
    monitor,
    messaggio,
    firmware,
    schermi,
    dischi,
    registro_di_avvio,
    pci,
    errori_dma,
    smi,
    buchi,
    protezioni,
    elenco_overlay,
    jolly,
    impostazioni_discord,
    dal_desktop,
    usb,
    mouse,
    input_dal_desktop,
    chip_tpm,
    istanze,
    percorsi,
    codice,
    numeri,
];

/// # Safety
/// `d` punta a `n` byte leggibili e `out` a `max` byte scrivibili.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn RRisponde(quale: u32, d: *const u8, n: usize, out: *mut u8, max: usize) -> usize {
    let (d, out) = unsafe { (core::slice::from_raw_parts(d, n), core::slice::from_raw_parts_mut(out, max)) };
    let mut e = Esito { out, n: 0 };

    PEZZI[quale as usize % PEZZI.len()](d, &mut e);
    e.n
}
