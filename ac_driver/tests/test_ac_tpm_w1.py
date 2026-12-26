"""
ac_driver/tests/test_ac_tpm_w1.py
=================================
W1 nel servizio: la parte portabile (`tpm_analisi.c`, gcc nativo) fa i dati della quote, nonce || H(corpo), e controlla le misure
della dichiarazione della chiave; il resto è controllo statico: chiave del torneo mai esportabile, certificata dalla AIK con
NCryptCreateClaim (AUTHORITY_AND_SUBJECT) solo se è nel TPM, quote su H(nonce || H(corpo)) con il corpo scritto prima di `tpm`.
"""

from __future__ import annotations

import hashlib
import re
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402

ANALISI_C = ct.RADICE / "servizio" / "tpm_analisi.c"
TPM_C = ct.sorgente("servizio/tpm.c")
NONCE = "0123456789abcdefFEDCBA9876543210" * 2


def _blob(testa=24, att=10, firma=6, chiave=8, magia=0x5344414B, coda=0) -> bytes:
    corpo = bytes(max(testa - 24, 0) + att + firma + chiave + coda)
    return struct.pack("<6I", magia, 2, testa, att, firma, chiave) + corpo


CASI = [_blob(), _blob(testa=32), _blob(magia=0x5344414C), _blob(coda=1), _blob(att=0), _blob(testa=20), _blob()[:23],
        struct.pack("<6I", 0x5344414B, 2, 24, 0xFFFFFFFF, 0xFFFFFFFF, 26)]

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

static const unsigned char casi[][64] = { %(casi)s };
static const unsigned lun[] = { %(lun)s };

int main(void)
{
    unsigned char corpo[32], dati[IYAC_TPM_QUALIFICA_BYTE];
    unsigned i;
    for (i = 0; i < 32; i++) corpo[i] = (unsigned char)(0xA0 + i);
    printf("Q %%d", IyacTpmQualificaDati("%(nonce)s", corpo, dati));
    for (i = 0; i < IYAC_TPM_QUALIFICA_BYTE; i++) printf("%%s%%02x", i ? "" : " ", dati[i]);
    printf(" %%d", IyacTpmQualificaDati("%(nonce)s0", corpo, dati));          /* un carattere in più */
    printf(" %%d", IyacTpmQualificaDati("0123", corpo, dati));                  /* corto */
    printf(" %%d", IyacTpmQualificaDati("%(storto)s", corpo, dati));            /* non esadecimale */
    printf(" %%d %%d\n", IyacTpmQualificaDati(NULL, corpo, dati), dati[0] + dati[40]);
    printf("C");
    for (i = 0; i < sizeof(lun) / sizeof(lun[0]); i++) printf(" %%d", IyacTpmChiaveAttestataValida(casi[i], lun[i]));
    printf(" %%d\n", IyacTpmChiaveAttestataValida(NULL, 48));
    return 0;
}
'''


@pytest.fixture(scope="module")
def esito() -> dict[str, list[str]]:
    if cc.GCC is None:
        pytest.skip("gcc non installato")
    casi = ", ".join("{" + ", ".join(str(b) for b in c) + "}" for c in CASI)
    sorgente = PROVA % {"analisi": str(ANALISI_C), "casi": casi, "lun": ", ".join(str(len(c)) for c in CASI),
                        "nonce": NONCE, "storto": "g" + NONCE[1:]}
    return {r.split()[0]: r.split()[1:] for r in cc.esegui_nativo(sorgente).split("\n") if r.strip()}


def test_i_dati_della_quote_sono_nonce_e_impronta_del_corpo(esito):
    ok, dati, *rifiuti = esito["Q"]
    corpo = bytes(0xA0 + i for i in range(32))
    assert ok == "1" and bytes.fromhex(dati) == bytes.fromhex(NONCE) + corpo
    assert rifiuti == ["0", "0", "0", "0", "0"]                     # rifiutati e azzerati
    from core import ac_tpm_logic as T                              # il server rifà lo stesso SHA-256
    assert T.qualifica(NONCE.lower(), corpo.hex()) == hashlib.sha256(bytes.fromhex(dati)).hexdigest()


def test_la_dichiarazione_della_chiave_ha_misure_che_tornano(esito):
    assert esito["C"] == ["1", "1", "0", "0", "0", "0", "0", "0", "0"]   # magia, coda, parte vuota, testa corta, troncata, giro


def test_chiave_del_torneo_mai_esportabile_e_certificata_solo_nel_tpm():
    cripto = ct.corpo_funzione(ct.sorgente("servizio/cripto.c"), "IyacFirmaNuova")
    assert cripto.index("NCRYPT_EXPORT_POLICY_PROPERTY") < cripto.index("NCryptFinalizeKey")
    assert "DWORD politica = 0;" in cripto
    certifica = ct.corpo_funzione(TPM_C, "IyacTpmChiaveCertifica")
    assert "NCryptCreateClaim(chiave, g_aik, NCRYPT_CLAIM_AUTHORITY_AND_SUBJECT, &desc" in certifica
    assert "NCRYPTBUFFER_CLAIM_KEYATTESTATION_NONCE" in certifica and "IyacTpmChiaveAttestataValida(dati, *len)" in certifica
    scrivi = ct.corpo_funzione(TPM_C, "IyacTpmScrivi")
    assert "firma != NULL && firma->ready && firma->tpm" in scrivi       # una chiave di software non si fa certificare
    assert "IyacTpmQuote(qualifica, &nQuote, &passo, &stato)" in scrivi
    assert "IyacSha256(dati, sizeof(dati), qualifica)" in scrivi and 'IyacTpmBlob(j, "chiave_attestata", chiave, nChiave);' in scrivi
    assert "SecureZeroMemory(dati, sizeof(dati));" in scrivi
    assert "#define NCRYPT_CLAIM_AUTHORITY_AND_SUBJECT 0x00000003" in TPM_C
    assert "#define NCRYPTBUFFER_CLAIM_KEYATTESTATION_NONCE 49" in TPM_C


def test_il_corpo_e_il_testo_prima_della_sezione_tpm():
    corpo = ct.corpo_funzione(ct.sorgente("servizio/rapporto.c"), "IyacRapportoCostruisci")
    calcolo = corpo.index("IyacSha256(out->data, out->len, corpo)")
    assert corpo.index("IyacScriviBiosImpronta(out, &global);") < calcolo < corpo.index("IyacTpmScrivi(out, nonceHex, haCorpo")
    assert '"presente"' in ct.corpo_funzione(TPM_C, "IyacTpmScrivi").split('IyacJsonKey(j, "tpm");')[1][:120]
    for file in ("main.c", "pipe.c", "pulizia.c"):
        assert "IyacRapportoCostruisci(&c" in ct.sorgente(f"servizio/{file}") and "firma, &report);" in ct.sorgente(f"servizio/{file}")


@pytest.mark.skipif(cc.MINGW is None, reason="mingw non installato")
def test_i_file_cambiati_compilano_con_mingw():
    assert cc.controlla_servizio(["tpm.c", "tpm_analisi.c", "cripto.c", "rapporto.c", "main.c", "pipe.c", "pulizia.c"]) == []


JSON_C = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef int BOOL; typedef unsigned char BYTE; typedef unsigned short WCHAR;
#define TRUE 1
#define FALSE 0
#define ZeroMemory(p, n) memset(p, 0, n)
#define SecureZeroMemory(p, n) memset(p, 0, n)
#define CopyMemory memcpy
#define HeapAlloc(h, f, n) calloc(1, n)
#define HeapFree(h, f, p) free(p)
typedef struct { char *data; size_t cap, len; BOOL overflow; } IYAC_JSON;
void IyacJsonStr(IYAC_JSON *j, const char *bytes, size_t maxBytes);
void IyacHexEncode(const BYTE *bytes, size_t count, char *out);
%s
int main(void)
{
    static BYTE b[8192];
    size_t misure[] = { 0, 1, 64, 65, 300, 8192 }, i;
    IYAC_JSON j;
    for (i = 0; i < sizeof(b); i++) b[i] = (BYTE)(i * 7 + i / 256);
    for (i = 0; i < 6; i++) { IyacJsonInit(&j, 20000); IyacJsonHex(&j, b, misure[i]); printf("%%s\n", j.data); IyacJsonFree(&j); }
    IyacJsonInit(&j, 100); IyacJsonHex(&j, b, 300); printf("%%d\n", j.overflow);
    return 0;
}
'''


