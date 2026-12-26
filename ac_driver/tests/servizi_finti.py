"""
ac_driver/tests/servizi_finti.py
================================
Costruisce i due servizi, C e Rust, dalla stessa build di prova (`costruisci.prepara`) col driver finto, li installa in due Windows
finti (Wine) uguali e fa la stessa sessione con tutti e due: SESSIONE, elenco, torneo aperto con la firma del server, rapporti,
pulizia. Le chiavi del server e dell'elenco sono nuove a ogni costruzione.
Funzioni coperte: D197, D210, D237
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric import ec

from ac_driver.strumenti import costruisci, elenco
from ac_driver.tests import compilatori as cc
from ac_driver.tests import finto_driver as fd
from core.tornei import ac_torneo_logic as TL

FINTO = Path(__file__).resolve().parent / "finto"
TORNEO, UTENTE = 7, 42
BERSAGLIO = "x86_64-pc-windows-gnu"
LIBRERIE = ("advapi32 bcrypt ncrypt setupapi cfgmgr32 iphlpapi ws2_32 ole32 oleaut32 wbemuuid dwmapi gdi32 user32 wtsapi32 tbs hid "
            "wevtapi uuid").split()
CASA = "C:\\iyac"


def _fai(comando: list[str], **altro) -> None:
    r = subprocess.run(comando, capture_output=True, text=True, check=False, **altro)
    if r.returncode:
        raise AssertionError(f"{' '.join(map(str, comando[:6]))}…\n{r.stdout[-2000:]}\n{r.stderr[-4000:]}")


def _chiave_nel_c(file: Path, nome: str, xy: bytes) -> None:
    testo = file.read_text(encoding="utf-8")
    nuovo = testo.replace(f"{nome}[64] = {{ 0 }}", f"{nome}[64] = {{ {', '.join(map(str, xy))} }}")
    assert nuovo != testo, nome
    file.write_text(nuovo, encoding="utf-8")


def _chiave_nel_rust(file: Path, nome: str, xy: bytes) -> None:
    testo = file.read_text(encoding="utf-8")
    nuovo = testo.replace(f"static {nome}: [u8; 64] = [0; 64]", f"static {nome}: [u8; 64] = {list(xy)}")
    assert nuovo != testo, nome
    file.write_text(nuovo, encoding="utf-8")


class Costruzione:
    """I due eseguibili, il client e le DLL finte in `cartella`."""

    def __init__(self, cartella: Path, bersaglio_cargo: Path) -> None:
        self.cartella = cartella
        self.server = ec.generate_private_key(ec.SECP256R1())
        self.elenco = ec.generate_private_key(ec.SECP256R1())
        sorgenti = cartella / "build"
        costruisci.prepara(TORNEO, UTENTE, sorgenti, seme=1)
        server, chiave_elenco = bytes.fromhex(TL.chiave_pubblica_hex(self.server)), elenco.chiave_pubblica_xy(self.elenco.public_key())
        _chiave_nel_c(sorgenti / "servizio" / "torneo.c", "IyacTorneoChiave", server)
        _chiave_nel_c(sorgenti / "servizio" / "elenco.c", "IyacElencoChiave", chiave_elenco)
        rust = sorgenti / "rust" / "servizio" / "src"
        _chiave_nel_rust(rust / "torneo.rs", "CHIAVE_SERVER", server)
        _chiave_nel_rust(rust / "elenco.rs", "CHIAVE_ELENCO", chiave_elenco)
        corpo = (f"IYAC-ELENCO 1\ndata {date.today().isoformat()}\ndev 10ee 0666 finta\nven 10ee xilinx\ninp 046d c08b mouse\n"
                 f"inc 2341 arduino\ndrv {hashlib.sha256(b'driver finto').hexdigest()} finto\n")
        self.elenco_firmato = elenco.costruisci(corpo.encode(), self.elenco)   # uno solo: la firma cambia ogni volta
        self.exe = {"c": self._servizio_c(sorgenti), "rust": self._servizio_rust(sorgenti / "rust", bersaglio_cargo)}
        self.cliente = cartella / "cliente.exe"
        _fai([cc.MINGW, "-static", "-O1", "-o", str(self.cliente), str(FINTO / "cliente.c")])
        self.dll = {}
        for nome in ("tbs", "wevtapi", "ncrypt"):
            self.dll[nome] = cartella / f"{nome}.dll"
            _fai([cc.MINGW, "-shared", "-static", "-O1", "-Wl,--export-all-symbols", f"-DFINTA_{nome.upper()}", "-o", str(self.dll[nome]),
                  str(FINTO / "dll_finte.c"), "-lbcrypt"])

    def _servizio_c(self, sorgenti: Path) -> Path:
        cartella = cc._copia_con_include_unix(self.cartella / "c", "servizio", sorgenti)
        shutil.copy(FINTO / "driver_finto.c", cartella / "driver_io.c")
        uscita = self.cartella / "servizio_c.exe"
        processi, oggetti = [], []
        for f in sorted(cartella.glob("*.c")):
            oggetti.append(str(f.with_suffix(".o")))
            deviata = ["-DGetProcAddress=IyacFintoProcAddress"] if f.name in ("smm.c", "overlay.c") else []
            processi.append(subprocess.Popen(
                [cc.MINGW, "-O1", "-w", "-municode", "-D_WIN32_WINNT=0x0A00", "-DUNICODE", "-D_UNICODE",
                 "-DBCRYPT_SHA256_ALG_HANDLE=((BCRYPT_ALG_HANDLE)0x00000041)", *deviata, "-c", "-o", oggetti[-1], str(f)],
                stderr=subprocess.PIPE, text=True))
            if len(processi) % (os.cpu_count() or 2) == 0:
                processi[-1].wait()
        for p in processi:
            errori = p.communicate()[1]
            assert p.returncode == 0, errori[-3000:]
        _fai([cc.MINGW, "-municode", "-static", "-o", str(uscita), *oggetti, *(f"-l{x}" for x in LIBRERIE)])
        return uscita

    def _servizio_rust(self, rust: Path, bersaglio: Path) -> Path:
        _fai(["cargo", "build", "-p", "iyac-servizio", "--release", "--features", "finto", "--target", BERSAGLIO, "--target-dir",
              str(bersaglio)], cwd=rust)
        uscita = self.cartella / "servizio_rust.exe"
        shutil.copy(bersaglio / BERSAGLIO / "release" / "iyac_servizio.exe", uscita)
        return uscita


def smbios() -> bytes:
    """La tabella SMBIOS di un PC vero per forma, con nomi inventati: BIOS, scheda, telaio, processore e due banchi di RAM."""
    from ac_driver.tests.test_ac_rust import _struttura
    t = _struttura(0, bytes([1, 2, 0, 0xF0, 3, 0xFF, *[0] * 8, 0, 0, 5, 17, 255, 255]), "Ditta BIOS", "F31", "12/20/2025")
    t += _struttura(1, bytes([1, 2, 0, 3, *range(16), 6, 0, 0]), "Ditta", "PC", "Default string")
    t += _struttura(2, bytes([1, 2, 0, 4]), "Ditta", "Z790 AORUS", "x", " S123 ") + _struttura(3, bytes([0, 0x83, 0, 0, 0]))
    t += _struttura(4, bytes([1, 3, 0xCD, 2, 0x71, 6, 0x0B, 0, 255, 251, 235, 191, *[0] * 28]), "LGA1700", "Ditta")
    for i in range(2):
        t += _struttura(17, struct.pack("<HHHHHBBBBHBBBB", 1, 0xFFFE, 64, 64, 16384, 9, 0, 1, 2, 128, 3, 4, 5, 6) + bytes(12),
                        "DIMM", "P0", "Ditta", f"1A2B{i:04d}", "x", "CMK32GX5")
    t += bytes([127, 4, 0, 0, 0, 0])
    return bytes([0, 3, 4, 0]) + struct.pack("<I", len(t)) + t


def prepara_wine(prefisso: Path) -> None:
    """Un Windows finto pulito."""
    prefisso.mkdir(parents=True)
    Path("/run/user", str(os.getuid())).mkdir(mode=0o700, parents=True, exist_ok=True)   # il wineserver di Debian la vuole
    zitto = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "check": False}
    subprocess.run(["wine", "wineboot", "-i"], env=_ambiente(prefisso), timeout=100, **zitto)
    subprocess.run(["wineserver", "-k", "-w"], env=_ambiente(prefisso), timeout=60, **zitto)
    if not (prefisso / "system.reg").exists():
        raise AssertionError("Wine non si prepara")
    # La pulizia cerca e cancella su tutti i dischi: qui dentro non deve arrivare al disco vero.
    for collegamento in (prefisso / "dosdevices").iterdir():
        if collegamento.name != "c:":
            collegamento.unlink()
    for cartella, sotto, _ in os.walk(prefisso / "drive_c"):
        for nome in sotto:
            if (qui := Path(cartella, nome)).is_symlink():
                qui.unlink()
                qui.mkdir()


def _isolato(prefisso: Path) -> bool:
    """Un disco solo, il suo, e nessuna cartella che porta fuori. Le porte (`com1`) Wine le rifà da sé: non sono dischi."""
    return [d.name for d in (prefisso / "dosdevices").iterdir() if d.name.endswith(":")] == ["c:"] and not any(
        Path(cartella, nome).is_symlink() for cartella, sotto, _ in os.walk(prefisso / "drive_c") for nome in sotto)


def _ambiente(prefisso: Path) -> dict[str, str]:
    return {**os.environ, "WINEPREFIX": str(prefisso), "WINEDEBUG": "-all", "DISPLAY": "", "WINEDLLOVERRIDES": "tbs,wevtapi,ncrypt=n"}


class Pc:
    """Un Windows finto con il servizio installato."""

    def __init__(self, base: Path, cartella: Path, build: Costruzione, quale: str, seme: int) -> None:
        self.quale, self.build, self.cartella, self.seme = quale, build, cartella, seme
        self.prefisso = cartella / quale
        shutil.copytree(base, self.prefisso, symlinks=True)
        self.disco = self.prefisso / "drive_c"
        self.casa = self.disco / "iyac"
        (self.casa / "dati").mkdir(parents=True)
        self.exe = self.casa / "iyac_servizio.exe"
        shutil.copy(build.exe[quale], self.exe)
        shutil.copy(build.cliente, self.casa / "cliente.exe")
        shutil.copy(cc.RADICE / "servizio" / "dati" / "overlay_noti.txt", self.casa / "dati")
        sistema = self.disco / "windows" / "system32"
        for nome, dll in build.dll.items():
            shutil.copy(dll, sistema / f"{nome}.dll")
        self.driver = sistema / "drivers" / "iyac.sys"
        self.driver.write_bytes(b"driver finto")
        (self.casa / "finto.bin").write_bytes(fd.scenario(seme))
        (self.casa / "tcg.bin").write_bytes(fd.registro_tcg(seme))
        (self.casa / "smbios.bin").write_bytes(smbios())
        self._copie()
        self._wine("regedit", "/S", self._registro())
        self._spegni()   # i servizi nuovi si vedono al prossimo avvio
        self.richieste = 0
        self.acceso = subprocess.Popen(["wine", f"{CASA}\\cliente.exe"], env=_ambiente(self.prefisso), stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._wine("sc", "start", "iYokaiAC")

    def _copie(self) -> None:
        """File sul disco per la pulizia: due copie nostre (una tenuta aperta dal client), una build vecchia per impronta, tre estranei."""
        giochi = self.disco / "giochi" / "copia è qui"
        giochi.mkdir(parents=True)
        nostro, senza_avviso = self.build.exe["rust"].read_bytes(), self.build.cliente.read_bytes()
        for nome, dati in (("copia.exe", nostro), ("in_uso.exe", nostro + b"1"), ("iyac_vecchio.exe", senza_avviso),
                           ("iyac_altro.exe", senza_avviso + b"2"), ("gioco.exe", senza_avviso), ("iyac_testo.exe", b"MZ" + bytes(300))):
            (giochi / nome).write_bytes(dati)

    def pulizia(self, nonce: str) -> bytes:
        """PULIZIA con l'impronta di `iyac_vecchio.exe`. Mai se il Windows finto vede il disco vero."""
        assert _isolato(self.prefisso)
        return self.chiedi_una(f"PULIZIA {nonce}\n{hashlib.sha256(self.build.cliente.read_bytes()).hexdigest()}".encode())

    def rimasti(self) -> set[str]:
        """I file che restano in casa e tra i giochi."""
        return {str(f.relative_to(self.disco)) for d in (self.casa, self.disco / "giochi", self.driver.parent)
                if d.exists() for f in d.rglob("*") if f.is_file()}

    def _registro(self) -> str:
        def servizio(nome: str, tipo: int, avvio: int, percorso: str) -> list[str]:
            return [rf"[HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\{nome}]", f'"Type"=dword:{tipo:08x}', f'"Start"=dword:{avvio:08x}',
                    '"ErrorControl"=dword:00000001', '"ObjectName"="LocalSystem"', f'"ImagePath"="{percorso}"'.replace("\\", "\\\\"), ""]

        ambiente = {"IYAC_FINTO": f"{CASA}\\finto.bin", "IYAC_TCG": f"{CASA}\\tcg.bin", "IYAC_TRACCIA": "C:\\traccia.txt",
                    "IYAC_SMBIOS": f"{CASA}\\smbios.bin"}
        if self.seme % 2:
            ambiente["IYAC_INDIRIZZI"] = "1"
        righe = ["REGEDIT4", "", *servizio("iYokaiAcDrv", 1, 3, "system32\\drivers\\iyac.sys"),
                 *servizio("iYokaiAC", 0x10, 3, f"{CASA}\\iyac_servizio.exe"),
                 r"[HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Control\Session Manager\Environment]",
                 *(f'"{k}"="{v}"'.replace("\\", "\\\\") for k, v in ambiente.items()), "",
                 r"[HKEY_LOCAL_MACHINE\SOFTWARE\iYokai\AC]", f'"DesktopExe"="{CASA}\\cliente.exe"'.replace("\\", "\\\\"), "",
                 r"[HKEY_CURRENT_USER\Software\Wine\DllOverrides]", *(f'"{d}"="native"' for d in self.build.dll), ""]
        (self.casa / "installa.reg").write_text("\r\n".join(righe), encoding="ascii")
        return f"{CASA}\\installa.reg"

    def _wine(self, *comando: str, secondi: int = 60) -> int:
        # Senza pipe: i processi di Wine che restano accesi le terrebbero aperte e si aspetterebbe per sempre.
        return subprocess.run(["wine", *comando], env=_ambiente(self.prefisso), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=secondi, check=False).returncode

    def _spegni(self) -> None:
        subprocess.run(["wineserver", "-k"], env=_ambiente(self.prefisso), timeout=30, check=False)

    def traccia(self) -> list[str]:
        """Le domande fatte a TPM, chiavi ed eventi, senza orari. In ordine alfabetico: i fili partono insieme."""
        grezza = (self.disco / "traccia.txt").read_text(encoding="utf-8", errors="replace")
        return sorted({re.sub(r"\d{4}-\d\d-\d\dT[\d:.]+Z", "ORA", riga) for riga in grezza.splitlines()})

    def servizi_rimasti(self) -> list[str]:
        """I nostri servizi ancora nel registro. Spegne Wine: solo allora il registro finisce sul disco."""
        # Dopo la pulizia il servizio si cancella quando si ferma, un attimo dopo la risposta: gli si dà il tempo.
        fine = time.monotonic() + 30
        while self._wine("sc", "query", "iYokaiAC") == 0 and time.monotonic() < fine:
            time.sleep(0.2)
        self._spegni()
        testo = (self.prefisso / "system.reg").read_text(encoding="utf-8", errors="replace")
        return re.findall(r"^\[System\\\\(?:Current)?ControlSet(?:001)?\\\\Services\\\\(iYokai\w+)\]", testo, re.M | re.I)

    def chiudi(self) -> None:
        self._spegni()
        shutil.rmtree(self.prefisso, ignore_errors=True)

    def chiedi(self, *richieste: bytes) -> list[bytes]:
        nomi = []
        for r in richieste:
            self.richieste += 1
            nomi.append(f"r{self.richieste}")
            (self.casa / nomi[-1]).write_bytes(r)
        self._wine(f"{CASA}\\cliente.exe", *(f"{CASA}\\{n}" for n in nomi))
        return [f.read_bytes() if (f := self.casa / f"{n}.r").exists() else b"(nessuna risposta)" for n in nomi]

    def chiedi_una(self, richiesta: bytes) -> bytes:
        return self.chiedi(richiesta)[0]

    def firmato(self, azione: str, durata: int = 300) -> bytes:
        """Il messaggio del server per `azione`, con la sfida di adesso."""
        s = json.loads(self.chiedi_una(b"TORNEO sfida"))
        return TL.firmato(self.build.server, azione, TORNEO, s["build"], s["sessione"], int(time.time()) + durata, s["sfida"]).encode()


def aspetta(vero, se_no: str, secondi: float = 60) -> None:
    fine = time.monotonic() + secondi
    while not vero():
        assert time.monotonic() < fine, se_no
        time.sleep(0.1)


def normale(testo: bytes) -> bytes:
    """Toglie da una risposta ciò che cambia da solo: orologio, giri dei fili, numeri dei processi, chiavi, firme e impronte di questi dati."""
    t = re.sub(rb'"(ora_unix|avvio_unix|secondi_attivo|secondi_rimasti|primo_ms|ultimo_ms|letture|intervalli)":\d+', rb'"\1":0', testo)
    t = re.sub(rb'"(sfida|chiave|sessione|build|variante|firma_build|firma|dichiarazione|chiave_attestata)":"[0-9a-f]{64,}"', rb'"\1":"x"', t)
    t = re.sub(rb'"pid":\d+,"exe":"cliente.exe"', b'"pid":0,"exe":"cliente.exe"', t)
    return re.sub(rb"\n(FIRMA|CHIAVE) [0-9a-f]+", rb"\n\1 x", t)


if __name__ == "__main__":
    sys.exit("si usa da test_ac_servizio_rust.py")
