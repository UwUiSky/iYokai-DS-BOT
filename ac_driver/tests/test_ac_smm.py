"""
ac_driver/tests/test_ac_smm.py
==============================
Voce 4 di AC1 (D187): tracce della SMM e del firmware. Il driver legge conteggio delle SMI, MSR e registri del
chipset (solo lettura) e misura il tempo rubato con il TSC su tutti i core; il servizio li analizza e aggiunge
WSMT, Win32_DeviceGuard, processi con il privilegio sulle variabili UEFI e nomi delle variabili UEFI.
L'analisi pura (`smm_analisi.c`) gira davvero con gcc; il resto è controllo statico dei sorgenti.
Funzioni coperte: SPEC D.18, D187.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

SMM_DRV = ct.sorgente("driver/smm.c")
SMM_SRV = ct.sorgente("servizio/smm.c")
IOCTL = ct.sorgente("driver/ioctl.c")
RAPPORTO = ct.sorgente("servizio/rapporto.c")
ANALISI_C = ct.RADICE / "servizio" / "smm_analisi.c"
NUMERI = ct.macro(ct.INTESTAZIONE.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- analisi pura (gira davvero)

PROVA = r'''
#include <stdio.h>
#include "%(analisi)s"

static void gap(IYAC_BUCHI_CORE *c, unsigned off, unsigned len) { c->g[c->n].offsetUs = off; c->g[c->n].lengthUs = len; c->n++; }

int main(void) {
    IYAC_SMI_STATS s; IYAC_SMI_RIASSUNTO r; unsigned i;

    /* 1: 30 SMI al secondo, ogni secondo uguali (cadenza regolare, come un cheat che legge la memoria). */
    IyacSmiInizia(&s);
    for (i = 0; i <= 40; i++) IyacSmiAggiungi(&s, 1000 + 30ull * i, 1000ull * i + 5000);
    IyacSmiRiassumi(&s, &r);
    printf("1 %%u %%u %%d %%u %%u\n", r.intervalli, r.attivi, r.regolare, (unsigned)r.mediaAlSecondo, (unsigned)r.massimoAlSecondo);

    /* 2: poche SMI e irregolari (una ogni tanto): non è regolare. */
    IyacSmiInizia(&s);
    { unsigned long long t = 0; for (i = 0; i <= 60; i++) { if (i %% 17 == 0) t += 3; IyacSmiAggiungi(&s, t, 1000ull * i); } }
    IyacSmiRiassumi(&s, &r);
    printf("2 %%d %%u\n", r.regolare, r.attivi);

    /* 3: poco campionamento (10 intervalli): troppo presto per dirlo. */
    IyacSmiInizia(&s);
    for (i = 0; i <= 10; i++) IyacSmiAggiungi(&s, 50ull * i, 1000ull * i);
    IyacSmiRiassumi(&s, &r);
    printf("3 %%d\n", r.regolare);

    /* 4: il contatore torna indietro: si conta l'azzeramento, niente numeri assurdi. */
    IyacSmiInizia(&s);
    IyacSmiAggiungi(&s, 100, 0); IyacSmiAggiungi(&s, 130, 1000); IyacSmiAggiungi(&s, 5, 2000); IyacSmiAggiungi(&s, 35, 3000);
    IyacSmiRiassumi(&s, &r);
    printf("4 %%u %%u %%u\n", r.azzerati, r.intervalli, (unsigned)r.mediaAlSecondo);

    /* 5: orologio fermo o che torna indietro: campione ignorato. */
    IyacSmiInizia(&s);
    IyacSmiAggiungi(&s, 10, 5000); IyacSmiAggiungi(&s, 20, 5000); IyacSmiAggiungi(&s, 30, 4000);
    IyacSmiRiassumi(&s, &r);
    printf("5 %%u\n", r.intervalli);

    /* 6: l'anello tiene solo gli ultimi 60 intervalli. */
    IyacSmiInizia(&s);
    for (i = 0; i <= 200; i++) IyacSmiAggiungi(&s, 20ull * i, 1000ull * i);
    IyacSmiRiassumi(&s, &r);
    printf("6 %%u %%u %%d\n", r.intervalli, r.attivi, r.regolare);

    /* 7: buchi su 4 core: uno su tutti (SMI) e uno su un core solo (interruzione). */
    { IYAC_BUCHI_CORE c[4]; IYAC_BUCHI_RIASSUNTO b;
      memset(c, 0, sizeof(c));
      for (i = 0; i < 4; i++) { c[i].valido = 1; gap(&c[i], 1000 + i, 120); }
      gap(&c[2], 500, 15);
      IyacBuchiAnalizza(c, 4, &b);
      printf("7 %%u %%u %%u %%u %%u\n", b.coreValidi, b.globali, b.lunghezzaMax, b.lunghezzaTot, b.soloUnCore); }

    /* 8: un core arrivato tardi non conta; con un solo core valido non si distingue nulla. */
    { IYAC_BUCHI_CORE c[3]; IYAC_BUCHI_RIASSUNTO b;
      memset(c, 0, sizeof(c));
      c[0].valido = 1; gap(&c[0], 100, 50);
      c[1].valido = 0; gap(&c[1], 100, 50);
      c[2].valido = 0;
      IyacBuchiAnalizza(c, 3, &b);
      printf("8 %%u %%u\n", b.coreValidi, b.globali); }

    /* 9: buchi in momenti diversi su ogni core: nessuno è globale. */
    { IYAC_BUCHI_CORE c[4]; IYAC_BUCHI_RIASSUNTO b;
      memset(c, 0, sizeof(c));
      for (i = 0; i < 4; i++) { c[i].valido = 1; gap(&c[i], 100 + 500 * i, 20); }
      IyacBuchiAnalizza(c, 4, &b);
      printf("9 %%u %%u\n", b.globali, b.buchiTotali); }

    /* 10: protezioni Intel: tutto chiuso, poi tutto aperto. */
    { IYAC_SMM_REGISTRI g; unsigned p; memset(&g, 0, sizeof(g)); g.intel = 1;
      g.biosCntlLetto = 1; g.biosCntl = 0x22;            /* BLE e SMM_BWP accesi, BIOSWE spento */
      g.smramcLetto = 1; g.smramc = 0x18;                /* D_LCK e G_SMRAME */
      g.featureLetto = 1; g.featureControl = 0x5;        /* Lock e Code_Chk_En */
      g.smrrLetto = 1; g.smrrMask = 0x800;
      g.bootGuardLetto = 1; g.bootGuard = (1ull << 32) | 0x21;
      p = IyacSmmProtezioni(&g);
      printf("10 %%u\n", p);
      g.biosCntl = 0x01; g.smramc = 0x40; g.featureControl = 0; g.smrrMask = 0; g.bootGuard = (1ull << 32);
      p = IyacSmmProtezioni(&g);
      printf("10b %%u\n", p); }

    /* 11: AMD con SmmLock spento; un valore non letto non è un'accusa. */
    { IYAC_SMM_REGISTRI g; memset(&g, 0, sizeof(g)); g.amd = 1;
      printf("11 %%u\n", IyacSmmProtezioni(&g));
      g.hwcrLetto = 1; g.hwcr = 0;
      printf("11b %%u\n", IyacSmmProtezioni(&g)); }

    /* 12: sorgenti di SMI accese in SMI_EN. */
    { IYAC_SMM_REGISTRI g; memset(&g, 0, sizeof(g)); g.smiEnLetto = 1; g.smiEn = (1u << 6) | (1u << 14) | (1u << 5);
      printf("12 %%u\n", IyacSmmProtezioni(&g)); }

    /* 13: i nomi dei segnali. */
    printf("13 %%s %%s\n", IyacSmmNomeProtezione(IYAC_SMM_P_SMRAM_NON_BLOCCATA), IyacSmmNomeProtezione(0x80000000u));
    return 0;
}
''' % {"analisi": str(ANALISI_C)}


@pytest.fixture(scope="module")
def esito() -> dict[str, list[str]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    programma = PROVA.replace("#include <stdio.h>", "#include <stdio.h>\n#include <string.h>", 1)
    righe = cc.esegui_nativo(programma).split("\n")
    return {r.split()[0]: r.split()[1:] for r in righe if r.strip()}


def test_smi_regolari_e_continue_si_riconoscono(esito):
    assert esito["1"] == ["40", "40", "1", "30", "30"]


def test_smi_poche_e_irregolari_non_sono_regolari(esito):
    assert esito["2"][0] == "0"
    assert esito["3"] == ["0"]          # troppo presto per dirlo


def test_contatore_azzerato_o_orologio_fermo_non_dano_numeri_assurdi(esito):
    assert esito["4"] == ["1", "2", "30"]
    assert esito["5"] == ["0"]          # tutti e due i campioni sono ignorati


def test_anello_tiene_gli_ultimi_60_intervalli(esito):
    assert esito["6"] == ["200", "60", "1"]


def test_buco_su_tutti_i_core_e_globale_quello_di_un_core_solo_no(esito):
    # 4 core: il buco da 120 µs c'è ovunque; quello da 15 µs solo su un core
    assert esito["7"] == ["4", "1", "120", "120", "1"]


def test_core_arrivati_tardi_e_core_unico_non_provano_nulla(esito):
    assert esito["8"] == ["1", "0"]


def test_buchi_in_momenti_diversi_non_sono_globali(esito):
    assert esito["9"] == ["0", "4"]


def test_protezioni_intel_chiuse_e_aperte(esito):
    assert esito["10"] == ["0"]
    # BIOSWE acceso (1) + senza BLE (2) + senza SMM_BWP (4) + SMRAM aperta (8) + non bloccata (16) + non attiva (32)
    # + feature non bloccata (0x40) + code check spento (0x80) + SMRR spento (0x100) + Boot Guard spento (0x200)
    assert esito["10b"] == [str(0x1 | 0x2 | 0x4 | 0x8 | 0x10 | 0x20 | 0x40 | 0x80 | 0x100 | 0x200)]


def test_amd_senza_blocco_e_valori_non_letti(esito):
    assert esito["11"] == ["0"]
    assert esito["11b"] == [str(0x400)]


def test_sorgenti_di_smi_accese(esito):
    assert esito["12"] == [str(0x800 | 0x1000 | 0x2000)]


def test_i_nomi_dei_segnali(esito):
    assert esito["13"] == ["smram_non_bloccata", "sconosciuto"]


# ---------------------------------------------------------------- driver

def test_cpuid_viene_prima_di_ogni_msr_e_le_msr_sono_protette():
    collect = ct.corpo_funzione(SMM_DRV, "IyacSmmCollect")
    assert collect.index("IyacCpuInfo") < collect.index("IyacReadMsr")
    assert collect.count("IyacReadMsr(") >= 3
    lettura = ct.corpo_funzione(SMM_DRV, "IyacReadMsr")
    assert "__try" in lettura and "__except" in lettura and "__readmsr" in lettura
    # nessuna lettura di MSR fuori da quella funzione
    testo = ct.senza_commenti(SMM_DRV)
    assert testo.count("__readmsr(") == 1
    # il produttore decide quali MSR si leggono
    assert "if (intel)" in collect and "else if (amd)" in collect


def test_le_scritture_di_msr_sono_solo_il_contatore_amd_e_solo_se_libero():
    testo = ct.senza_commenti(SMM_DRV)
    assert testo.count("__writemsr(") == 1
    scrittura = ct.corpo_funzione(SMM_DRV, "IyacWriteAmdPerfCtl")
    assert "__try" in scrittura and "__except" in scrittura
    amd = ct.corpo_funzione(SMM_DRV, "IyacAmdSmiCount")
    assert "if (ctl != 0)" in amd and "IYAC_SMM_PERFCTR_BUSY" in amd
    assert amd.index("IYAC_SMM_PERFCTR_BUSY") < amd.index("IyacWriteAmdPerfCtl")
    for chiamata in re.findall(r"IyacWriteAmdPerfCtl\(([A-Z_0-9a-z]+),", testo):
        assert chiamata in ("IYAC_MSR_AMD_PERF_CTR0", "IYAC_MSR_AMD_PERF_CTL0"), chiamata
    chiusura = ct.corpo_funzione(SMM_DRV, "IyacSmmShutdown")
    assert "IYAC_MSR_AMD_PERF_CTL0, 0" in chiusura          # a fine sessione il contatore torna a 0
    assert "IyacSmmShutdown" in ct.sorgente("driver/driver.c")


def test_le_porte_si_leggono_solo_nello_spazio_acpi_e_mai_si_scrivono():
    testo = ct.senza_commenti(SMM_DRV)
    assert "WRITE_PORT" not in testo and "HalSetBusData" not in testo
    assert len(re.findall(r"READ_PORT_ULONG\(", testo)) == 4     # SMI_EN, SMI_STS e il timer ACPI (prima e dopo la finestra)
    chip = ct.corpo_funzione(SMM_DRV, "IyacReadIntelChipset")
    assert "IyacIsIntelFunction(31, 0)" in chip and "base >= 0x100u && base <= 0xFF00u" in chip
    assert "0x8086" in SMM_DRV


def test_la_misura_del_tempo_ha_tetti_e_attende_i_dpc():
    dpc = ct.corpo_funzione(SMM_DRV, "IyacSmmDpc")
    assert "IYAC_SAMPLE_SPIN_CAP" in dpc and "IYAC_SMM_CORE_MISSED" in dpc
    campione = ct.corpo_funzione(SMM_DRV, "IyacSmmSample")
    assert "KeFlushQueuedDpcs" in campione
    assert campione.index("KeWaitForSingleObject") < campione.index("KeFlushQueuedDpcs") < campione.index("ExFreePoolWithTag")
    assert "In->Reserved != 0" in campione and "STATUS_DEVICE_BUSY" in campione
    assert "threshold >= duration" in campione and "IYAC_SMM_SAMPLE_US_MAX" in campione
    assert "STATUS_NOT_SUPPORTED" in campione                    # TSC non misurabile: «sconosciuto», niente schermata blu
    assert NUMERI["IYAC_SMM_SAMPLE_US_MAX"] <= 5000               # al massimo 5 ms con i core fermi a DISPATCH_LEVEL


def test_i_nuovi_ioctl_sono_gestiti_e_validano_l_ingresso():
    for nome in ("IOCTL_IYAC_GET_SMM", "IOCTL_IYAC_SMM_SAMPLE"):
        assert f"case {nome}:" in IOCTL
    ramo = IOCTL[IOCTL.index("case IOCTL_IYAC_SMM_SAMPLE:"):]
    assert "IyacReadFixedInput" in ramo[:400]
    assert "IyacRequireNoInput" in IOCTL[IOCTL.index("case IOCTL_IYAC_GET_SMM:"):][:300]


def test_il_driver_resta_in_sola_lettura_sul_firmware():
    testo = ct.senza_commenti(SMM_DRV)
    for vietato in ("ExSetFirmwareEnvironmentVariable", "MmMapIoSpace", "IRP_MN_WRITE_CONFIG", "HalSetBusDataByOffset"):
        assert vietato not in testo


# ---------------------------------------------------------------- servizio

def test_il_servizio_non_legge_nulla_fuori_dal_torneo():
    assert "IyacAvvioTorneoAperto" in ct.corpo_funzione(SMM_SRV, "IyacSmmFilo")
    scrivi = ct.corpo_funzione(SMM_SRV, "IyacSmmScrivi")
    assert scrivi.index("IyacAvvioTorneoAperto") < scrivi.index("IyacScriviContatori")


def test_i_processi_si_guardano_solo_dal_token_mai_dalla_memoria():
    testo = ct.senza_commenti(SMM_SRV)
    assert "PROCESS_QUERY_LIMITED_INFORMATION" in testo
    for vietato in ("ReadProcessMemory", "PROCESS_VM_READ", "PROCESS_ALL_ACCESS", "WriteProcessMemory", "PROCESS_VM_"):
        assert vietato not in testo
    assert "SetFirmwareEnvironmentVariable" not in testo and "NtSetSystemEnvironmentValue" not in testo
    assert "pe.th32ProcessID == mio" in testo                    # il servizio non conta se stesso


def test_le_variabili_uefi_si_leggono_solo_come_nomi_e_il_privilegio_si_rimette():
    uefi = ct.corpo_funzione(SMM_SRV, "IyacUefiLeggi")
    assert "IYAC_ENV_NAMES" in uefi and "IyacPrivilegioSpegni" in uefi and "eraAcceso" in uefi
    assert "#define IYAC_ENV_NAMES 1u" in SMM_SRV
    assert "IYAC_UEFI_BUFFER_MAX" in uefi


def test_il_rapporto_include_smm_e_i_segnali_sono_tanti_abbastanza():
    assert "IyacScriviSmm(out, &global)" in RAPPORTO
    assert "IYAC_SIGNALS_MAX 128" in RAPPORTO
    for nome in ("wsmt_assente", "secure_launch_spento", "privilegio_uefi_in_programma_esterno", "smi_regolari_e_continue",
                 "buchi_su_tutti_i_core", "firmware_smm_non_letto", "variabili_uefi_cambiate_in_sessione"):
        assert nome in SMM_SRV


def test_il_campionatore_smm_parte_e_si_ferma_con_la_sessione():
    main = ct.sorgente("servizio/main.c")
    assert "IyacSmmAvvia(&c->driver)" in main
    assert main.index("IyacSmmFerma()") < main.index("IyacDriverFerma(&c->driver)")


def test_i_file_nuovi_sono_nei_progetti():
    assert "smm.c" in (ct.RADICE / "driver" / "iyac_driver.vcxproj").read_text(encoding="utf-8")
    proj = (ct.RADICE / "servizio" / "iyac_servizio.vcxproj").read_text(encoding="utf-8")
    assert "smm.c" in proj and "smm_analisi.c" in proj and "wbemuuid.lib" in proj
