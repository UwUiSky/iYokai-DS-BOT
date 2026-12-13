"""
ac_driver/tests/test_ac_input.py
================================
AC6 voci 1-2: dispositivi di input che fingono mouse, tastiera o controller (KMBox, Makcu, Titan, Cronus, XIM, Arduino,
Teensy, CH9329/CH340) e statistiche di tempi e movimento. L'analisi pura (`input_analisi.c`) gira davvero con gcc;
l'elenco firmato accetta le righe `inp` e `inc`; il resto è controllo statico dei sorgenti.
Funzioni coperte: SPEC D.18, AC6 voci 1-2.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402
from strumenti import elenco as el  # noqa: E402

ANALISI_C = ct.RADICE / "servizio" / "input_analisi.c"
ELENCO_C = ct.sorgente("servizio/elenco.c")

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

static unsigned char cfg[512];
static unsigned n;
static void b(unsigned v) { cfg[n++] = (unsigned char)v; }
static void inizio(void) { n = 0; b(9); b(2); b(0); b(0); b(1); b(1); b(0); b(0x80); b(50); }
static void fine(void) { cfg[2] = n & 255; cfg[3] = n >> 8; }
static void intf(unsigned num, unsigned alt, unsigned cl, unsigned sub, unsigned pr, unsigned nep) {
    b(9); b(4); b(num); b(alt); b(nep); b(cl); b(sub); b(pr); b(0); }
static void ep(unsigned addr, unsigned attr, unsigned pk, unsigned iv) { b(7); b(5); b(addr); b(attr); b(pk & 255); b(pk >> 8); b(iv); }

static void mouse(IYAC_IN_DISPOSITIVO *d) {
    memset(d, 0, sizeof(*d));
    d->vid = 0x046D; d->pid = 0xC08B; d->velocita = 1; d->haProduttore = d->haProdotto = 1;
    inizio(); intf(0, 0, 3, 1, 2, 1); ep(0x81, 3, 8, 1); fine();
    IyacInLeggiConfigurazione(cfg, n, d);
    d->nHid = 1; d->hid[0].pagina = 1; d->hid[0].uso = 2; d->hid[0].lunghezza = 8;
}

int main(void) {
    IYAC_IN_DISPOSITIVO d, e;
    unsigned s;

    /* 1: mouse vero: un'interfaccia HID boot mouse, endpoint 1 ms, nessun segnale. */
    mouse(&d);
    printf("1 %%d %%u %%u %%u %%u\n", d.descrittoreLetto, d.nInterfacce, IyacInTipo(&d), IyacInAnalizza(&d, 0, 0), IyacInPeriodoEndpointUs(&d));

    /* 2: mouse + porta seriale CDC (tipico KMBox/Arduino) e impostazione alternativa che non conta. */
    memset(&e, 0, sizeof(e));
    inizio(); intf(0, 0, 3, 1, 2, 1); ep(0x81, 3, 8, 1); intf(0, 1, 3, 1, 2, 1); ep(0x81, 3, 8, 1);
    intf(1, 0, 2, 2, 1, 1); ep(0x82, 3, 16, 16); intf(2, 0, 0x0A, 0, 0, 2); ep(0x83, 2, 64, 0); ep(0x03, 2, 64, 0); fine();
    IyacInLeggiConfigurazione(cfg, n, &e);
    e.nHid = 1; e.hid[0].pagina = 1; e.hid[0].uso = 2;
    s = IyacInAnalizza(&e, 0, 1);
    printf("2 %%u %%u %%u\n", e.nInterfacce, (s & IYAC_IN_S_COMPOSTO_SERIALE) != 0, (s & IYAC_IN_S_CHIP_PROGRAMMABILE) != 0);

    /* 3: mouse + rete RNDIS + archivio, stringhe vuote, due collezioni mouse. */
    memset(&e, 0, sizeof(e));
    inizio(); intf(0, 0, 3, 0, 0, 1); ep(0x81, 3, 8, 1); intf(1, 0, 0xE0, 1, 3, 1); intf(2, 0, 8, 6, 0x50, 2); fine();
    IyacInLeggiConfigurazione(cfg, n, &e);
    e.nHid = 2; e.hid[0].pagina = 1; e.hid[0].uso = 2; e.hid[1].pagina = 1; e.hid[1].uso = 2;
    s = IyacInAnalizza(&e, 1, 0);
    printf("3 %%u\n", s);

    /* 4: una tastiera USB-seriale senza HID (chip noto ma niente mouse/tastiera): solo l'ID noto conta. */
    memset(&e, 0, sizeof(e));
    inizio(); intf(0, 0, 0xFF, 1, 2, 3); fine();
    IyacInLeggiConfigurazione(cfg, n, &e);
    printf("4 %%u %%u\n", IyacInAnalizza(&e, 0, 1), IyacInAnalizza(&e, 1, 1));

    /* 5: descrittori rotti: lunghezza 0, oltre il totale, totale oltre il buffer, buffer corto. */
    inizio(); b(0); b(4); fine();
    printf("5 %%d", IyacInLeggiConfigurazione(cfg, n, &e));
    inizio(); b(40); b(4); fine();
    printf(" %%d", IyacInLeggiConfigurazione(cfg, n, &e));
    inizio(); intf(0, 0, 3, 1, 2, 0); fine(); cfg[2] = 200;
    printf(" %%d", IyacInLeggiConfigurazione(cfg, n, &e));
    printf(" %%d %%d\n", IyacInLeggiConfigurazione(cfg, 4, &e), IyacInLeggiConfigurazione(NULL, 100, &e));

    /* 6: impronta: uguale per lo stesso modello, diversa se cambia l'endpoint; il bcd non conta. */
    mouse(&d); mouse(&e); e.bcd = 0x1234;
    printf("6 %%u", IyacInImpronta(&d) == IyacInImpronta(&e));
    e.interfacce[0].intervallo = 8;
    printf(" %%u\n", IyacInImpronta(&d) == IyacInImpronta(&e));

    /* 7: periodo dell'endpoint ad alta velocità (bInterval 4 = 8 microframe = 1000 us). */
    mouse(&d); d.velocita = 2; d.interfacce[0].intervallo = 4;
    printf("7 %%u\n", IyacInPeriodoEndpointUs(&d));

    /* 8: formato del seriale. */
    {
        unsigned short a[] = {'1','2','3'}, h[] = {'1','A','f'}, x[] = {'Z','9'}, y[] = {'-','1'};
        printf("8 %%u %%u %%u %%u %%u\n", IyacInFormatoSeriale(a, 3), IyacInFormatoSeriale(h, 3), IyacInFormatoSeriale(x, 2),
               IyacInFormatoSeriale(y, 2), IyacInFormatoSeriale(a, 0));
    }

    /* 9: movimento sintetico: 40 tratti dritti a velocità costante, poi uno scatto e un'inversione. */
    {
        IYAC_IN_MOVIMENTO m;
        IYAC_AIN_STAT st;
        unsigned long long t = 0;
        int k, i;
        IyacInMovimentoInizia(&m);
        for (k = 0; k < 40; k++) {
            for (i = 0; i < 25; i++) { t += 1000; IyacInMovimentoAggiungi(&m, t, 4, 3); }
            t += 200000;
        }
        t += 1000; IyacInMovimentoAggiungi(&m, t, 0, 0);
        t += 1000; IyacInMovimentoAggiungi(&m, t, 300, 0);             /* scatto isolato */
        t += 200000;
        t += 1000; IyacInMovimentoAggiungi(&m, t, 30, 0);
        t += 1000; IyacInMovimentoAggiungi(&m, t, -30, 0);              /* inversione in 1 ms */
        IyacInMovimentoChiudi(&m);
        memset(&st, 0, sizeof(st));
        IyacInStatDa(&m, &st);
        printf("9 %%u %%u %%u %%u %%u %%u %%u\n", st.tratti, st.lineari, st.accCostante, st.scatti, st.inversioni, st.uguali, st.mediaUs);
        st.intervalli = 600; st.mediaUs = 500;
        printf("9b %%u %%u\n", IyacInMovimentoSegnali(&st, 1000), IyacInMovimentoSegnali(&st, 0) & IYAC_IN_M_OLTRE_ENDPOINT);
    }

    /* 10: movimento umano simulato: velocità che sale e scende con rumore e curva: nessun segnale. */
    {
        IYAC_IN_MOVIMENTO m;
        IYAC_AIN_STAT st;
        unsigned long long t = 0;
        unsigned seme = 12345;
        int k, i;
        IyacInMovimentoInizia(&m);
        for (k = 0; k < 40; k++) {
            for (i = 0; i < 30; i++) {
                int v = (i < 15 ? i : 30 - i) + 1;
                seme = seme * 1103515245u + 12345u;
                t += 900 + (seme >> 16) %% 300;
                IyacInMovimentoAggiungi(&m, t, v + (int)((seme >> 8) %% 5) - 2, i / 3 - (int)((seme >> 4) %% 3));
            }
            t += 150000;
        }
        IyacInMovimentoChiudi(&m);
        memset(&st, 0, sizeof(st));
        IyacInStatDa(&m, &st);
        printf("10 %%u %%u\n", st.tratti, IyacInMovimentoSegnali(&st, 1000));
    }

    /* 11: forma del risultato dell'aiutante. */
    {
        static IYAC_AIN_RISULTATO r;
        memset(&r, 0, sizeof(r));
        r.magic = IYAC_AIN_MAGIC; r.dimensione = sizeof(r); r.nDispositivi = 1;
        r.d[0].tipo = IYAC_AIN_T_MOUSE; r.d[0].rapporti = 10; r.d[0].intervalli = 9; r.d[0].movimenti = 10;
        printf("11 %%d", IyacAinConvalida(&r, sizeof(r)));
        printf(" %%d", IyacAinConvalida(&r, sizeof(r) - 1));
        r.d[1].vid = 1;                                     /* voce non usata sporca */
        printf(" %%d", IyacAinConvalida(&r, sizeof(r)));
        r.d[1].vid = 0; r.d[0].tipo = 7;
        printf(" %%d", IyacAinConvalida(&r, sizeof(r)));
        r.d[0].tipo = IYAC_AIN_T_MOUSE; r.d[0].intervalli = 11;
        printf(" %%d", IyacAinConvalida(&r, sizeof(r)));
        r.d[0].intervalli = 9; r.nDispositivi = 9;
        printf(" %%d\n", IyacAinConvalida(&r, sizeof(r)));
    }
    return 0;
}
''' % {"analisi": str(ANALISI_C)}


@pytest.fixture(scope="module")
def esito() -> dict[str, list[int]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    righe = cc.esegui_nativo(PROVA).split("\n")
    return {r.split()[0]: [int(x) for x in r.split()[1:]] for r in righe if r.strip()}


def test_un_mouse_vero_non_da_segnali(esito):
    assert esito["1"] == [1, 1, 1, 0, 1000]


def test_mouse_con_porta_seriale_e_chip_programmabile(esito):
    assert esito["2"] == [3, 1, 1]          # l'impostazione alternativa non è un'interfaccia in più


def test_mouse_con_rete_archivio_stringhe_vuote_e_due_mouse(esito):
    atteso = 0x0001 | 0x0008 | 0x0010 | 0x0020 | 0x0040
    assert esito["3"] == [atteso]


def test_un_chip_seriale_senza_mouse_non_e_un_segnale(esito):
    assert esito["4"] == [0, 1]             # solo un ID dell'elenco conta anche senza HID


def test_descrittori_rotti_si_scartano(esito):
    assert esito["5"] == [0, 0, 0, 0, 0]


def test_impronta_della_forma(esito):
    assert esito["6"] == [1, 0]


def test_periodo_ad_alta_velocita(esito):
    assert esito["7"] == [1000]


def test_formato_del_seriale(esito):
    assert esito["8"] == [1, 2, 3, 4, 0]


def test_movimento_sintetico_e_preso(esito):
    tratti, lineari, acc, scatti, inversioni, uguali, media = esito["9"]
    assert tratti == 40 and lineari == 40 and acc == 40
    assert scatti >= 1 and inversioni == 1 and uguali == 40
    assert media > 0
    segnali, oltre = esito["9b"]
    assert segnali & 0x01 and segnali & 0x02 and segnali & 0x08 and segnali & 0x10
    assert oltre == 0                        # senza il periodo dell'endpoint non si dice «oltre»


def test_movimento_umano_non_da_segnali(esito):
    tratti, segnali = esito["10"]
    assert tratti >= 30 and segnali == 0


def test_forma_del_risultato_dell_aiutante(esito):
    assert esito["11"] == [1, 0, 0, 0, 0, 0]


# ---------------------------------------------------------------- elenco firmato: righe inp e inc

CORPO = (
    b"IYAC-ELENCO 1\n"
    b"data 2026-12-13\n"
    b"inp 1A2B 3C4D dispositivo_noto\n"
    b"inc 2341 arduino\n"
)


def test_elenco_con_input_si_verifica():
    chiave = ec.generate_private_key(ec.SECP256R1())
    ris = el.verifica(el.costruisci(CORPO, chiave), el.chiave_pubblica_xy(chiave.public_key()))
    assert ris.inp == [(0x1A2B, 0x3C4D, "dispositivo_noto")] and ris.inc == [(0x2341, "arduino")]


@pytest.mark.parametrize("riga", [b"inp 1A2B dispositivo\n", b"inp 1A2B 3C4D Maiuscole\n", b"inc 2341\n", b"inc 23411 x\n"])
def test_righe_input_sbagliate_scartano_l_elenco(riga):
    with pytest.raises(ValueError):
        el.leggi_corpo(b"IYAC-ELENCO 1\ndata 2026-12-13\n" + riga)


def test_il_servizio_legge_inp_e_inc_con_i_tetti():
    corpo = ct.corpo_funzione(ELENCO_C, "IyacElencoRiga")
    assert '"inp", 3' in corpo and '"inc", 3' in corpo
    assert "IYAC_ELENCO_MAX_INP" in corpo and "IYAC_ELENCO_MAX_INC" in corpo
    libera = ct.corpo_funzione(ELENCO_C, "IyacElencoLibera")
    assert "e->inp" in libera and "e->inc" in libera


def test_nessun_nome_di_prodotto_nel_codice():
    """I nomi dei dispositivi stanno solo nell'elenco firmato (dati), mai nei sorgenti come ID cablati."""
    for nome in ("input_analisi.c", "input_analisi.h"):
        testo = ct.senza_commenti((ct.RADICE / "servizio" / nome).read_text(encoding="utf-8"))
        assert not re.search(r"0x(1A86|2341|16C0|2E8A)\b", testo, flags=re.I)


