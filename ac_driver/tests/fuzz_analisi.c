/*
 * ac_driver/tests/fuzz_analisi.c
 * Byte a caso agli analizzatori puri del servizio: tabelle SMBIOS, EDID e salute dei dischi, log TCG, spazio PCI, descrittori USB, dati del TPM,
 * messaggi del torneo, file degli overlay. Sono dati che un cheat (o un firmware rotto) può scrivere, letti da un servizio
 * SYSTEM: una lettura fuori dal buffer qui è una falla vera. Il primo byte sceglie l'analizzatore; il resto è l'ingresso,
 * in un blocco della misura esatta, così ASan vede anche un solo byte di troppo.
 * Uso: test_ac_fuzz.py (veloce), oppure a mano per ore:
 *   clang -g -O1 -fsanitize=fuzzer,address,undefined -Iac_driver/tests/stub_kernel ac_driver/tests/fuzz_analisi.c (tutti gli _analisi.c di ac_driver/servizio) -lm -o fuzz
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#include "../servizio/bios_analisi.h"
#include "../servizio/input_analisi.h"
#include "../servizio/overlay_analisi.h"
#include "../servizio/pcie_analisi.h"
#include "../servizio/pezzi_analisi.h"
#include "../servizio/smbios_analisi.h"
#include "../servizio/torneo_analisi.h"
#include "../servizio/tpm_analisi.h"

static void Bios(const uint8_t *d, unsigned n)
{
    unsigned char out[96];
    IYAC_TCG_PCR0 r;
    char produttore[IYAC_BIOS_TESTO_MAX], prodotto[IYAC_BIOS_TESTO_MAX];
    IYAC_SMBIOS_BIOS bios;
    IYAC_SMBIOS_ID id;
    IyacTcgPcr0(d, n, out, sizeof(out), &r);
    IyacSmbiosScheda(d, n, produttore, prodotto);
    IyacSmbiosTipo0(d, n, &bios);
    IyacSmbiosIdentita(d, n, &id);
}

static void Pezzi(const uint8_t *d, unsigned n)
{
    IYAC_RAM ram[4];
    IYAC_EDID edid;
    IYAC_SCHERMI schermi;
    unsigned char struttura[IYAC_EDID_MAX];
    unsigned long long ore, cicli, scritti;
    IyacSmbiosRam(d, n, ram, 4);
    IyacSmbiosCpuUguale(d, n, 0xB0671u);
    IyacEdidLeggi(d, n, &edid);
    IyacEdidStruttura(d, n, struttura);
    if (n == sizeof(schermi)) {
        memcpy(&schermi, d, n);
        IyacSchermiConvalida(&schermi, n);
    }
    IyacNvmeSalute(d, n, &ore, &cicli, &scritti);
}

static void Usb(const uint8_t *d, unsigned n)
{
    IYAC_IN_DISPOSITIVO dispositivo;
    memset(&dispositivo, 0, sizeof(dispositivo));
    IyacInLeggiConfigurazione(d, n, &dispositivo);
    IyacInTipo(&dispositivo);
    IyacInAnalizza(&dispositivo, 0, 1);
    IyacInImpronta(&dispositivo);
    IyacInPeriodoEndpointUs(&dispositivo);
}

static void Pci(const uint8_t *d, unsigned n)
{
    IYAC_PCIE_INFO a, b;
    unsigned offset = 0;
    IyacPcieAnalizza(d, n, &a);
    IyacPcieAnalizza(d, n / 2, &b);
    IyacPcieConfronta(&a, &b);
    IyacPcieImprontaStabile(d, n);
    IyacPcieDomandaFalsa(d, n, &a, n * 2654435761u, &offset);
}

static void Overlay(const uint8_t *d, unsigned n)
{
    static IYAC_OV_DATI dati;
    IYAC_OV_IMPOSTAZIONI impostazioni;
    IyacOverlayCarica((const char *)d, n, &dati);
    IyacOverlayImpostazioni((const char *)d, n, &impostazioni);
    IyacOverlaySpentoNelleImpostazioni(&impostazioni);
}

static void Tpm(const uint8_t *d, unsigned n)
{
    IYAC_TPM_PROP p;
    IYAC_TCG_EVENTO *eventi = malloc(16 * sizeof(*eventi));
    IYAC_TCG_PCR r;
    IYAC_SETUPAPI s;
    IyacTpmProprieta(d, n, &p);
    IyacTcgPcrSha256(d, n, eventi, 16, &r);
    IyacTpmChiaveAttestataValida(d, n);
    IyacSetupapiConta((const char *)d, n, 20260101000000ull, &s);
    free(eventi);
}

/* Le funzioni che vogliono un testo chiuso da zero. */
static void Testi(const uint8_t *d, unsigned n)
{
    char *testo = malloc((size_t)n + 1), modello[40];
    memcpy(testo, d, n);
    testo[n] = 0;
    IyacIstanzaEsterna(testo);
    IyacAntenatoEsterno(testo, 1);
    IyacMacFisico(0xFFFFFFFFul, testo);
    IyacDiscoModello(testo, modello, sizeof(modello));
    size_t meta = strlen(testo) / 2;
    char *nome = strdup(testo + meta);
    testo[meta] = 0;
    IyacOverlayCorrisponde(testo, nome);
    free(nome);
    free(testo);
}

/* La risposta dell'aiutante che gira come utente: il servizio SYSTEM non se ne fida. */
static void Aiutante(const uint8_t *d, unsigned n)
{
    IYAC_AIU_RISULTATO *r = calloc(1, sizeof(*r));
    memcpy(r, d, n < sizeof(*r) ? n : sizeof(*r));
    IyacAiutanteConvalida(r, n, 8);
    free(r);
}

int LLVMFuzzerTestOneInput(const uint8_t *dati, size_t quanti)
{
    if (quanti < 1 || quanti > 1u << 16)
        return 0;
    unsigned n = (unsigned)quanti - 1;
    uint8_t *d = malloc(n ? n : 1);     /* misura esatta: ASan vede il primo byte di troppo */
    memcpy(d, dati + 1, n);
    switch (dati[0] % 9) {
    case 0: Bios(d, n); break;
    case 1: Usb(d, n); break;
    case 2: Pci(d, n); break;
    case 3: Overlay(d, n); break;
    case 4: Tpm(d, n); break;
    case 5: Testi(d, n); break;
    case 6: Aiutante(d, n); break;
    case 8: Pezzi(d, n); break;
    default: {
        IYAC_TORNEO_MSG m;
        IyacTorneoLeggi((const char *)d, n, &m);
    }
    }
    free(d);
    return 0;
}
