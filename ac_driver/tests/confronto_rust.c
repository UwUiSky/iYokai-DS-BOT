/*
 * ac_driver/tests/confronto_rust.c
 * ================================
 * La stessa domanda al C e al Rust (D237): ognuno scrive i suoi risultati in fila (numeri da 8 byte, testi chiusi da zero) e la
 * prima differenza ferma il fuzzer. Il buffer ha la misura ESATTA, così ASan vede ogni byte di troppo.
 * Primo byte: quale pezzo, nell'ordine di `PEZZI` in `rust/ponte/src/lib.rs`. Si compila con -fshort-wchar, come su Windows.
 * Funzioni coperte: SPEC D.18, D237
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "autocontrollo_analisi.h"
#include "bios_analisi.h"
#include "dma_analisi.h"
#include "input_analisi.h"
#include "overlay_analisi.h"
#include "pcie_analisi.h"
#include "pezzi_analisi.h"
#include "smbios_analisi.h"
#include "smm_analisi.h"
#include "torneo_analisi.h"
#include "tpm_analisi.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;

size_t RRisponde(u32 quale, const u8 *d, size_t n, u8 *out, size_t max);

/* ---- risultati ---- */
static u8 g_c[1u << 17], g_r[1u << 17];
static size_t g_n;

static void Byte(const void *b, size_t n) { memcpy(g_c + g_n, b, n); g_n += n; }
static void Num(u64 v) { Byte(&v, 8); }
static void Testo(const char *s) { Byte(s, strlen(s) + 1); }
static void Bit(double v) { Byte(&v, 8); }

/* ---- domanda: un pezzo alla volta; finito l'ingresso, zeri ---- */
typedef struct { const u8 *p; size_t n; } Q;

static u64 Prendi(Q *q, unsigned byte)
{
    u64 v = 0;
    unsigned k = q->n < byte ? (unsigned)q->n : byte;
    memcpy(&v, q->p, k);
    q->p += k;
    q->n -= k;
    return v;
}
#define N8(q)  ((u32)Prendi(q, 1))
#define N16(q) ((u32)Prendi(q, 2))
#define N32(q) ((u32)Prendi(q, 4))
#define N64(q) Prendi(q, 8)

/* Copia chiusa da zero, della misura esatta. */
static char *Chiuso(const u8 *d, size_t n)
{
    size_t k = strnlen((const char *)d, n);
    char *t = malloc(k + 1);
    memcpy(t, d, k);
    t[k] = 0;
    return t;
}
static u16 *Largo(const u8 *d, size_t n, unsigned *quanti)
{
    u16 *t = malloc((n / 2 + 1) * 2);
    unsigned k = 0;
    while (k < n / 2 && k < 1500) {
        memcpy(t + k, d + 2 * k, 2);
        if (t[k] == 0) break;
        k++;
    }
    t[k] = 0;
    *quanti = k;
    return t;
}

/* ---- pezzi ---- */
static void Ram(const u8 *d, unsigned n)
{
    IYAC_RAM r[16];
    unsigned i, firma, k = IyacSmbiosRam(d, n, r, 16);
    Num(k);
    for (i = 0; i < k; i++) { Testo(r[i].modello); Testo(r[i].seriale); Num(r[i].mb); }
    if (n < 12) return;
    memcpy(&firma, d + 8, 4);
    Num((u64)(long long)IyacSmbiosCpuUguale(d, n, firma));
}

static void Monitor(const u8 *d, unsigned n)
{
    IYAC_EDID m;
    u8 s[IYAC_EDID_MAX];
    unsigned k = IyacEdidStruttura(d, n, s);
    IyacEdidLeggi(d, n, &m);
    Num(k != 0);
    if (k != 0) {
        Num(m.valido != 0);
        Testo(m.modello);
        Testo(m.nome);
        Num(m.seriale[0] != 0);
        if (m.seriale[0] != 0) { Num(strtoul(m.seriale, NULL, 16)); Testo(m.seriale + 9); }
    }
    Num(k);
    Byte(s, k);
}