# ---------------------------------------------------------------- servizio, aiutante e server

INPUT_C = ct.sorgente("servizio/input.c")
AIUTANTE_C = ct.sorgente("servizio/aiutante/aiutante_input.c")


def _nomi_dei_segnali() -> set[str]:
    nomi = set(re.findall(r'IyacInSegnale\([^;"]*"([a-z0-9_]+)"', INPUT_C))
    nomi |= set(re.findall(r'return "([a-z0-9_]+)";', ANALISI_C.read_text(encoding="utf-8")))
    return nomi - {"sconosciuto"}


def test_ogni_segnale_input_ha_peso_e_testo():
    import json

    from core import ac_rischio_logic as K

    nomi = _nomi_dei_segnali()
    assert len(nomi) >= 18
    assert sorted(nomi - set(K.SEGNALI)) == []
    radice = ct.RADICE.parent / "locales"
    for lingua in ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN"):
        testi = json.loads((radice / lingua / "testi.json").read_text(encoding="utf-8"))
        assert all(f"ac_segnale_{n}" in testi for n in nomi), lingua


def test_l_aiutante_non_registra_la_tastiera_e_non_legge_i_pulsanti():
    testo = ct.senza_commenti(AIUTANTE_C)
    usi = re.findall(r"usUsage = (0x[0-9A-Fa-f]+)", testo)
    assert sorted(usi) == ["0x02", "0x04", "0x05"]          # mouse, joystick, gamepad: mai 0x06 (tastiera)
    assert "RIM_TYPEKEYBOARD" not in testo and "usButtonFlags" not in testo and "ulButtons" not in testo
    assert "bRawData" not in testo                           # dei controller solo l'istante, mai il contenuto
    assert "RIDEV_REMOVE" in testo


