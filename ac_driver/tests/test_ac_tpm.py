"""
ac_driver/tests/test_ac_tpm.py
==============================
TPM e HWID nel servizio (D205, D205-bis): analisi pura (`tpm_analisi.c`) provata con gcc (risposta di GetCapability, eventi
dei PCR 0-7 dal log TCG, seriali SMBIOS e valori di fabbrica, setupapi.dev.log); il resto è controllo statico: nessun comando
distruttivo sul TPM, AIK effimera liberata e attivata con ActivateCredential (ATTIVA), dispositivi esterni, disco rienumerato,
finestre di tempo e percorsi dei driver (D205-bis), agganci nel rapporto e file nel vcxproj.
Funzioni coperte: SPEC D.18, D205, D205-bis.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

ANALISI_C = ct.RADICE / "servizio" / "tpm_analisi.c"
TPM_C = ct.sorgente("servizio/tpm.c")
HWID_C = ct.sorgente("servizio/hwid.c")

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include <wchar.h>
#include "%(analisi)s"

static unsigned char b[8192];
static unsigned n;
static void u8(unsigned v) { b[n++] = (unsigned char)v; }
static void u16(unsigned v) { u8(v); u8(v >> 8); }
static void u32(unsigned v) { u16(v); u16(v >> 16); }
static void be32(unsigned v) { u8(v >> 24); u8(v >> 16); u8(v >> 8); u8(v); }
static void riempi(unsigned v, unsigned k) { while (k--) u8(v); }
static int uguale(const wchar_t *a, const wchar_t *b) { while (*a && *a == *b) { a++; b++; } return *a == *b; }
static void spec(void)
{
    n = 0;
    u32(0); u32(3); riempi(0, 20); u32(16 + 4 + 4 + 4 + 8 + 1);
    memcpy(b + n, "Spec ID Event03", 16); n += 16;
    u32(0); u8(0); u8(2); u8(0); u8(2); u32(2); u16(0x0004); u16(20); u16(0x000B); u16(32); u8(0);
}
static void ev(unsigned pcr, unsigned tipo, unsigned v, const char *dati, unsigned dim)
{
    u32(pcr); u32(tipo); u32(2); u16(0x0004); riempi(v, 20); u16(0x000B); riempi(v + 1, 32); u32(dim);
    memcpy(b + n, dati, dim); n += dim;
}

int main(void)
{
    unsigned char cmd[22];
    IYAC_TPM_PROP p;
    IYAC_TCG_EVENTO e[8];
    IYAC_TCG_PCR r;
    IYAC_SMBIOS_ID s;
    IYAC_SETUPAPI a;
    unsigned i;
    int ok;

    IyacTpmComandoProprieta(cmd);
    for (i = 0; i < 22; i++) printf("%%02x", cmd[i]);
    printf("\n");
    /* risposta: 8 proprietà da 0x105 */
    n = 0; u8(0x80); u8(0x01); be32(19 + 8 * 8); be32(0); u8(0); be32(6); be32(8);
    be32(0x105); be32(0x494E5443); be32(0x106); be32(0x496E7465); be32(0x107); be32(0x6C000000); be32(0x108); be32(0);
    be32(0x109); be32(0); be32(0x10A); be32(0); be32(0x10B); be32(0x00020003); be32(0x10C); be32(0x00040005);
    ok = IyacTpmProprieta(b, n, &p);
    printf("P %%d %%08x %%s %%llx %%d\n", ok, p.produttore, p.vendor, p.firmware, p.haFirmware);
    b[9] = 1; printf("Q %%d\n", IyacTpmProprieta(b, n, &p));            /* codice di errore del TPM */
    printf("R %%d\n", IyacTpmProprieta(b, 10, &p));

    /* log: StartupLocality 3, eventi nei PCR 0, 7, 8 (scartato), EV_NO_ACTION scartato */
    spec();
    ev(0, 3, 0x01, "StartupLocality\0\3", 17);
    ev(0, 8, 0x10, "x", 1); ev(7, 0x80000001u, 0x20, "yy", 2); ev(8, 13, 0x30, "", 0); ev(1, 3, 0x40, "", 0);
    ok = IyacTcgPcrSha256(b, n, e, 8, &r);
    printf("L %%d %%u %%u %%d %%u %%u %%02x %%02x\n", ok, r.localita, r.eventi, r.troncato,
           e[0].pcr, e[1].pcr, e[0].digest[0], e[1].digest[31]);
    ok = IyacTcgPcrSha256(b, n, e, 1, &r);
    printf("T %%d %%u %%d\n", ok, r.eventi, r.troncato);
    printf("V %%d\n", IyacTcgPcrSha256(b, n - 3, e, 8, &r));             /* log tagliato a metà evento */
    n = 0; u32(0); u32(8); riempi(0, 20); u32(0);                         /* vecchio formato solo SHA-1 */
    printf("W %%d\n", IyacTcgPcrSha256(b, n, e, 8, &r));

    /* SMBIOS: tipo 1 (seriale e UUID), tipo 2 con seriale di fabbrica, tipo 3 portatile, fine */
    n = 0;
    u8(1); u8(0x1B); u16(1); u8(1); u8(2); u8(0); u8(3); for (i = 0; i < 16; i++) u8(i + 1); riempi(0, 0x1B - 24);
    memcpy(b + n, "Ditta\0Prova\0  SER-123  \0\0", 25); n += 25;
    u8(2); u8(8); u16(2); u8(1); u8(2); u8(0); u8(3);
    memcpy(b + n, "A\0B\0To be filled by O.E.M.\0\0", 28); n += 28;
    u8(3); u8(6); u16(3); u8(0); u8(0x8A);
    u8(0); u8(0);
    u8(127); u8(4); u16(4); u8(0); u8(0);
    ok = IyacSmbiosIdentita(b, n, &s);
    printf("S %%d %%d %%d %%u %%u %%u %%u\n", ok, strcmp(s.sistemaSeriale, "SER-123") == 0,
           strcmp(s.schedaSeriale, "To be filled by O.E.M.") == 0, s.uuid, s.uuidByte[15], s.telaio, s.segnaposto);

    {
        const char *log =
            ">>>  [Device Install (Hardware initiated) - ACPI\\MSFT0101\\1]\n>>>  Section start 2026/12/19 10:05:00.100\n"
            ">>>  [Device Install (Hardware initiated) - SCSI\\Disk&Ven_NVMe&Prod_X\\5]\n>>>  Section start 2026/12/19 09:00:00.000\n"
            ">>>  [Device Install (Hardware initiated) - SCSI\\Disk&Ven_Y\\6]\n>>>  Section start 2026/12/19 11:00:00.000\n"
            ">>>  [Setup Online Device Install]\n>>>  Section start 2026/12/19 12:00:00.000\n"
            ">>>  [Device Install (DiInstallDriver) - usb.inf]\n>>>  Section start 2026/12/2";
        ok = IyacSetupapiConta(log, (unsigned)strlen(log), 20261219100000ull, &a);
        printf("A %%d %%u %%u %%u %%llu\n", ok, a.sezioni,
               a.tpm, a.disco, a.primo);
    }
    {
        char m[IYAC_HWID_MODELLO_MAX], m2[IYAC_HWID_MODELLO_MAX];
        wchar_t w[300];
        unsigned ore = 7;
        const unsigned long long H = IYAC_FT_ORA;
        printf("E %%d %%d %%d %%d %%d %%d %%d\n", IyacIstanzaEsterna("USBSTOR\\Disk&Ven_X\\1"),
               IyacIstanzaEsterna("SCSI\\Disk&Ven_Msft&Prod_Virtual_Disk\\2"),
               IyacIstanzaEsterna("SCSI\\Disk&Ven_NVMe&Prod_Samsung_SSD_980\\5&1"), IyacAntenatoEsterno("USB\\VID_1&PID_2\\3", 0),
               IyacAntenatoEsterno("PCI\\VEN_8086", 1), IyacAntenatoEsterno("ROOT\\VHDMP\\0", 0),
               IyacAntenatoEsterno("PCI\\VEN_8086&DEV_A0D3", 0));
        IyacDiscoModello("SCSI\\Disk&Ven_NVMe&Prod_Samsung_SSD_980\\5&abc&0", m, sizeof(m));
        IyacDiscoModello("SCSI\\Disk&Ven_NVMe&Prod_samsung_ssd_980\\7&def&1", m2, sizeof(m2));
        ok = strcmp(m, m2) == 0;
        printf("M %%s %%d", m, ok);
        printf(" %%d\n", IyacDiscoModello("PCI\\VEN_1", m2, sizeof(m2)));
        printf("F %%d %%d %%d\n", IyacNellaFinestra(5, 4, 10), IyacNellaFinestra(4, 4, 10), IyacNellaFinestra(11, 4, 10));
        ok = IyacOreDopo(100 * H, 103 * H + 5, &ore);
        printf("O %%d %%u", ok, ore);
        ok = IyacOreDopo(100 * H, 90 * H, &ore);
        printf(" %%d %%u", ok, ore);
        ok = IyacOreDopo(100 * H, 0, &ore);
        printf(" %%d\n", ok);
        printf("U %%d %%d %%d\n", IyacAggiornamentoFunzionalita(1, 0, 0), IyacAggiornamentoFunzionalita(0, 10 * H, 40 * H),
               IyacAggiornamentoFunzionalita(0, 30 * H, 40 * H));
        printf("N %%d %%d %%d\n", IyacMacFisico(0x84, "PCI\\VEN_8086"), IyacMacFisico(0x85, "PCI\\VEN_8086"),
               IyacMacFisico(0x4, "ROOT\\NET\\0000"));
        printf("D");
        ok = IyacPercorsoDriver(L"\\SystemRoot\\System32\\drivers\\a.sys", L"C:\\Windows", w, 300);
        printf(" %%d", ok && uguale(w, L"C:\\Windows\\System32\\drivers\\a.sys"));
        ok = IyacPercorsoDriver(L"\"C:\\Program Files\\X\\b.sys\" -x", L"C:\\Windows", w, 300);
        printf(" %%d", ok && uguale(w, L"C:\\Program Files\\X\\b.sys"));
        ok = IyacPercorsoDriver(L"\\??\\C:\\Temp\\cpuz.sys", L"C:\\Windows", w, 300);
        printf(" %%d", ok && uguale(w, L"C:\\Temp\\cpuz.sys"));
        ok = IyacPercorsoDriver(L"%%SystemRoot%%\\system32\\c.sys", L"C:\\Windows", w, 300);
        printf(" %%d", ok && uguale(w, L"C:\\Windows\\system32\\c.sys"));
        ok = IyacPercorsoDriver(L"System32\\drivers\\d.sys", L"C:\\Windows", w, 300);
        printf(" %%d", ok && uguale(w, L"C:\\Windows\\System32\\drivers\\d.sys"));
        ok = IyacPercorsoDriver(L"\\Windows\\e.sys", L"C:\\Windows", w, 300);
        printf(" %%d", ok && uguale(w, L"C:\\Windows\\e.sys"));
        printf(" %%d\n", IyacPercorsoDriver(L"\\SystemRoot\\x.sys", L"C:\\Windows", w, 8));   /* non ci sta: rifiutato */
    }
    return 0;
}
''' % {"analisi": str(ANALISI_C)}


@pytest.fixture(scope="module")
def esito() -> dict[str, list[str]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    righe = cc.esegui_nativo(PROVA).split("\n")
    uscita = {"cmd": [righe[0]]}
    uscita.update({r.split()[0]: r.split()[1:] for r in righe[1:] if r.strip()})
    return uscita


def test_get_capability_comando_e_risposta(esito):
    assert esito["cmd"] == ["8001" "00000016" "0000017a" "00000006" "00000105" "00000008"]
    assert esito["P"] == ["1", "494e5443", "Intel", "2000300040005", "1"]
    assert esito["Q"] == ["0"] and esito["R"] == ["0"]


def test_eventi_dei_pcr_di_avvio_e_localita(esito):
    # letto, località, eventi (PCR 0 e 7; PCR 8 ed EV_NO_ACTION fuori), troncato, pcr, impronta SHA-256 scelta
    assert esito["L"] == ["1", "3", "2", "0", "0", "7", "11", "21"]
    assert esito["T"] == ["1", "1", "1"]
    assert esito["V"] == ["0"] and esito["W"] == ["0"]


def test_seriali_uuid_telaio_e_valori_di_fabbrica(esito):
    # seriale ripulito, seriale della scheda di fabbrica (bit 2), UUID letto, telaio senza il bit del lucchetto (0x8A -> 10)
    assert esito["S"] == ["1", "1", "1", "1", "16", "10", "2"]


def test_setupapi_conta_solo_le_installazioni_dopo_la_soglia(esito):
    # 2 installazioni di dispositivi dopo le 10:00 (TPM 10:05 e disco 11:00); quella delle 09:00 e la riga rotta no
    assert esito["A"] == ["1", "2", "1", "1", "20261219100500"]


def test_dispositivi_esterni_e_disco_rienumerato_non_sono_della_macchina(esito):
    # USBSTOR e VHD esterni, NVMe interno no; padre USB, rimovibile o ROOT\ esterni, PCI no
    assert esito["E"] == ["1", "1", "0", "1", "1", "1", "0"]
    # stesso modello dopo il driver RST/VMD (maiuscole a parte): stesso disco
    assert esito["M"] == ["PROD_SAMSUNG_SSD_980", "1", "0"]
    assert esito["F"] == ["1", "0", "0"]


def test_ore_assenti_aggiornamento_mac_e_percorsi_dei_driver(esito):
    # 3 ore; Discord prima di InstallDate o mancante: «assente», non 0
    assert esito["O"] == ["1", "3", "0", "0", "0"]
    assert esito["U"] == ["1", "1", "0"]                      # Source OS, profilo più vecchio di un giorno, no
    assert esito["N"] == ["1", "0", "0"]                      # fisica PCI sì; virtuale o non PCI no
    assert esito["D"] == ["1", "1", "1", "1", "1", "1", "0"]


def test_nessun_comando_distruttivo_sul_tpm():
    assert TPM_C.count("Tbsip_Submit_Command(") == 1 and "IyacTpmComandoProprieta(cmd)" in TPM_C
    vietati = r"TPM2_Clear|ChangeEPS|HierarchyChangeAuth|NV_Write|EvictControl|Tbsi_Physical_Presence_Command|" \
              r"Tbsi_Revoke_Attestation|NCryptDeleteKey|NCRYPT_PCP_CHANGEPASSWORD|ClearControl|NCryptSetProperty\(g_pcp"
    assert not re.search(vietati, TPM_C)
    assert "NCryptCreatePersistedKey(g_pcp, &g_aik, BCRYPT_RSA_ALGORITHM, NULL, 0, 0)" in TPM_C   # AIK senza nome: effimera
    assert "NCRYPT_CLAIM_PLATFORM" in TPM_C and "NCRYPTBUFFER_TPM_PLATFORM_CLAIM_NONCE" in TPM_C
    assert not re.search(r"RegSetValue|RegDeleteKey|RegCreateKey|DeleteFile|WriteFile", HWID_C)   # hwid.c solo lettura


def test_agganci_e_progetto():
    rapporto = ct.sorgente("servizio/rapporto.c")
    assert "IyacTpmScrivi(out, nonceHex, haCorpo ? corpo : NULL, firma);" in rapporto and "IyacHwidScrivi(out);" in rapporto
    assert "IyacTpmChiudi();" in ct.sorgente("servizio/sessione.c") and "IyacTpmChiudi();" in ct.sorgente("servizio/pulizia.c")
    # attivazione della AIK (D205): SESSIONE manda AIK ed EK, ATTIVA fa ActivateCredential solo sulla AIK della sessione
    assert "IyacTpmSessione(out);" in ct.sorgente("servizio/sessione.c")
    assert 'memcmp(req, "ATTIVA ", 7)' in ct.sorgente("servizio/pipe.c")
    assert "NCryptSetProperty(g_aik, NCRYPT_PCP_TPM12_IDACTIVATION_PROPERTY" in TPM_C
    # certificato EK da tutte e due le fonti del PCP: NV del TPM, poi quello scaricato da Windows (fTPM Intel/AMD)
    nv, scaricato = TPM_C.find("NCRYPT_PCP_EKNVCERT_PROPERTY, &nCert"), TPM_C.find("NCRYPT_PCP_EKCERT_PROPERTY, &nCert")
    assert 0 < nv < scaricato and "if (cert == NULL) cert = IyacTpmPcp(g_pcp, NCRYPT_PCP_EKCERT_PROPERTY" in TPM_C
    assert "NCryptGetProperty(g_aik, NCRYPT_PCP_TPM12_IDACTIVATION_PROPERTY" in TPM_C
    assert "IyacDiscoSistema" not in HWID_C and "IyacHwidDiscoSistema()" in HWID_C and "DIGCF_PRESENT)" in HWID_C
    assert "guid_scritto" not in HWID_C and "CM_Get_Parent(" in HWID_C and "IYAC_DEVPKEY_ULTIMA_RIMOZIONE" in HWID_C
    progetto = (ct.RADICE / "servizio" / "iyac_servizio.vcxproj").read_text(encoding="utf-8")
    assert 'Include="tpm_analisi.c"' in progetto and 'Include="hwid.c"' in progetto
    assert "tbs.lib" in progetto and "ncrypt.lib" in progetto and "setupapi.lib" in progetto and "wevtapi.lib" in progetto


@pytest.mark.skipif(cc.MINGW is None, reason="mingw non installato")
def test_i_file_nuovi_compilano_con_mingw():
    assert cc.controlla_servizio(["tpm.c", "tpm_analisi.c", "hwid.c"]) == []


def test_il_server_accetta_le_sezioni_tpm_e_hwid():
    pytest.importorskip("aiohttp", reason="lato server del bot: gira nella suite del bot su Linux, non nel lavoro Windows dell'AC")
    from core import ac_rapporto_logic as R
    from tests.test_ac_rapporto import _abi2

    r = _abi2()
    r["hwid"].update(installazione_ore=3, aggiornamento=False, discord_dopo_ore=0, mac_sovrascritti=0, driver_senza_file=1,
                     servizi_dopo=4, setupapi={"sezioni_dopo": 2, "tpm_dopo": 1, "disco_dopo": 1, "tpm_primo_dopo_ore": 0},
                     dispositivi=[{"classe": "tpm", "presenti": 1, "tolti": 1, "nuovi_dopo": 1, "primo_dopo_ore": 0}])
    letto = R.leggi_rapporto(r)
    assert letto.scartati == 0 and letto.mancanti == () and letto.dati["hwid"]["setupapi"]["tpm_dopo"] == 1