static void Messaggio(const u8 *d, unsigned n)
{
    IYAC_TORNEO_MSG m;
    u8 altro[32];
    unsigned i;
    int k = IyacTorneoLeggi((const char *)d, n, &m);
    static const u64 distanza[] = { 0, 1, 600, 900, 901, 72 * 3600 + 300, 72 * 3600 + 301 };
    Num(k != 0);
    if (!k) return;
    Num((u64)m.azione); Num(m.torneo); Num(m.scadenza); Num(m.lunghezzaFirmata);
    Byte(m.build, 32); Byte(m.sessione, 32); Byte(m.nonce, 32); Byte(m.firma, 64);
    memset(altro, 0x5A, sizeof(altro));
#define CONTROLLA(...) Num((u64)IyacTorneoControlla(&m, __VA_ARGS__))
    for (i = 0; i < sizeof(distanza) / sizeof(distanza[0]); i++)
        CONTROLLA(m.azione, m.torneo, m.build, m.sessione, m.nonce, m.scadenza > distanza[i] ? m.scadenza - distanza[i] : 0);
    CONTROLLA(m.azione, m.torneo, m.build, m.sessione, NULL, m.scadenza + 1);
    CONTROLLA(m.azione + 1, m.torneo, m.build, m.sessione, m.nonce, m.scadenza - 1);
    CONTROLLA(m.azione, 0, m.build, m.sessione, m.nonce, m.scadenza - 1);
    CONTROLLA(m.azione, m.torneo, altro, m.sessione, m.nonce, m.scadenza - 1);
    CONTROLLA(m.azione, m.torneo, m.build, altro, m.nonce, m.scadenza - 1);
    CONTROLLA(m.azione, m.torneo, m.build, m.sessione, altro, m.scadenza - 1);
}

static void Firmware(const u8 *d, unsigned n)
{
    IYAC_SMBIOS_BIOS b;
    IYAC_SMBIOS_ID i;
    char produttore[IYAC_BIOS_TESTO_MAX], prodotto[IYAC_BIOS_TESTO_MAX];
    int k = IyacSmbiosTipo0(d, n, &b);
    Num(k != 0);
    if (k) { Testo(b.produttore); Testo(b.versione); Testo(b.data); Num(b.maggiore); Num(b.minore); }
    k = IyacSmbiosScheda(d, n, produttore, prodotto);
    Num(k != 0);
    if (k) { Testo(produttore); Testo(prodotto); }
    k = IyacSmbiosIdentita(d, n, &i);
    Num(k != 0);
    Num(i.sistema != 0); Testo(i.sistemaSeriale);
    Num(i.scheda != 0); Testo(i.schedaSeriale);
    Num(i.uuid != 0); Byte(i.uuidByte, 16);
    Num(i.segnaposto);
    if (k) Num(i.telaio);
}

static void Schermi(const u8 *d, unsigned n)
{
    IYAC_SCHERMI s;
    if (n == sizeof(s)) memcpy(&s, d, n);
    Num(n == sizeof(s) && IyacSchermiConvalida(&s, n));
}

static void Dischi(const u8 *d, unsigned n)
{
    u64 v[3] = { 0 };
    unsigned i;
    Num(IyacNvmeSalute(d, n, v, v + 1, v + 2) != 0);
    for (i = 0; i < 3; i++) Num(v[i]);
}

static void RegistroDiAvvio(const u8 *d, unsigned n)
{
    static const unsigned misure[] = { 400, 72 };
    IYAC_TCG_EVENTO eventi[5];
    IYAC_TCG_PCR p;
    unsigned i;
    for (i = 0; i < 2; i++) {
        u8 *out = malloc(misure[i]);
        IYAC_TCG_PCR0 r;
        int k = IyacTcgPcr0(d, n, out, misure[i], &r);
        Num(k != 0);
        if (k) { Num(r.algoritmo); Num(r.eventi); Num(r.troncato != 0); Num(r.byte); Byte(out, r.byte); }
        free(out);
    }
    Num(IyacTcgPcrSha256(d, n, eventi, 5, &p) != 0);
    if (!p.letto) return;
    Num(p.localita); Num(p.troncato != 0); Num(p.eventi);
    for (i = 0; i < p.eventi; i++) { Num(eventi[i].pcr); Byte(eventi[i].digest, 32); }
}

