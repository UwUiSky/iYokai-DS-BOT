/*
 * ac_driver/tests/confronto_rust.c
 * ================================
 * Lo stesso ingresso al C e al Rust (D237): ogni differenza ferma il fuzzer. Il buffer ha la misura ESATTA, così ASan vede ogni byte
 * di troppo. Primo byte: quale pezzo. Funzioni coperte: SPEC D.18, D237
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "tpm_analisi.h"
#include "pezzi_analisi.h"
#include "smbios_analisi.h"
#include "torneo_analisi.h"

typedef unsigned char u8;
typedef unsigned long long u64;

unsigned RSmbiosRam(const u8 *, unsigned, IYAC_RAM *, unsigned);
int RSmbiosCpuUguale(const u8 *, unsigned, unsigned);
void REdidLeggi(const u8 *, unsigned, IYAC_EDID *);
unsigned REdidStruttura(const u8 *, unsigned, u8 *);
int RSchermiConvalida(const u8 *, unsigned);
int RNvmeSalute(const u8 *, unsigned, u64 *, u64 *, u64 *);
int RSmbiosTipo0(const u8 *, unsigned, IYAC_SMBIOS_BIOS *);
int RTorneoLeggi(const char *, size_t, IYAC_TORNEO_MSG *);
int RTorneoControlla(const IYAC_TORNEO_MSG *, int, u64, const u8 *, const u8 *, const u8 *, u64);

#define UGUALI(cond, cosa) do { if (!(cond)) { fprintf(stderr, "DIVERSO: %s, %u byte\n", cosa, n); abort(); } } while (0)
#define TESTO(a, b) (strcmp(a, b) == 0)

static void Ram(const u8 *d, unsigned n)
{
    IYAC_RAM a[16], b[16];
    unsigned i, firma, k = IyacSmbiosRam(d, n, a, 16);
    UGUALI(k == RSmbiosRam(d, n, b, 16), "banchi di RAM");
    for (i = 0; i < k; i++) UGUALI(a[i].mb == b[i].mb && TESTO(a[i].modello, b[i].modello) && TESTO(a[i].seriale, b[i].seriale), "RAM");
    if (n < 12) return;
    memcpy(&firma, d + 8, 4);
    UGUALI(IyacSmbiosCpuUguale(d, n, firma) == RSmbiosCpuUguale(d, n, firma), "processore");
}

static void Monitor(const u8 *d, unsigned n)
{
    IYAC_EDID a, b;
    u8 x[IYAC_EDID_MAX], y[IYAC_EDID_MAX];
    unsigned k;
    IyacEdidLeggi(d, n, &a);
    REdidLeggi(d, n, &b);
    UGUALI(a.valido == b.valido && TESTO(a.modello, b.modello) && TESTO(a.seriale, b.seriale) && TESTO(a.nome, b.nome), "monitor");
    k = IyacEdidStruttura(d, n, x);
    UGUALI(k == REdidStruttura(d, n, y) && memcmp(x, y, k) == 0, "struttura del monitor");
}

/* I controlli dopo la firma si provano con i valori del messaggio stesso, poi con uno diverso alla volta. */
static void Torneo(const u8 *d, unsigned n)
{
    IYAC_TORNEO_MSG a, b;
    u8 altro[32];
    unsigned i;
    int k = IyacTorneoLeggi((const char *)d, n, &a);
    static const u64 distanza[] = { 0, 1, 600, 900, 901, 72 * 3600 + 300, 72 * 3600 + 301 };
    UGUALI(k == RTorneoLeggi((const char *)d, n, &b), "esito del torneo");
    if (!k) return;
    UGUALI(a.azione == b.azione && a.torneo == b.torneo && a.scadenza == b.scadenza && a.lunghezzaFirmata == b.lunghezzaFirmata &&
           !memcmp(a.build, b.build, 32) && !memcmp(a.sessione, b.sessione, 32) && !memcmp(a.nonce, b.nonce, 32) && !memcmp(a.firma, b.firma, 64), "torneo");
    memset(altro, 0x5A, sizeof(altro));
#define CONTROLLA(...) UGUALI(IyacTorneoControlla(&a, __VA_ARGS__) == RTorneoControlla(&a, __VA_ARGS__), "controlli del torneo")
    for (i = 0; i < sizeof(distanza) / sizeof(distanza[0]); i++)
        CONTROLLA(a.azione, a.torneo, a.build, a.sessione, a.nonce, a.scadenza > distanza[i] ? a.scadenza - distanza[i] : 0);
    CONTROLLA(a.azione, a.torneo, a.build, a.sessione, NULL, a.scadenza + 1);
    CONTROLLA(a.azione + 1, a.torneo, a.build, a.sessione, a.nonce, a.scadenza - 1);
    CONTROLLA(a.azione, 0, a.build, a.sessione, a.nonce, a.scadenza - 1);
    CONTROLLA(a.azione, a.torneo, altro, a.sessione, a.nonce, a.scadenza - 1);
    CONTROLLA(a.azione, a.torneo, a.build, altro, a.nonce, a.scadenza - 1);
    CONTROLLA(a.azione, a.torneo, a.build, a.sessione, altro, a.scadenza - 1);
}

static void Bios(const u8 *d, unsigned n)
{
    IYAC_SMBIOS_BIOS a, b;
    int k = IyacSmbiosTipo0(d, n, &a);
    UGUALI(k == RSmbiosTipo0(d, n, &b), "esito del BIOS");
    if (k) UGUALI(a.maggiore == b.maggiore && a.minore == b.minore && TESTO(a.produttore, b.produttore) && TESTO(a.versione, b.versione) && TESTO(a.data, b.data), "BIOS");
}

static void Schermi(const u8 *d, unsigned n)
{
    IYAC_SCHERMI s;
    if (n != sizeof(s)) return;
    memcpy(&s, d, n);
    UGUALI(IyacSchermiConvalida(&s, n) == RSchermiConvalida(d, n), "schermi");
}

static void Dischi(const u8 *d, unsigned n)
{
    u64 a[3] = { 0 }, b[3] = { 0 };
    UGUALI(IyacNvmeSalute(d, n, a, a + 1, a + 2) == RNvmeSalute(d, n, b, b + 1, b + 2) && memcmp(a, b, sizeof(a)) == 0, "dischi");
}

int LLVMFuzzerTestOneInput(const u8 *d, size_t n)
{
    static void (*const pezzi[])(const u8 *, unsigned) = { Ram, Monitor, Torneo, Bios, Schermi, Dischi };
    u8 *copia;
    if (n < 1) return 0;
    copia = malloc(n > 1 ? n - 1 : 1);
    memcpy(copia, d + 1, n - 1);
    pezzi[d[0] % 6](copia, (unsigned)(n - 1));
    free(copia);
    return 0;
}
