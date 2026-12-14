"""
ac_driver/tests/test_ac_costruisci.py
=====================================
Costruzione per torneo e giocatore e riserva del driver (D197): sorgenti rimescolati che compilano ancora, segreto mascherato che
corrisponde alla chiave pubblica data al server, manifesto firmato valido per il server, lotti con sale diverso.
Funzioni coperte: SPEC D.18 (#179, D197)
"""

from __future__ import annotations

import base64
import json
import re
import sys
import zipfile
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "strumenti"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import compilatori as cc  # noqa: E402
import costruisci as C  # noqa: E402
import riserva_driver as R  # noqa: E402
from core import ac_build_logic as logica  # noqa: E402
from core import rilasci  # noqa: E402


def _array(testo: str, nome: str) -> bytes:
    m = re.search(rf"{nome}\[\d+\] = \{{ ([^}}]*) \}}", testo)
    return bytes(int(x, 16) for x in m.group(1).split(", "))


def test_prepara_mette_un_segreto_mascherato_che_corrisponde_alla_chiave_pubblica(tmp_path):
    dati = C.prepara(42, 11, tmp_path / "lavoro", seme=7)
    h = (tmp_path / "lavoro" / "servizio" / "iyac_build.h").read_text(encoding="utf-8")
    assert "#define IYAC_BUILD_TORNEO 42ull" in h
    grezzo = bytes(a ^ b for a, b in zip(_array(h, "IyacBuildSegreto"), _array(h, "IyacBuildMaschera")))
    assert grezzo[:64].hex() == dati["chiave_build"] and _array(h, "IyacBuildSegreto")[:64].hex() != dati["chiave_build"]
    segreto = ec.derive_private_key(int.from_bytes(grezzo[64:], "big"), ec.SECP256R1())
    assert C.impronta_segreto(segreto, 42, 11) == dati["segreto"] and logica.hex128_valido(dati["chiave_build"])
    salvato = json.loads((tmp_path / "lavoro" / "build.json").read_text(encoding="utf-8"))
    assert salvato == dati and grezzo[64:].hex() not in json.dumps(salvato)          # il segreto non sta nel file per il server


def test_due_build_hanno_nomi_e_ordine_diversi_e_niente_aiutante(tmp_path):
    C.prepara(42, 11, tmp_path / "a", seme=1)
    C.prepara(42, 12, tmp_path / "b", seme=2)
    pa = (tmp_path / "a" / "servizio" / "pulizia.c").read_text(encoding="utf-8")
    pb = (tmp_path / "b" / "servizio" / "pulizia.c").read_text(encoding="utf-8")
    assert "IyacPulDisco(" not in pa and pa != pb and "BOOL IyacPuliziaComando(" in pa     # le funzioni pubbliche restano
    proj = [(tmp_path / x / "servizio" / "iyac_servizio.vcxproj").read_text(encoding="utf-8") for x in "ab"]
    assert proj[0] != proj[1] and sorted(re.findall(r'ClCompile Include="(\w+\.c)"', proj[0])) == \
        sorted(re.findall(r'ClCompile Include="(\w+\.c)"', proj[1]))
    assert not (tmp_path / "a" / "servizio" / "aiutante").exists()


@pytest.mark.skipif(cc.MINGW is None, reason="mingw non installato")
def test_i_sorgenti_rimescolati_compilano_ancora(tmp_path):
    C.prepara(42, 11, tmp_path / "lavoro", seme=3)
    assert cc.controlla_servizio(radice=tmp_path / "lavoro") == []


def test_il_pacchetto_ha_un_manifesto_che_il_server_accetta(tmp_path, monkeypatch):
    C.prepara(42, 11, tmp_path / "lavoro", seme=4)
    (tmp_path / "iyac.sys").write_bytes(b"MZ driver")
    (tmp_path / "iyac_servizio.exe").write_bytes(b"MZ servizio")
    owner = Ed25519PrivateKey.generate()
    monkeypatch.setenv("IYOKAI_CHIAVE_PRIVATA", base64.b64encode(owner.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())).decode())
    m = C.pacchetto(tmp_path / "lavoro", tmp_path / "iyac.sys", tmp_path / "iyac_servizio.exe", "ac/42-11", tmp_path / "out")
    firma = (tmp_path / "out" / "manifesto.sig").read_text(encoding="ascii").strip()
    assert logica.manifesto_valido(m) and rilasci.firma_valida(m, firma, owner.public_key())
    assert m["file"][0]["percorso"] == "ac/42-11/iyac-ac.zip"
    with zipfile.ZipFile(tmp_path / "out" / "iyac-ac.zip") as z:
        assert set(z.namelist()) == {"iyac.sys", "iyac_servizio.exe", "dati/overlay_noti.txt", "AVVISO.txt", "installa.ps1"}
        assert "[it]" in z.read("AVVISO.txt").decode("utf-8")


def test_il_lotto_della_riserva_ha_sali_diversi_e_il_ddf(tmp_path):
    varianti = R.lotto("2026-12", 3, tmp_path / "lotto")
    assert varianti == ["v01", "v02", "v03"]
    sali = {(tmp_path / "lotto" / v / "include" / "iyac_lotto.h").read_text(encoding="utf-8") for v in varianti}
    assert len(sali) == 3
    ddf = (tmp_path / "lotto" / "iyac-2026-12.ddf").read_text(encoding="ascii")
    assert "v02\\iyac.sys" in ddf and "CabinetNameTemplate=iyac-2026-12.cab" in ddf
    with pytest.raises(ValueError):
        R.lotto("2026/12", 3, tmp_path / "altro")
    (tmp_path / "att" / "v01").mkdir(parents=True)
    (tmp_path / "att" / "v01" / "iyac.sys").write_bytes(b"x")
    assert R.impronte(tmp_path / "att") == ["2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881"]


def test_il_driver_tiene_il_sale_del_lotto():
    testo = cc.RADICE.joinpath("driver", "driver.c").read_text(encoding="utf-8")
    assert '#include "../include/iyac_lotto.h"' in testo and "(const volatile unsigned char *)IyacLottoSale" in testo