static void Pci(const u8 *d, unsigned n)
{
    static const unsigned misure[] = { 4096, 256, 255, 700 };
    static u8 cfg[4096];
    IYAC_PCIE_INFO a, porta;
    unsigned i, dove = 0, domanda;
    Q q = { d, n };
    u32 casuale = N32(&q), lungo = N8(&q), misura = misure[lungo & 3];
    u8 *esatto = malloc(misura);
    memset(cfg, 0, sizeof(cfg));
    memcpy(cfg, q.p, q.n < 4096 ? q.n : 4096);
    memcpy(esatto, cfg, misura);
    IyacPcieAnalizza(esatto, misura, &a);
    Num(a.lunghezza);
    Num(a.haPcie != 0); Num(a.spazioEsteso != 0); Num(a.catenaVuota != 0); Num(a.catenaRotta != 0); Num(a.vpd != 0);
    Num(a.romAbilitata != 0); Num(a.xilinx7 != 0);
    Num(a.tipoPorta); Num(a.velMax); Num(a.larMax); Num(a.velCorr); Num(a.larCorr); Num(a.firma);
    Num(a.ats ? 1 + (a.atsAbilitato != 0) : 0); Num(a.dsn ? 1 + (a.dsnZero != 0) : 0);
    Num(a.romBar ? a.romValore : 0);
    Num(a.aer != 0); Num(a.aerUncor); Num(a.aerCor);
    Num(a.sriov != 0); Num(a.sriovAbilitato != 0);
    Num(a.sriovTotali); Num(a.sriovAttivi); Num(a.sriovOffset); Num(a.sriovPasso); Num(a.sriovIdVf);
    Num(a.nCap);
    for (i = 0; i < a.nCap; i++) { Num(a.capId[i]); Num(a.capOffset[i]); }
    Num(IyacPcieImprontaStabile(esatto, misura));
    domanda = IyacPcieDomandaFalsa(esatto, misura, &a, casuale, &dove);
    Num(dove); Num(domanda);
    cfg[casuale % 256] ^= (u8)lungo;
    IyacPcieAnalizza(cfg, 4096, &porta);
    Num(IyacPcieConfronta(&a, NULL)); Num(IyacPcieConfronta(&a, &porta)); Num(IyacPcieConfronta(&a, &a));
    Num(IyacPcieAerPorta(NULL)); Num(IyacPcieAerPorta(&a));
    Num(IyacSondaAttesaSecondi(casuale)); Num(IyacSondaTipo(casuale) == IYAC_SONDA_FALSA);
    free(esatto);
}

static void ErroriDma(const u8 *d, unsigned n)
{
    Q q = { d, n };
    u32 basso = N32(&q), alto = N32(&q), whea = N8(&q), i;
    u64 grezzo = Prendi(&q, 6);
    u8 mac[2][6] = { { 0 }, { (u8)(alto >> 24), (u8)(alto >> 16), (u8)(alto >> 8), (u8)(basso >> 16), (u8)(basso >> 8), (u8)basso } };
    static IYAC_DMA_FOTO f[2];
    memcpy(mac[0], &grezzo, 6);
    memset(f, 0, sizeof(f));
    while (q.n) {
        u32 v = N8(&q);
        IyacDmaFotoAggiungi(&f[v & 1], v >> 1 & 1, v >> 2 & 3, v >> 4 & 3, v >> 6);
    }
    Num(f[0].n);
    Num(IyacDmaSpariti(&f[0], &f[1])); Num(IyacDmaNuovi(&f[0], &f[1]));
    Num(IyacDmaCancellatiSenzaWhea(&f[0], &f[1], whea & 1, whea >> 1 & 1));
    Num(IyacDmaAttesaSecondi(basso)); Num(IyacDsnOui(alto)); Num(IyacDsnVuoto(basso, alto) != 0);
    for (i = 0; i < 2; i++) {
        Num(IyacMacOui(mac[i])); Num(IyacMacLocale(mac[i]) != 0); Num(IyacMacValido(mac[i]) != 0);
        Num(IyacDsnDaMac(basso, alto, mac[i]) != 0);
    }
}

static void Smi(const u8 *d, unsigned n)
{
    Q q = { d, n };
    u64 totale = 0, ms = 0;
    IYAC_SMI_STATS s;
    IYAC_SMI_RIASSUNTO r;
    IyacSmiInizia(&s);
    while (q.n) {
        u32 come = N8(&q), quanto = N16(&q);
        if ((come & 15) == 0) totale = N64(&q);
        else if ((come & 15) == 1) ms = N64(&q);
        else { totale += quanto; ms += 990 + come; }
        IyacSmiAggiungi(&s, totale, ms);
    }
    IyacSmiRiassumi(&s, &r);
    Bit(r.mediaAlSecondo); Bit(r.massimoAlSecondo); Bit(r.deviazione); Bit(r.coefficiente);
    Num(r.intervalli); Num(r.attivi); Num(r.azzerati); Num(r.regolare != 0);
}

