"""
ac_driver/tests/test_ac_torneo.py
=================================
«Torneo aperto» e azioni pericolose decise dal server (D210, SC4-2, W2, W6): il messaggio firmato dal server (scritto da
core/tornei/ac_torneo_logic.py) letto dal vero `torneo_analisi.c` con gcc, ogni campo storto rifiutato, i controlli dopo la firma;
il resto è controllo statico: AVVIO e RIAVVIO senza messaggio rifiutati, RIAVVIO solo dalla console, SONDE spegni, GIOCO 0,
PULIZIA e FINE a torneo aperto solo con l'autorizzazione, sfida monouso, apertura riverificata a ogni lettura.
Si lancia insieme a un file di tests/ (importa core).
Funzioni coperte: SPEC D.18, D210.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import compilatori as cc  # noqa: E402
import contratto as ct  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec  # noqa: E402

from core import ac_torneo_logic as TL  # noqa: E402

ANALISI_C = ct.RADICE / "servizio" / "torneo_analisi.c"
PIPE = ct.senza_commenti(ct.sorgente("servizio/pipe.c"))
AVVIO = ct.senza_commenti(ct.sorgente("servizio/avvio.c"))
TORNEO = ct.senza_commenti(ct.sorgente("servizio/torneo.c"))
PCIE = ct.senza_commenti(ct.sorgente("servizio/pcie.c"))

CHIAVE = ec.derive_private_key(0x1234567890ABCDEF, ec.SECP256R1())
BUILD, SESSIONE, NONCE = "ab" * 32, "cd" * 32, "ef" * 32
ORA = 1_780_000_000

PROVA = r'''
#include <stdio.h>
#include <string.h>
#include "%(analisi)s"

static const char *casi[] = {
%(casi)s
};

static void esa(const char *s, unsigned char *out) { unsigned i; for (i = 0; i < 32; i++) { unsigned v; sscanf(s + 2 * i, "%%2x", &v); out[i] = (unsigned char)v; } }

int main(void)
{
    unsigned char build[32], sessione[32], nonce[32], altro[32];
    unsigned i;
    esa("%(build)s", build); esa("%(sessione)s", sessione); esa("%(nonce)s", nonce);
    memset(altro, 0x11, 32);
    for (i = 0; i < sizeof(casi) / sizeof(casi[0]); i++) {
        IYAC_TORNEO_MSG m;
        int letto = IyacTorneoLeggi(casi[i], strlen(casi[i]), &m);
        printf("%%u letto=%%d", i, letto);
        if (letto) {
            printf(" azione=%%s torneo=%%llu firmata=%%zu", IyacTorneoAzioneTesto(m.azione), m.torneo, m.lunghezzaFirmata);
            printf(" giusto=%%d", IyacTorneoControlla(&m, m.azione, 77ull, build, sessione, nonce, %(ora)sull));
            printf(" altra_azione=%%d", IyacTorneoControlla(&m, m.azione == IYAC_AZ_APRI ? IYAC_AZ_CHIUDI : IYAC_AZ_APRI, 77ull, build, sessione, nonce, %(ora)sull));
            printf(" altro_torneo=%%d", IyacTorneoControlla(&m, m.azione, 78ull, build, sessione, nonce, %(ora)sull));
            printf(" sviluppo=%%d", IyacTorneoControlla(&m, m.azione, 0ull, build, sessione, nonce, %(ora)sull));
            printf(" altra_build=%%d", IyacTorneoControlla(&m, m.azione, 77ull, altro, sessione, nonce, %(ora)sull));
            printf(" altra_sessione=%%d", IyacTorneoControlla(&m, m.azione, 77ull, build, altro, nonce, %(ora)sull));
            printf(" altro_nonce=%%d", IyacTorneoControlla(&m, m.azione, 77ull, build, sessione, altro, %(ora)sull));
            printf(" senza_nonce=%%d", IyacTorneoControlla(&m, m.azione, 77ull, build, sessione, NULL, %(ora)sull));
            printf(" dopo=%%d", IyacTorneoControlla(&m, m.azione, 77ull, build, sessione, nonce, %(ora)sull + 300000ull));
        }
        printf("\n");
    }
    return 0;
}
'''


def _esegui(casi: list[str]) -> list[dict]:
    righe = ",\n".join('    "' + c.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r") + '"' for c in casi)
    uscita = cc.esegui_nativo(PROVA % {"analisi": ANALISI_C, "casi": righe, "build": BUILD, "sessione": SESSIONE,
                                       "nonce": NONCE, "ora": ORA})
    esiti = []
    for riga in uscita.strip().splitlines():
        esiti.append(dict(p.split("=", 1) for p in riga.split()[1:]))
    return esiti


def _msg(azione="apri", torneo=77, scadenza=None, build=BUILD, sessione=SESSIONE, nonce=NONCE) -> str:
    return TL.firmato(CHIAVE, azione, torneo, build, sessione, scadenza or TL.scadenza_per(azione, ORA), nonce)


@pytest.mark.skipif(cc.GCC is None, reason="serve gcc")
def test_il_messaggio_del_server_e_letto_dal_servizio_campo_per_campo():
    casi = [_msg(a) for a in TL.AZIONI]
    esiti = _esegui(casi)
    for azione, caso, e in zip(TL.AZIONI, casi, esiti):
        assert e["letto"] == "1" and e["azione"] == azione and e["torneo"] == "77"
        assert int(e["firmata"]) == caso.index("\nFIRMA ")   # la firma copre le sette righe, senza l'ultimo a capo
        assert e["giusto"] == "0" and e["senza_nonce"] == "0"
        assert e["altra_azione"] == "2" and e["altro_torneo"] == "3" and e["sviluppo"] == "3"
        assert e["altra_build"] == "4" and e["altra_sessione"] == "5" and e["altro_nonce"] == "6" and e["dopo"] == "7"


@pytest.mark.skipif(cc.GCC is None, reason="serve gcc")
def test_un_carattere_fuori_posto_e_il_messaggio_e_rifiutato():
    buono = _msg("riavvio")
    storti = [
        buono + "\n",                                   # niente dopo la firma
        buono.replace("IYAC-TORNEO 1", "IYAC-TORNEO 2"),
        buono.replace("\nriavvio\n", "\nRIAVVIO\n"),
        buono.replace("\nriavvio\n", "\nspegni_tutto\n"),
        buono.replace("\n77\n", "\n077\n"),
        buono.replace("\n77\n", "\n0\n"),
        buono.replace(BUILD, BUILD.upper()),
        buono.replace(SESSIONE, SESSIONE[:-2]),
        buono.replace("\nFIRMA ", "\nFIRMA  "),
        buono.replace("\nFIRMA ", "\nfirma "),
        buono.replace("\n", "\r\n"),
        buono[: buono.index("\nFIRMA ")],               # senza firma
        "x" * 500,
    ]
    assert [e["letto"] for e in _esegui(storti)] == ["0"] * len(storti)


@pytest.mark.skipif(cc.GCC is None, reason="serve gcc")
def test_scadenze_troppo_lontane_si_rifiutano():
    lontana_apri = _msg("apri", scadenza=ORA + TL.APRI_S + 3600)
    lontana_aut = _msg("pulizia", scadenza=ORA + 3600)
    giusta_aut = _msg("pulizia", scadenza=ORA + 600)
    esiti = _esegui([lontana_apri, lontana_aut, giusta_aut])
    assert [e["giusto"] for e in esiti] == ["8", "8", "0"]


def test_avvio_senza_messaggio_firmato_e_rifiutato():
    corpo = PIPE[PIPE.index('IyacComando(req, len, "AVVIO apri") ||'):]
    corpo = corpo[: corpo.index("return TRUE;")]
    assert corpo.index("IyacTorneoAutorizza") < corpo.index("IyacAvvioImposta(apri, firmato")
    assert "IYAC_AZ_APRI : IYAC_AZ_CHIUDI" in corpo and "if (errore == 0)" in corpo
    assert "IyacAvvioImposta(apri)" not in PIPE   # la vecchia apertura dalla pipe da sola non c'è più


def test_il_riavvio_vuole_la_console_e_l_autorizzazione():
    corpo = PIPE[PIPE.index('if (len >= 8 && memcmp(req, "RIAVVIO ", 8) == 0)'):]
    corpo = corpo[: corpo.index('IyacComando(req, len, "RIAVVIO ora") ||')]
    assert "IyacClientInConsole(c) ? 0 : IYAC_ERR_NON_CONSOLE" in corpo and "IYAC_AZ_RIAVVIO" in corpo
    assert corpo.index("IyacClientInConsole") < corpo.index("IyacTorneoAutorizza")
    console = ct.corpo_funzione(PIPE, "IyacClientInConsole")
    assert "WTSGetActiveConsoleSessionId()" in console and "c->clientSessione == console" in console
    ammesso = ct.corpo_funzione(PIPE, "IyacClientAmmesso")
    assert "*sessioneClient = session;" in ammesso
    assert "c->clientSessione = 0;" in PIPE   # a ogni connessione si azzera prima del controllo del client


@pytest.mark.parametrize("comando,azione", [('"SONDE accendi") || IyacComando(req, len, "SONDE spegni")', "IYAC_AZ_SONDE_SPEGNI"),
                                            ('memcmp(req, "GIOCO ", 6) == 0', "IYAC_AZ_GIOCO_0"),
                                            ('memcmp(req, "PULIZIA ", 8) == 0', "IYAC_AZ_PULIZIA"),
                                            ('memcmp(req, "FINE", 4) == 0', "IYAC_AZ_FINE")])
def test_a_torneo_aperto_le_azioni_che_tolgono_copertura_vogliono_l_autorizzazione(comando, azione):
    corpo = PIPE[PIPE.index(comando):]
    corpo = corpo[: corpo.index("return TRUE;\n    }\n")]
    assert "aperto" in corpo and azione in corpo
    if azione != "IYAC_AZ_PULIZIA":
        effetto = {"IYAC_AZ_SONDE_SPEGNI": "IyacSondeImposta(accendi)", "IYAC_AZ_GIOCO_0": "IyacOverlayImpostaGioco(pid)",
                   "IYAC_AZ_FINE": "c->endRequested = TRUE"}[azione]
        assert corpo.index("IyacTorneoAutorizza") < corpo.index(effetto)
    else:
        assert corpo.index("IyacTorneoAutorizza") < PIPE[PIPE.index(comando):].index("IyacPuliziaComando")
    assert "aperto = IyacAvvioTorneoAperto();" in PIPE


def test_l_autorizzazione_arriva_solo_in_coda_ai_comandi_che_la_vogliono():
    separa = ct.corpo_funzione(PIPE, "IyacSeparaFirmato")
    for prefisso in ('"AVVIO "', '"RIAVVIO "', '"SONDE "', '"GIOCO "', '"PULIZIA "', '"FINE"'):
        assert prefisso in separa
    assert '"ELENCO' not in separa and '"OVERLAY' not in separa and '"INPUT' not in separa


def test_la_sfida_e_monouso_si_consuma_prima_dei_controlli_e_la_firma_si_verifica_con_cng():
    aut = ct.corpo_funzione(TORNEO, "IyacTorneoAutorizza")
    assert aut.index("c->sfidaValida = FALSE;") < aut.index("IyacTorneoLeggi")
    assert "IYAC_SFIDA_TORNEO_MS" in aut and "IYAC_BUILD_TORNEO" in aut
    assert aut.index("IyacTorneoControlla") < aut.index("IyacTorneoFirmaValida")
    firma = ct.corpo_funzione(TORNEO, "IyacTorneoFirmaValida")
    assert "BCryptVerifySignature" in firma and "BCRYPT_ECDSA_PUBLIC_P256_MAGIC" in firma and "IyacTorneoChiaveConfigurata()" in firma
    assert "BCryptGenRandom" in ct.corpo_funzione(TORNEO, "IyacTorneoSfida")
    assert re.search(r"static const BYTE IyacTorneoChiave\[64\] = \{ 0 \};", TORNEO)   # nel repository: non configurata


def test_torneo_aperto_solo_con_l_apertura_firmata_ancora_valida():
    aperto = ct.corpo_funzione(AVVIO, "IyacAvvioTorneoAperto")
    assert "return IyacAperturaSalvataValida(scadenza);" in aperto
    salvata = ct.corpo_funzione(AVVIO, "IyacAperturaSalvataValida")
    assert "IyacTorneoAperturaValida(testo, len, scadenza)" in salvata and "IYAC_REG_TORNEO_FIRMATO" in salvata
    imposta = ct.corpo_funzione(AVVIO, "IyacAvvioImposta")
    assert "firmato == NULL" in imposta and "IYAC_TORNEO_ORE_MAX * 3600ull" in imposta
    assert imposta.index("IYAC_REG_TORNEO_FIRMATO") < imposta.index("IYAC_REG_TORNEO_APERTO")


def test_a_torneo_aperto_le_sonde_sono_accese_da_sole():
    assert "g_sondeSpente == 0 && IyacAvvioTorneoAperto()" in ct.corpo_funzione(PCIE, "IyacSondeAccese")


def test_progetto_e_sintassi_del_servizio():
    proj = ct.sorgente("servizio/iyac_servizio.vcxproj")
    assert '<ClCompile Include="torneo.c" />' in proj and '<ClCompile Include="torneo_analisi.c" />' in proj
    if cc.MINGW is None:
        pytest.skip("serve mingw")
    assert cc.controlla_servizio(["pipe.c", "torneo.c", "torneo_analisi.c", "avvio.c", "pcie.c"]) == []