@pytest.mark.skipif(cc.GCC is None, reason="gcc non installato")
def test_i_blocchi_del_tpm_escono_interi():
    """EK, AIK, quote e certificati passano i 64 byte: un taglio qui spegne tutta la prova del TPM."""
    json_c = ct.sorgente("servizio/json.c").replace('#include "iyac_servizio.h"', "")
    *testi, oltre = cc.esegui_nativo(JSON_C % json_c).split()
    grezzo = bytes((i * 7 + i // 256) & 0xFF for i in range(8192))
    assert testi == [f'"{grezzo[:n].hex()}"' for n in (0, 1, 64, 65, 300, 8192)] and oltre == "1"


def test_il_server_conosce_ogni_campo_del_rapporto():
    """Un campo scritto dal servizio e non noto al server si perde e segna «campi sconosciuti» a tutti."""
    from core.ac_rapporto_logic import _SPEC

    def nomi(spec) -> set[str]:
        if isinstance(spec, dict):
            return set(spec).union(*(nomi(v) for v in spec.values()))
        return set().union(*(nomi(v) for v in spec)) if isinstance(spec, tuple) else set()

    altrove = {"pipe.c", "pulizia.c", "sessione.c", "torneo.c", "autocontrollo.c", "json.c"}   # risposte ai comandi, non il rapporto
    scritti: set[str] = set()
    for f in sorted((ct.RADICE / "servizio").glob("*.c")):
        if f.name not in altrove:
            testo = f.read_text(encoding="utf-8")
            scritti |= set(re.findall(r'(?:IyacJsonKey|IyacTpmBlob)\(\w+, "(\w+)"', testo)) | set(re.findall(r'\\"(\w+)\\":', testo))
    assert len(scritti) > 200
    assert scritti - nomi(_SPEC) == {"attiva", "codice", "segreto"}   # la risposta di ATTIVA