static void Buchi(const u8 *d, unsigned n)
{
    Q q = { d, n };
    u32 quanti = N8(&q) % 66, i, k;
    static IYAC_BUCHI_CORE c[66];
    IYAC_BUCHI_RIASSUNTO r;
    memset(c, 0, sizeof(c));
    for (i = 0; i < quanti; i++) {
        u32 testa = N8(&q), grande = testa & 0x40 ? 20 : 0;
        c[i].valido = (testa & 0x80) == 0;
        c[i].n = (testa & 0x7F) == 0x7F ? N32(&q) >> 8 : testa & 15;
        for (k = 0; k < IYAC_BUCHI_PER_CORE; k++) {
            c[i].g[k].offsetUs = N8(&q) << grande;
            c[i].g[k].lengthUs = N8(&q) << grande;
        }
    }
    IyacBuchiAnalizza(c, quanti, &r);
    Num(r.coreValidi); Num(r.buchiTotali); Num(r.globali); Num(r.soloUnCore); Num(r.lunghezzaMax); Num(r.lunghezzaTot);
}

static void Protezioni(const u8 *d, unsigned n)
{
    Q q = { d, n };
    u32 letti = N8(&q), chi = N8(&q);
    IYAC_SMM_REGISTRI r;
    memset(&r, 0, sizeof(r));
    r.intel = chi & 1; r.amd = chi & 2;
    r.bootGuardLetto = letti & 1; r.bootGuard = N64(&q);
    r.featureLetto = letti & 2; r.featureControl = N64(&q);
    r.smrrLetto = letti & 4; r.smrrMask = N64(&q);
    r.hwcrLetto = letti & 8; r.hwcr = N64(&q);
    r.smramcLetto = letti & 16; r.smramc = (u32)N64(&q);
    r.biosCntlLetto = letti & 32; r.biosCntl = (u32)N64(&q);
    r.smiEnLetto = letti & 64; r.smiEn = (u32)N64(&q);
    Num(IyacSmmProtezioni(&r));
}

static void ElencoOverlay(const u8 *d, unsigned n)
{
    static IYAC_OV_DATI o;
    unsigned i, k;
    IyacOverlayCarica((const char *)d, n, &o);
    Num(o.righeScartate);
    Num(o.nProgrammi);
    for (i = 0; i < o.nProgrammi; i++) {
        IYAC_OV_PROGRAMMA *p = &o.programmi[i];
        Testo(p->nome); Num(p->nExe); Num(p->nCartelle);
        for (k = 0; k < p->nExe; k++) Testo(p->exe[k]);
        for (k = 0; k < p->nCartelle; k++) Testo(p->cartelle[k]);
    }
    Num(o.nOggetti);
    for (i = 0; i < o.nOggetti; i++) { Testo(o.oggetti[i].nome); Num(o.oggetti[i].tipo); Testo(o.oggetti[i].modello); }
    for (i = 0; i < n && i < 200; i++) {
        char *nome = Chiuso(d + i, n - i);
        Num((u64)(long long)IyacOverlayProgrammaNoto(&o, nome));
        free(nome);
    }
}

static void Jolly(const u8 *d, unsigned n)
{
    char *modello = Chiuso(d, n);
    size_t k = strlen(modello) + 1;
    char *nome = Chiuso(d + (k < n ? k : n), k < n ? n - k : 0);
    Num(IyacOverlayCorrisponde(modello, nome) != 0);
    free(nome);
    free(modello);
}

static void Voci(const IYAC_OV_IMPOSTAZIONI *i)
{
    unsigned k;
    for (k = 0; k < i->n; k++) { Testo(i->voci[k].chiave); Testo(i->voci[k].valore); Num((u64)i->voci[k].tipo); }
}

