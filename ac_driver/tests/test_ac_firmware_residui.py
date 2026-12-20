"""
ac_driver/tests/test_ac_firmware_residui.py
===========================================
AC4 voce 2: firmware e SMM. SMI_EN si legge solo con la base ACPI confermata dalla FADT.
Funzioni coperte: SPEC D.18, D187 (FIRMWARE_SMM.md).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import contratto as ct  # noqa: E402

SMM_DRV = ct.sorgente("driver/smm.c")


def test_smi_en_si_legge_solo_se_la_fadt_conferma_la_base():
    chip = ct.corpo_funzione(SMM_DRV, "IyacReadIntelChipset")
    lettura = chip.index("READ_PORT_ULONG")
    condizione = chip.rindex("if (", 0, lettura)
    controllo = chip[condizione:lettura]
    assert "IyacFadtLeggi(&fadt, &fadtTmr, &fadtFlags)" in controllo and "fadt == base" in controllo
    assert "IYAC_SMM_ACPI_BASE_FADT" in chip[condizione:lettura]


def test_la_fadt_si_legge_con_tetti_e_senza_scritture():
    fadt = ct.corpo_funzione(SMM_DRV, "IyacFadtLeggi")
    assert "IYAC_ACPI_SIG_FACP" in fadt and "IYAC_FADT_MAX_BYTES" in fadt and "IYAC_FADT_MIN_BYTES" in fadt
    assert "ExFreePoolWithTag" in fadt
    assert "PORT" not in fadt


# ---------------------------------------------------------------- SMBIOS tipo 0 (gira davvero)

import compilatori as cc  # noqa: E402
import pytest  # noqa: E402

ANALISI = ct.RADICE / "servizio" / "smbios_analisi.c"

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

int main(void) {
    /* Tipo 1 (14 byte, un testo), poi tipo 0: produttore 1, versione 2, data 3, versione BIOS 5.12. */
    unsigned char t[256]; unsigned n = 0; IYAC_SMBIOS_BIOS b;
    memset(t, 0, sizeof(t));
    t[n++] = 1; t[n++] = 6; t[n++] = 0; t[n++] = 0; t[n++] = 1; t[n++] = 0; memcpy(t + n, "x\0\0", 3); n += 3;
    unsigned inizio = n;
    t[n++] = 0; t[n++] = 0x18; n += 2; t[n++] = 1; t[n++] = 2; n += 2; t[n++] = 3;
    n = inizio + 0x14; t[n++] = 5; t[n++] = 12; n = inizio + 0x18;
    memcpy(t + n, "Acme\0v1.2\0" "01/02/2024\0\0", 25); n += 25;
    t[n++] = 127; t[n++] = 4; n += 2; n += 2;
    printf("%%d\n", IyacSmbiosTipo0(t, n, &b));
    printf("%%s|%%s|%%s|%%u.%%u\n", b.produttore, b.versione, b.data, b.maggiore, b.minore);
    /* Troncata: mai letture oltre la fine. */
    printf("%%d\n", IyacSmbiosTipo0(t, inizio + 10, &b));
    printf("%%d\n", IyacSmbiosTipo0(t, 3, &b));
    /* Testo con byte di controllo. */
    memcpy(t + inizio + 0x18, "A\x01" "cme\0", 6);
    IyacSmbiosTipo0(t, n, &b);
    printf("%%s\n", b.produttore);
    return 0;
}
'''


@pytest.mark.skipif(cc.GCC is None, reason="gcc non installato")
def test_smbios_tipo_0_si_legge_e_non_esce_dai_confini():
    uscita = cc.esegui_nativo(PROVA % {"analisi": str(ANALISI)}).split()
    assert uscita[0] == "1"
    assert uscita[1] == "Acme|v1.2|01/02/2024|5.12"
    assert uscita[2] == "0" and uscita[3] == "0"
    assert uscita[4] == "A?cme"


def test_il_bios_va_nel_rapporto_e_il_file_nel_progetto():
    rapporto = ct.sorgente("servizio/rapporto.c")
    assert 'IyacJsonKey(j, "bios")' in rapporto and "IyacSmbiosTipo0(" in rapporto
    assert "smbios_analisi.c" in (ct.RADICE / "servizio" / "iyac_servizio.vcxproj").read_text(encoding="utf-8")


def test_la_seconda_sorgente_di_tempo_legge_soltanto_e_dopo_la_cpuid():
    corpo = ct.corpo_funzione(SMM_DRV, "IyacSecondTimeSource")
    assert "WRITE_PORT" not in corpo and "__writemsr" not in corpo
    assert corpo.index("__cpuid(regs, 6)") < corpo.index("IyacReadMsr(IYAC_MSR_MPERF")      # CPUID prima degli MSR
    assert "IyacFadtLeggi(" in corpo and "tmr < 0x100u" in corpo                             # la porta viene dalla FADT
    assert corpo.index("KeRaiseIrql") < corpo.index("KeStallExecutionProcessor") < corpo.index("KeLowerIrql")
    assert corpo.index("KeSetSystemAffinityThreadEx") < corpo.index("KeRevertToUserAffinityThreadEx")


def test_della_tastiera_si_legge_solo_lo_stato_0x64_mai_la_0x60():
    testo = ct.senza_commenti(SMM_DRV)
    porte = re.findall(r"READ_PORT_UCHAR\(\(PUCHAR\)\(ULONG_PTR\)(0x[0-9A-Fa-f]+)\)", testo)
    assert porte == ["0x64"]
    assert "0x60" not in testo


def test_i_campi_nuovi_della_struttura_hanno_la_dimensione_controllata():
    testo = ct.INTESTAZIONE.read_text(encoding="utf-8")
    assert "4 * 4 + 3 * 8" in testo and "PmtTicks" in testo and "IYAC_SMM_PMT_VALID" in testo


def test_il_log_tcg_si_legge_con_tbs_senza_quote_e_va_nel_rapporto():
    tpm = ct.sorgente("servizio/tpm.c")
    assert "Tbsi_Get_TCG_Log" in tpm and "IYAC_TPM_LOG_MAX" in tpm
    assert tpm.count("Tbsip_Submit_Command(") == 1          # D205: un solo comando, TPM2_GetCapability (sola lettura)
    assert tpm.index("Tbsi_Context_Create") < tpm.index("Tbsip_Context_Close")
    rapporto = ct.sorgente("servizio/rapporto.c")
    assert "IyacTpmLeggi(" in rapporto and '"log_tcg_sha256"' in rapporto
    proj = (ct.RADICE / "servizio" / "iyac_servizio.vcxproj").read_text(encoding="utf-8")
    assert "tpm.c" in proj and "tbs.lib" in proj
