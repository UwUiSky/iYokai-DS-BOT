"""
desktop/iyokai_desktop/cli.py
=============================
Il programma a righe di comando di iYokai Desktop: legge gli argomenti, chiama la libreria (libreria.py) e scrive
i risultati. Collegamento con codice breve, dispositivi, riepilogo, rich presence (stato, profili, rotazione), avvisi
e storico delle menzioni, storico dei comandi, traduzione rapida, testi pronti, i miei server, pannello rapido dello
staff, funzioni che aspettano l'approvazione di Discord.
Funzioni coperte: SPEC D.1-D.11
Dipende da: libreria.py
"""

from __future__ import annotations

import argparse
import getpass
import sys
from threading import Event

from . import appunti, notifiche, presenza
from .impostazioni import ErroreImpostazioni, Impostazioni, cartella_config, lingua_base
from .ipc import ClienteIPC, ErroreIPC
from .libreria import Programma
from .servizio import ErroreServizio, Servizio

MESSAGGI = {
    "it": {
        "token_non_valido": "Codice non valido o revocato: ricrealo con il comando dell'app iYokai.",
        "rete_non_raggiungibile": "Il servizio iYokai non risponde.", "troppe_richieste": "Troppe richieste: aspetta un minuto.",
        "nessun_servizio": "Manca l'indirizzo del servizio: usa `configura --servizio`.",
        "nessun_codice": "Non sei collegato: usa `collega`.", "nessun_app_id": "Manca l'ID dell'applicazione: usa `configura --app-id`.",
        "nessun_permesso": "Non hai il permesso per questa azione in quel server.", "ok": "Fatto.",
        "indirizzo_cambiato": "Indirizzo cambiato: il codice di prima non vale più qui. Collega di nuovo con `collega`.",
        "dati_non_validi": "Dati non validi.", "server_sconosciuto": "Server sconosciuto (iYokai deve esserci).",
        "canale_sconosciuto": "Canale sconosciuto.", "membro_sconosciuto": "Membro non trovato.",
        "gerarchia": "Non puoi agire su quella persona.", "bot_senza_permessi": "Al bot mancano i permessi.",
        "azione_sconosciuta": "Azione sconosciuta.", "discord_non_trovato": "Discord non è aperto sul PC.",
        "da_attivare": "Da attivare: serve l'approvazione di Discord.", "nessun_testo": "Niente da fare.",
        "codice_breve": "Nell'app iYokai usa il comando collega del gruppo desktop e scrivi il codice {breve} (vale {minuti} minuti). Aspetto…",
        "collegato_come": "Collegato come «{nome}».", "accoppiamento_scaduto": "Il codice è scaduto: rilancia `collega`.",
        "accoppiamento_sconosciuto": "Collegamento non trovato: rilancia `collega`.", "annullato": "Annullato.",
        "troppi_accoppiamenti": "Il servizio ha troppe richieste di collegamento: riprova tra poco.",
        "troppi_dispositivi": "Hai già il massimo di PC Windows collegati: togline uno da un altro PC collegato (pagina Dispositivi) o su Discord con `/desktop dispositivi`, poi riscrivi il codice: vale ancora.",
        "ambito_mancante": "Questo dispositivo non ha il permesso staff: accendilo dall'app iYokai (comando staff del gruppo desktop).",
        "dispositivo_sconosciuto": "Dispositivo non trovato.", "nome_non_valido": "Nome non valido: da 1 a 40 lettere, cifre, spazi e . ( ) - _",
        "token_revocato": "Non sei più in nessun server con iYokai: il collegamento è stato tolto.",
        "nessun_dispositivo": "Nessun dispositivo.", "questo_dispositivo": "(questo PC)",
        "riepilogo": "Server: {server} (staff in {staff}) · Dispositivi: {dispositivi} · Avvisi: {avvisi} · Ultimo avviso: {ultimo}",
        "si": "sì", "no": "no", "codice_nel": "Il codice è nel {dove}.", "deposito_sistema": "deposito delle credenziali del sistema",
        "deposito_file": "file della cartella delle impostazioni",
        "gui_mancante": "La finestra richiede PySide6: pip install -r desktop/requisiti-gui.txt",
    },
    "en": {
        "token_non_valido": "Code invalid or revoked: create it again with the iYokai app command.",
        "rete_non_raggiungibile": "The iYokai service is not answering.", "troppe_richieste": "Too many requests: wait a minute.",
        "nessun_servizio": "Service address missing: use `configura --servizio`.",
        "nessun_codice": "You are not connected: use `collega`.", "nessun_app_id": "Application ID missing: use `configura --app-id`.",
        "nessun_permesso": "You lack the permission for this action in that server.", "ok": "Done.",
        "indirizzo_cambiato": "Address changed: the old code is not valid here. Link again with `collega`.",
        "dati_non_validi": "Invalid data.", "server_sconosciuto": "Unknown server (iYokai must be there).",
        "canale_sconosciuto": "Unknown channel.", "membro_sconosciuto": "Member not found.",
        "gerarchia": "You cannot act on that person.", "bot_senza_permessi": "The bot lacks permissions.",
        "azione_sconosciuta": "Unknown action.", "discord_non_trovato": "Discord is not open on this PC.",
        "da_attivare": "To be enabled: needs Discord approval.", "nessun_testo": "Nothing to do.",
        "codice_breve": "In the iYokai app use the collega command of the desktop group and type the code {breve} (valid {minuti} minutes). Waiting…",
        "collegato_come": "Connected as \"{nome}\".", "accoppiamento_scaduto": "The code expired: run `collega` again.",
        "accoppiamento_sconosciuto": "Connection not found: run `collega` again.", "annullato": "Cancelled.",
        "troppi_accoppiamenti": "The service has too many connection requests: try again shortly.",
        "troppi_dispositivi": "You already have the maximum number of Windows PCs connected: remove one from another connected PC (Devices page) or on Discord with `/desktop dispositivi`, then type the code again: it is still valid.",
        "ambito_mancante": "This device lacks the staff permission: turn it on from the iYokai app (staff command of the desktop group).",
        "dispositivo_sconosciuto": "Device not found.", "nome_non_valido": "Invalid name: 1 to 40 letters, digits, spaces and . ( ) - _",
        "token_revocato": "You are no longer in any server with iYokai: the connection was removed.",
        "nessun_dispositivo": "No devices.", "questo_dispositivo": "(this PC)",
        "riepilogo": "Servers: {server} (staff in {staff}) · Devices: {dispositivi} · Alerts: {avvisi} · Last alert: {ultimo}",
        "si": "yes", "no": "no", "codice_nel": "The code is in the {dove}.", "deposito_sistema": "system credential store",
        "deposito_file": "file in the settings folder",
        "gui_mancante": "The window needs PySide6: pip install -r desktop/requisiti-gui.txt",
    },
}


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="iyokai_desktop", description="iYokai Desktop")
    sub = p.add_subparsers(dest="comando", required=True)
    c = sub.add_parser("configura")
    c.add_argument("--servizio")
    c.add_argument("--app-id")
    c.add_argument("--lingua")
    co = sub.add_parser("collega")
    co.add_argument("--nome", help="il nome di questo PC nell'elenco dei dispositivi (predefinito: il nome del computer)")
    co.add_argument("--manuale", action="store_true", help="incolla il codice lungo creato dall'app (collegamento a mano)")
    sub.add_parser("scollega")
    dv = sub.add_parser("dispositivi")
    dv.add_argument("--revoca", type=int, help="scollega il dispositivo con questo numero")
    sub.add_parser("riepilogo")
    pr = sub.add_parser("presenza")
    pr.add_argument("--details")
    pr.add_argument("--state")
    pr.add_argument("--large-image")
    pr.add_argument("--large-text")
    pr.add_argument("--small-image")
    pr.add_argument("--small-text")
    pr.add_argument("--bottone", action="append", default=[], help="«Testo|https://indirizzo» (al massimo 2)")
    pr.add_argument("--timer", help="«avvio» o i secondi alla fine")
    pr.add_argument("--profilo", help="usa un profilo salvato")
    pr.add_argument("--ferma", action="store_true")
    pf = sub.add_parser("profilo")
    pf.add_argument("azione", choices=["salva", "elenco", "elimina"])
    pf.add_argument("nome", nargs="?")
    pf.add_argument("--details")
    pf.add_argument("--state")
    pf.add_argument("--large-image")
    pf.add_argument("--large-text")
    pf.add_argument("--small-image")
    pf.add_argument("--small-text")
    pf.add_argument("--bottone", action="append", default=[])
    pf.add_argument("--timer")
    ro = sub.add_parser("rotazione")
    ro.add_argument("profili", nargs="+")
    ro.add_argument("--ogni", type=int, default=30)
    sub.add_parser("avvisi")
    me = sub.add_parser("menzioni")
    me.add_argument("--tipo")
    me.add_argument("--apri", type=int, help="numero della riga da aprire")
    sub.add_parser("storico")
    tr = sub.add_parser("traduci")
    tr.add_argument("testo", nargs="?")
    tr.add_argument("--lingua", default="en")
    sub.add_parser("traduci-appunti").add_argument("--lingua", default="en")
    sub.add_parser("risposte")
    sub.add_parser("incolla").add_argument("nome")
    sub.add_parser("server")
    sub.add_parser("radio")
    st = sub.add_parser("staff")
    st.add_argument("azione", choices=["azioni", "blocca", "sblocca", "timeout", "annuncio"])
    st.add_argument("server", type=int)
    st.add_argument("a", nargs="?", help="canale o utente")
    st.add_argument("b", nargs="?", help="minuti o testo")
    st.add_argument("--motivo", default="")
    sub.add_parser("avanzate")
    gu = sub.add_parser("gui", help="apre la finestra")
    gu.add_argument("--nascosto", action="store_true", help="parte nella barra delle notifiche, senza aprire la finestra")
    gu.add_argument("--autotest", action="store_true", help="prova che la finestra parte e esce (per la costruzione)")
    return p