def test_l_aiutante_si_lancia_solo_a_torneo_aperto_e_la_risposta_si_controlla():
    filo = ct.corpo_funzione(INPUT_C, "IyacInFilo")
    assert filo.index("IyacAvvioTorneoAperto") < filo.index("IyacInLanciaAiutante")
    lancio = ct.corpo_funzione(INPUT_C, "IyacInLanciaAiutante")
    assert "IyacAinConvalida(ris, letti)" in lancio and "WTSQueryUserToken" in lancio and "TerminateProcess" in lancio


def test_il_seriale_esce_solo_come_impronta():
    corpo = ct.corpo_funzione(INPUT_C, "IyacInLeggiUsb")
    assert "IyacSha256(dati" in corpo and "SecureZeroMemory(testo" in corpo
    scrivi = ct.corpo_funzione(INPUT_C, "IyacInputScrivi")
    assert "seriale_sha256" in scrivi and "IyacJsonStrW" not in scrivi   # nessuna stringa USB nel rapporto


def test_i_descrittori_si_leggono_solo_con_richieste_standard():
    testo = ct.senza_commenti(INPUT_C)
    assert "bmRequest = 0x80" in testo                     # dal dispositivo all'host, standard, al dispositivo
    assert "USB_REQUEST_GET_DESCRIPTOR" in testo
    assert "SET_" not in testo and "IOCTL_USB_HUB_CYCLE_PORT" not in testo
    assert "CreateFileW(det->DevicePath, 0," in testo       # HID aperto senza diritti di lettura