static void ImpostazioniDiscord(const u8 *d, unsigned n)
{
    IYAC_OV_IMPOSTAZIONI i;
    int spento;
    IyacOverlayImpostazioni((const char *)d, n, &i);
    spento = IyacOverlaySpentoNelleImpostazioni(&i);
    Num(i.scartate); Num(i.n);
    Voci(&i);
    Num(spento < 0 ? 2u : (u64)spento);
}

static void DalDesktop(const u8 *d, unsigned n)
{
    static IYAC_AIU_RISULTATO r;
    unsigned i;
    int k = 0;
    if (n == sizeof(r)) { memcpy(&r, d, n); k = IyacAiutanteConvalida(&r, n, 8); }
    Num(k != 0);
    if (!k) return;
    Num(r.giocoVisto); Num(r.scartate); Num(r.impLetto); Num((u32)r.impProgramma); Num(r.imp.scartate);
    Voci(&r.imp);
    for (i = 0; i < r.nFinestre; i++) {
        IYAC_AIU_FINESTRA *f = &r.finestre[i];
        Num(f->hwnd); Num(f->pid); Num(f->flags); Num(f->affinita); Num(f->copre); Num((u32)f->cattura);
        Testo(f->exe); Testo(f->classe);
    }
}

static void Usb(const u8 *d, unsigned n)
{
    Q q = { d, n };
    IYAC_IN_DISPOSITIVO x;
    unsigned i, varie;
    u16 *testo;
    u8 *esatto;
    memset(&x, 0, sizeof(x));
    x.classe = N8(&q); x.sottoclasse = N8(&q); x.protocollo = N8(&q); x.velocita = N8(&q) & 3;
    varie = N8(&q);
    x.haProduttore = varie & 1; x.haProdotto = varie & 2;
    for (i = 0; i < varie >> 4; i++) {
        u32 v = N8(&q);
        IYAC_IN_HID h = { v & 1, v >> 1 & 7, v >> 4, 5, 3, 1 };
        if (x.nHid < IYAC_IN_HID_MAX) x.hid[x.nHid++] = h;
    }
    esatto = malloc(q.n ? q.n : 1);
    memcpy(esatto, q.p, q.n);
    IyacInLeggiConfigurazione(esatto, (unsigned)q.n, &x);
    free(esatto);
    Num(x.descrittoreLetto != 0);
    if (x.descrittoreLetto) {
        Num(x.nInterfacce);
        for (i = 0; i < x.nInterfacce; i++) {
            IYAC_IN_INTERFACCIA *f = &x.interfacce[i];
            Num(f->classe); Num(f->sottoclasse); Num(f->protocollo); Num(f->nEndpoint); Num(f->intervallo); Num(f->pacchetto);
        }
    }
    Num(IyacInTipo(&x)); Num(IyacInAnalizza(&x, varie & 4, varie & 8)); Num(IyacInImpronta(&x)); Num(IyacInPeriodoEndpointUs(&x));
    testo = Largo(d, n, &i);
    Num(IyacInFormatoSeriale(testo, i));
    free(testo);
}

static void Statistiche(const IYAC_AIN_STAT *s)
{
    Num(s->rapporti); Num(s->intervalli); Num(s->mediaUs); Num(s->cvX1000); Num(s->minUs); Num(s->tratti); Num(s->lineari);
    Num(s->accCostante); Num(s->scatti); Num(s->inversioni); Num(s->uguali); Num(s->movimenti);
}

static int Somma(int a, int b)
{
    long long v = (long long)a + b;
    return v > 0x7FFFFFFF ? 0x7FFFFFFF : (int)v;
}

static void Mouse(const u8 *d, unsigned n)
{
    static const unsigned periodi[] = { 0, 125, 1000 };
    Q q = { d, n };
    u64 us = 0;
    int x = 0, y = 0;
    u32 i;
    IYAC_IN_MOVIMENTO m;
    IYAC_AIN_STAT s;
    memset(&s, 0, sizeof(s));
    IyacInMovimentoInizia(&m);
    while (q.n) {
        u32 come = N8(&q), quante = 1 + (come >> 4) * 3;
        switch (come & 15) {
        case 0: { u32 v = N16(&q); us = us > v ? us - v : 0; break; }
        case 1: us += N32(&q); break;
        case 2: x = (int)N32(&q); y = (int)N32(&q); break;
        case 3: case 4: x = (short)N16(&q); y = (short)N16(&q); break;
        default: x = (signed char)N8(&q); y = (signed char)N8(&q); break;
        }
        for (i = 0; i < quante; i++) {
            us += 125 + (come & 7) * 125;
            IyacInMovimentoAggiungi(&m, us, Somma(x, (int)(i & (come >> 3 & 1))), y);
        }
    }
    IyacInMovimentoChiudi(&m);
    IyacInStatDa(&m, &s);
    Statistiche(&s);
    for (i = 0; i < 3; i++) Num(IyacInMovimentoSegnali(&s, periodi[i]));
}