def _campi(a) -> dict:
    campi = {k: getattr(a, k, None) for k in ("details", "state", "large_image", "large_text", "small_image", "small_text", "timer")}
    campi["bottoni"] = [tuple(b.split("|", 1)) for b in getattr(a, "bottone", [])]
    return {k: v for k, v in campi.items() if v}


def main(argv=None, *, uscita=print, impostazioni: Impostazioni | None = None, servizio_di=Servizio, cliente_di=ClienteIPC,
         chiedi_codice=getpass.getpass, fermati: Event | None = None) -> int:
    a = _parser().parse_args(argv)
    imp = impostazioni or Impostazioni(cartella_config())
    lingua = lingua_base(imp.leggi("lingua", "it"))
    testi = MESSAGGI.get(lingua, MESSAGGI["it"])

    def testo(codice: str, **valori) -> str:
        modello = testi.get(codice, codice)
        return modello.format(**valori) if valori else modello

    def dire(codice: str, **valori) -> None:
        uscita(testo(codice, **valori))

    programma = Programma(imp, servizio_di, cliente_di)
    try:
        return _esegui(a, programma, uscita, dire, testo, lingua, chiedi_codice, fermati or Event())
    except ErroreServizio as e:
        dire(e.codice)
    except (ErroreIPC, presenza.ErrorePresenza, ErroreImpostazioni, appunti.ErroreAppunti) as e:
        dire(getattr(e, "codice", None) or str(e).split(":")[0])
    return 1


