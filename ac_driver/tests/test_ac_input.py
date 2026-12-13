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