static void InputDalDesktop(const u8 *d, unsigned n)
{
    IYAC_AIN_RISULTATO r;
    unsigned i;
    int k = 0;
    if (n == sizeof(r)) { memcpy(&r, d, n); k = IyacAinConvalida(&r, n); }
    Num(k != 0);
    if (!k) return;
    Num(r.durataMs); Num(r.scartati);
    for (i = 0; i < r.nDispositivi; i++) {
        IYAC_AIN_STAT *s = &r.d[i];
        Num(s->vid); Num(s->pid); Num(s->id); Num(s->tipo == IYAC_AIN_T_GAMEPAD);
        Statistiche(s);
        Num(IyacInMovimentoSegnali(s, 1000));
    }
}

static void ChipTpm(const u8 *d, unsigned n)
{
    u8 cmd[IYAC_TPM_CMD_PROPRIETA_BYTE], corpo[32], dati[IYAC_TPM_QUALIFICA_BYTE];
    char *nonce = Chiuso(d, n);
    IYAC_TPM_PROP p;
    int k = IyacTpmProprieta(d, n, &p);
    IyacTpmComandoProprieta(cmd);
    Byte(cmd, sizeof(cmd));
    Num(k != 0);
    if (k) { Num(p.produttore); Testo(p.vendor); Num(p.haFirmware != 0); Num(p.firmware); }
    Num(IyacTpmChiaveAttestataValida(d, n) != 0);
    memset(corpo, 7, sizeof(corpo));
    Num(IyacTpmQualificaDati(nonce, corpo, dati) != 0);
    Byte(dati, sizeof(dati));
    free(nonce);
}

static void Istanze(const u8 *d, unsigned n)
{
    IYAC_SETUPAPI s;
    char *t = Chiuso(d, n), modello[IYAC_HWID_MODELLO_MAX];
    int k;
    IyacSetupapiConta((const char *)d, n, 20260101000000ull, &s);
    Num(s.sezioni); Num(s.tpm); Num(s.disco); Num(s.primo);
    Num(IyacIstanzaEsterna(t) != 0); Num(IyacAntenatoEsterno(t, 0) != 0);
    Num(IyacMacFisico(4, t) != 0); Num(IyacMacFisico(5, t) != 0);
    k = IyacDiscoModello(t, modello, sizeof(modello));
    Num(k != 0);
    Testo(k ? modello : "");
    Num(IyacSegnaposto(t) != 0);
    free(t);
}

static void Percorsi(const u8 *d, unsigned n)
{
    static const unsigned misure[] = { 260, 24 };
    unsigned i, k;
    u16 *t = Largo(d, n, &k);
    Num(IyacHwidMousePs2(t) != 0);
    for (i = 0; i < 2; i++) {
        wchar_t *out = malloc(misure[i] * sizeof(wchar_t));
        int va = IyacPercorsoDriver((const wchar_t *)t, L"C:\\Windows", out, misure[i]);
        Num(va != 0);
        for (k = 0; va && out[k] != 0; k++) Num(out[k]);
        free(out);
    }
    free(t);
}

static void Codice(const u8 *d, unsigned n)
{
    Q q = { d, n };
    u32 maschera = N8(&q), quanti = N8(&q) % 5, v = N8(&q), i;
    const char *nomi[IYAC_MANO_SEGNALI_MAX];
    IYAC_MANO_INTERVALLO saltare[5];
    u8 *memoria, *file;
    size_t meta;
    int k = IyacManoSegnali(maschera & 0x3F, nomi);
    Num((u64)k);
    for (i = 0; i < (u32)k; i++) Testo(nomi[i]);
    Num(IyacManoPortaAgganciata(v & 1, v >> 1 & 1) != 0);
    Num(IyacManoOggettoAgganciato((long)(v >> 2) - 1) != 0);
    Num(IyacManoFlagsAgganciati(v & 1, v >> 1 & 1) != 0);
    for (i = 0; i < quanti; i++) { saltare[i].da = N8(&q); saltare[i].lunghezza = N8(&q) % 9; }
    meta = q.n / 2;
    memoria = malloc(meta ? meta : 1);
    file = malloc(meta ? meta : 1);
    memcpy(memoria, q.p, meta);
    memcpy(file, q.p + meta, meta);
    Num(IyacManoConfronta(memoria, file, meta, saltare, quanti));
    free(memoria);
    free(file);
}