def _esegui(a, programma: Programma, uscita, dire, testo, lingua, chiedi_codice, fermati) -> int:
    c = a.comando
    if c == "configura":
        ricollegare = programma.configura(a.servizio, a.app_id, a.lingua)
        dire("ok")
        if ricollegare:
            dire("indirizzo_cambiato")
    elif c == "collega":
        _collega(a, programma, dire, testo, chiedi_codice, fermati)
    elif c == "scollega":
        programma.scollega()
        dire("ok")
    elif c == "dispositivi":
        return _dispositivi(a, programma, uscita, dire, testo)
    elif c == "riepilogo":
        r = programma.riepilogo()
        server = r.get("server", [])
        dire("riepilogo", server=len(server), staff=sum(1 for s in server if s.get("staff")), dispositivi=r.get("dispositivi", 0),
             avvisi=testo("si" if r.get("avvisi") else "no"), ultimo=r.get("ultimo_evento", 0))
    elif c == "presenza":
        programma.presenza(None if a.ferma or a.profilo else _campi(a), a.profilo, a.ferma)
        dire("ok")
    elif c == "profilo":
        _profilo(a, programma, uscita, dire)
    elif c == "rotazione":
        programma.rotazione(a.profili, a.ogni, fermati)
    elif c == "avvisi":
        programma.avvisi(fermati)
    elif c == "menzioni":
        _menzioni(a, programma, uscita, dire, lingua)
    elif c == "storico":
        dati = programma.storico()
        uscita("\n".join(f"{x['quando'][:16]}  {x['comando']}" for x in dati.get("comandi", [])) or "-")
        uscita("\n".join(f"{x['quando'][:16]}  {x['azione']} {x['dettaglio']} -> {x['esito']}" for x in dati.get("azioni", [])) or "-")
    elif c == "traduci":
        testo = a.testo or sys.stdin.read().strip()
        if not testo:
            dire("nessun_testo")
            return 1
        uscita(programma.traduci(testo, a.lingua))
    elif c == "traduci-appunti":
        uscita(programma.traduci_appunti(a.lingua))
    elif c == "risposte":
        uscita("\n".join(f"{r['nome']}: {r['testo'][:60]}" for r in programma.risposte()) or "-")
    elif c == "incolla":
        programma.incolla(a.nome)
        dire("ok")
    elif c == "server":
        for s in programma.server():
            uscita(f"{s['nome']}  iYokai" + ("  staff" if s["staff"] else "") + (f"  {s['pannello']}" if s.get("pannello") else ""))
    elif c == "radio":
        r = programma.radio()
        uscita(f"{r['titolo']} ({r['numero']}/{r['totale']})" if r.get("attiva") else "-")
    elif c == "staff":
        return _staff(a, programma, uscita, dire)
    elif c == "gui":
        return _gui(a, dire)
    elif c == "avanzate":
        for nome, scope, descrizione in programma.funzioni_da_attivare():
            uscita(f"{nome}  [{scope}]  {descrizione}")
        dire("da_attivare")
    return 0