def test_agganci_minimi_nel_servizio():
    assert "IyacInputAvvia();" in ct.sorgente("servizio/main.c") and "IyacInputFerma();" in ct.sorgente("servizio/main.c")
    assert "IyacScriviInput(out, e, &global);" in ct.sorgente("servizio/rapporto.c")
    proj = (ct.RADICE / "servizio" / "iyac_servizio.vcxproj").read_text(encoding="utf-8")
    assert "input.c" in proj and "input_analisi.c" in proj and "hid.lib" in proj
    aiu = (ct.RADICE / "servizio" / "aiutante" / "iyac_aiutante.vcxproj").read_text(encoding="utf-8")
    assert "aiutante_input.c" in aiu and "input_analisi.c" in aiu
    assert 'L"--input"' in ct.sorgente("servizio/aiutante/aiutante_overlay.c")


@pytest.mark.skipif(cc.MINGW is None, reason="mingw non installato")
def test_l_aiutante_compila_con_mingw(tmp_path):
    import shutil
    import subprocess

    shutil.copytree(ct.RADICE / "servizio", tmp_path / "servizio")
    errori = []
    for nome in ("aiutante_input.c", "aiutante_overlay.c"):
        r = subprocess.run([cc.MINGW, "-fsyntax-only", "-Wall", "-Wextra", "-Wno-unused-parameter", "-D_WIN32_WINNT=0x0A00", "-DUNICODE",
                            str(tmp_path / "servizio" / "aiutante" / nome)], capture_output=True, text=True, check=False)
        errori += [r for r in r.stderr.splitlines() if "error" in r or "warning" in r]
    assert errori == []