static void Numeri(const u8 *d, unsigned n)
{
    Q q = { d, n };
    u32 grandezza = N8(&q) % 8, i, x, y, z, bit, riuscita, campioni, nonNeri, ore = 0;
    u64 inizio, dopo;
    long a[4], b[4];
    for (i = 0; i < 4; i++) a[i] = (int)N32(&q) >> (12 + grandezza);
    for (i = 0; i < 4; i++) b[i] = (int)N32(&q) >> (12 + grandezza);
    Num(IyacOverlayCopertura(a, b));
    riuscita = N8(&q) & 7; campioni = N16(&q); nonNeri = N16(&q) >> 3;
    Num((u32)IyacOverlayCatturaEsito((int)riuscita, campioni, nonNeri));
    Num(IyacOverlayGiudicaFinestra(N8(&q) & 0x3F));
    inizio = N64(&q); dopo = N64(&q);
    Num(IyacOreDopo(inizio, dopo, &ore) != 0); Num(ore);
    x = N8(&q); y = N8(&q); z = N8(&q);
    Num(IyacNellaFinestra(x, y, z) != 0);
    Num(IyacAggiornamentoFunzionalita(x & 1, (u64)y << 36, (u64)z << 36) != 0);
    bit = 1u << (x & 31);
    Testo(IyacPcieNomeSegnale(bit)); Testo(IyacSmmNomeProtezione(bit)); Testo(IyacOverlayNomeSegnale(bit));
    Testo(IyacInNomeSegnale(bit)); Testo(IyacInNomeMovimento(bit));
}

static const struct { const char *nome; void (*f)(const u8 *, unsigned); } PEZZI[] = {
    { "RAM e processore", Ram }, { "monitor", Monitor }, { "messaggio del torneo", Messaggio }, { "tabella SMBIOS", Firmware },
    { "schermi dal Desktop", Schermi }, { "dischi", Dischi }, { "registro di avvio TCG", RegistroDiAvvio }, { "PCI", Pci },
    { "errori dell'IOMMU", ErroriDma }, { "SMI", Smi }, { "buchi del TSC", Buchi }, { "registri di protezione", Protezioni },
    { "elenco degli overlay", ElencoOverlay }, { "nomi con jolly", Jolly }, { "impostazioni di Discord", ImpostazioniDiscord },
    { "finestre dal Desktop", DalDesktop }, { "dispositivi USB", Usb }, { "movimento del mouse", Mouse },
    { "input dal Desktop", InputDalDesktop }, { "TPM", ChipTpm }, { "istanze e setupapi", Istanze }, { "percorsi", Percorsi },
    { "codice in memoria", Codice }, { "numeri e nomi", Numeri } };
#define QUANTI (sizeof(PEZZI) / sizeof(PEZZI[0]))

int LLVMFuzzerTestOneInput(const u8 *d, size_t n)
{
    unsigned quale;
    size_t r;
    u8 *copia;
    if (n < 1) return 0;
    quale = d[0] % QUANTI;
    copia = malloc(n > 1 ? n - 1 : 1);
    memcpy(copia, d + 1, n - 1);
    g_n = 0;
    PEZZI[quale].f(copia, (unsigned)(n - 1));
    r = RRisponde(quale, copia, n - 1, g_r, sizeof(g_r));
    free(copia);
    if (r != g_n || memcmp(g_c, g_r, r) != 0) {
        size_t i = 0;
        while (i < r && i < g_n && g_c[i] == g_r[i]) i++;
        fprintf(stderr, "DIVERSO: %s, %u byte di ingresso, risultati %zu e %zu, dal byte %zu (C %02X, Rust %02X)\n",
                PEZZI[quale].nome, (unsigned)(n - 1), g_n, r, i, g_c[i], g_r[i]);
        abort();
    }
    return 0;
}