def _collega(a, programma: Programma, dire, testo, chiedi_codice, fermati) -> None:
    if a.manuale:
        programma.collega_a_mano(chiedi_codice("Codice (dal comando dell'app iYokai): "))
        dire("ok")
    else:
        nome = programma.accoppia(
            a.nome, lambda codice, secondi: dire("codice_breve", breve=codice, minuti=secondi // 60), fermati,
            avvisa=lambda avviso: dire("troppi_dispositivi") if avviso == "troppi_dispositivi" else None,
        )
        dire("collegato_come", nome=nome)
    dove = programma.imp.dove_e_il_codice()
    dire("codice_nel", dove=testo("deposito_sistema" if dove == "sistema" else "deposito_file"))


def _profilo(a, programma: Programma, uscita, dire) -> None:
    if a.azione == "elenco":
        uscita("\n".join(programma.archivio.nomi()) or "-")
    elif a.azione == "salva":
        programma.archivio.salva(a.nome or "", _campi(a))
        dire("ok")
    else:
        uscita("ok" if programma.archivio.elimina(a.nome or "") else "-")


def _menzioni(a, programma: Programma, uscita, dire, lingua) -> None:
    eventi = programma.eventi(a.tipo)
    if a.apri:
        if not 1 <= a.apri <= len(eventi) or not programma.apri_messaggio(eventi[a.apri - 1]):
            dire("nessun_testo")
    else:
        uscita("\n".join(notifiche.riga_storico(e, n, lingua) for n, e in enumerate(eventi, 1)) or "-")


def _gui(a, dire) -> int:
    """La finestra sta in un pacchetto a parte (serve PySide6): senza, il resto del programma funziona lo stesso."""
    try:
        from .gui.app import avvia
    except ImportError:
        dire("gui_mancante")
        return 1
    return avvia(nascosto=a.nascosto, prova=a.autotest)


def _dispositivi(a, programma: Programma, uscita, dire, testo) -> int:
    if a.revoca is not None:
        programma.revoca_dispositivo(a.revoca)
        dire("ok")
        return 0
    elenco = programma.dispositivi()
    for d in elenco:
        uscita(f"{d['id']}  {d['nome']}  [{', '.join(d['ambiti'])}]" + (f"  {testo('questo_dispositivo')}" if d.get("questo") else ""))
    if not elenco:
        dire("nessun_dispositivo")
    return 0


def _staff(a, programma: Programma, uscita, dire) -> int:
    if a.azione == "azioni":
        for x in programma.staff_azioni(a.server):
            uscita(f"{x['quando'][:16]}  {x['azione']} {x['dettaglio']} -> {x['esito']}")
        return 0
    try:
        if a.azione in ("blocca", "sblocca"):
            esito = programma.staff_azione(a.server, a.azione + "_canale", channel_id=int(a.a))
        elif a.azione == "timeout":
            esito = programma.staff_azione(a.server, "timeout", target_id=int(a.a), minuti=int(a.b), motivo=a.motivo)
        else:
            esito = programma.staff_azione(a.server, "annuncio", channel_id=int(a.a), testo=a.b or "")
    except (TypeError, ValueError):
        dire("dati_non_validi")
        return 1
    dire(esito)
    return 0 if esito == "ok" else 1