def test_il_server_accetta_la_sezione_input_e_il_movimento_non_conta_da_solo():
    import copy

    from core import ac_rapporto_logic as R
    from core import ac_rischio_logic as K
    from tests.test_ac_rapporto import _abi2

    r = _abi2()
    r["segnali"] = []
    r["input"]["dispositivi"] = [{"vid": 1, "pid": 2, "bcd": 3, "velocita": 1, "tipo": 1, "interfacce": 1, "hid": 1,
                                  "descrittore_letto": True, "impronta": 5, "impronta_stringhe": 6, "seriale_sha256": "ab" * 32,
                                  "seriale_formato": 2, "periodo_us": 1000, "volte": 2, "segnali": []}]
    r["input"]["attivi"] = [{"vid": 1, "pid": 2, "tipo": 1, "giri": 1, "rapporti": 9, "intervalli": 8, "media_us": 1000,
                             "cv_x1000": 40, "min_us": 900, "tratti": 1, "lineari": 0, "acc_costante": 0, "scatti": 0,
                             "inversioni": 0, "uguali": 0, "segnali": []}]
    letto = R.leggi_rapporto(r)
    assert letto.scartati == 0 and letto.mancanti == () and letto.dati["input"]["dispositivi"][0]["seriale_sha256"] == "ab" * 32
    solo = copy.deepcopy(r)
    solo["segnali"] = ["input_movimento_troppo_lineare", "input_accelerazione_costante", "input_correzioni_impossibili"]
    v = K.valuta(R.leggi_rapporto(solo))
    assert v.punteggio == 0 and len(v.segnali) == 3          # lo staff li vede, ma da soli non pesano
    solo["segnali"].append("input_composto_seriale")
    assert K.valuta(R.leggi_rapporto(solo)).punteggio == 30 + K.MOVIMENTO_MASSIMO
    senza = copy.deepcopy(r)
    del senza["input"]
    assert "input" in R.leggi_rapporto(senza).mancanti
