"""
tests/support/tornei_finto.py
=============================
Il servizio dei tornei FINTO (D166) sulle rotte `/api/ac/` del bot (D164, contratto in CONTRATTO_API_AC.md del ramo iyokai-ac).
Il consenso lo tiene il servizio per torneo e modulo; gli indirizzi dei pezzi sono https firmati; `ac_caricamento` confronta
l'impronta ricevuta in partita con quella del file caricato.
"""

import hashlib
from datetime import datetime, timezone

from desktop.iyokai_desktop.servizio import ErroreServizio

ORA = 1_000_000.0
IO = 111111111111111111
AVVERSARIO = 222222222222222222


def iso(secondi: float) -> str:
    return datetime.fromtimestamp(secondi, timezone.utc).isoformat()


def dichiarazione(versione="v7", partner=("Acme",), giorni=90, documenti=None):
    return {
        "versione": versione, "raccolta": ["processi"], "non_rileva": ["dma"], "partner": list(partner), "privato": False, "giorni": giorni,
        "documenti": documenti if documenti is not None else {"regolamento": "Si gioca a fair play.\n" * 3, "privacy": "Ecco cosa registriamo.\n" * 3},
        "moduli": ["tornei", "registrazione", "anticheat"], "durata": {"minima": 10, "massima": 480, "predefinita": 180},
    }


def torneo(id=5, nome="Coppa Volpe", gioco="CS2", match_attivo=None, **extra):
    return {"id": id, "nome": nome, "gioco": gioco, "regole": "Regola uno.", "consenso": {}, "match_attivo": match_attivo, "dichiarazione": dichiarazione(**extra)}


class ServizioTorneiFinto:
    def __init__(self, ora=lambda: ORA, tornei=None) -> None:
        self.ora = ora
        self.chiamate: list[tuple] = []
        self.tornei = tornei if tornei is not None else [torneo(match_attivo=None)]
        self.consensi: list[dict] = []
        self.impronte: dict[tuple, str] = {}
        self.caricati: dict[tuple, str] = {}
        self.richiesta = None  # la risposta di `ac_richiesta` (o None)
        self.errore_url = None
        self.errore_rete = False
        self.risultati: list[dict] = []
        self.classifica_dati = {"torneo": "Coppa Volpe", "formato": "girone", "righe": [{"giocatore": str(IO), "giocati": 2, "vittorie": 2, "pareggi": 0, "sconfitte": 0, "punti": 6, "differenza": 4}]}
        self.revocati: list[tuple] = []
        self.dettagli: dict | None = None  # la risposta di `ac_match` (o None: il servizio risponde 404)
        self.eventi_diretta: list[dict] = []  # gli eventi che la diretta manda prima di chiudere
        self.errore_diretta = None
        self.esito_rapporto = {"esito": "pulito", "abi": 2, "mancanti": [], "scartati": 0}  # la risposta di `ac_rapporto`

    # ------------------------------------------------ identità
    def io(self):
        return {"utente": str(IO)}

    # ------------------------------------------------ torneo e consenso
    def ac_tornei(self):
        self.chiamate.append(("tornei",))
        return self.tornei

    def ac_codice(self, codice):
        self.chiamate.append(("codice", codice))
        if codice != "VOLPE-2026":
            raise ErroreServizio("ac_codice_non_valido", 404)
        t = self.tornei[0]
        return {"torneo": {"id": t["id"], "nome": t["nome"], "gioco": t["gioco"], "privato": False}, "dichiarazione": t["dichiarazione"]}

    def ac_consenso(self, torneo_id, versione, modulo, durata_minuti, invio_partner=False):
        self.chiamate.append(("consenso", torneo_id, versione, modulo, durata_minuti, invio_partner))
        if versione != self.tornei[0]["dichiarazione"]["versione"]:
            raise ErroreServizio("ac_informativa_cambiata", 409)
        self.consensi.append({"torneo": torneo_id, "modulo": modulo, "minuti": durata_minuti})
        return {"cosa": ["x"], "scade_il": iso(self.ora() + durata_minuti * 60)}

    def _chiama(self, metodo, percorso, parametri=None, corpo=None, massimo=None):
        """Solo l'autorizzazione del torneo per il servizio AC (D210), con una firma finta: la verifica il servizio vero."""
        assert (metodo, percorso) == ("POST", "/api/ac/torneo"), percorso
        self.chiamate.append(("torneo_ac", corpo["torneo"], corpo["azione"]))
        return {"messaggio": (f"IYAC-TORNEO 1\n{corpo['azione']}\n{corpo['torneo']}\n{corpo['build']}\n{corpo['sessione']}\n"
                              f"1780000300\n{corpo['sfida']}\nFIRMA " + "c" * 128), "scadenza": 1780000300}

    def ac_nonce(self):
        self.chiamate.append(("nonce",))
        return "ab" * 32

    def ac_rapporto(self, match, risposta, versione_client):
        self.chiamate.append(("rapporto", match, risposta, versione_client))
        return self.esito_rapporto

    def ac_revoca(self, torneo_id, modulo):
        self.chiamate.append(("revoca", torneo_id, modulo))
        if self.errore_rete:
            raise ErroreServizio("rete_non_raggiungibile")
        self.revocati.append((torneo_id, modulo))
        return True

    def ac_classifica(self, torneo_id, etag=None):
        self.chiamate.append(("classifica", torneo_id, etag))
        if etag is not None and etag == self.classifica_dati.get("etag"):
            return None  # 304
        return self.classifica_dati

    def ac_match(self, match):
        self.chiamate.append(("match", match))
        if self.dettagli is None:
            raise ErroreServizio("ac_match_sconosciuto", 404)
        return self.dettagli

    def ac_diretta(self, torneo_id, alla_classifica, ultimo=None, fermati=None):
        self.chiamate.append(("diretta", torneo_id, ultimo))
        if self.errore_diretta:
            raise self.errore_diretta
        for evento in self.eventi_diretta:
            alla_classifica(evento)

    # ------------------------------------------------ registrazione
    def ac_impronta(self, match, numero, sha256):
        self.chiamate.append(("impronta", match, numero))
        if self.errore_rete:
            raise ErroreServizio("rete_non_raggiungibile")
        if self.impronte.get((match, numero), sha256) != sha256:
            raise ErroreServizio("ac_impronta_diversa", 409)
        esito = "uguale" if (match, numero) in self.impronte else "nuova"
        self.impronte[(match, numero)] = sha256
        return esito

    def ac_richiesta(self, match):
        self.chiamate.append(("richiesta", match))
        return self.richiesta

    def ac_destinazione(self, match, numero, byte, sha256):
        self.chiamate.append(("destinazione", match, numero, byte, sha256))
        return {"url": f"https://deposito.example/{match}/{numero}?firma=abc", "intestazioni": {"x-amz-checksum-sha256": "AAAA"}}

    def carica_a_url_firmato(self, url, percorso, avanzamento=None, intestazioni=None):
        self.chiamate.append(("carica", url, intestazioni))
        if self.errore_url:
            raise self.errore_url
        parti = url.split("?")[0].rsplit("/", 2)
        with open(percorso, "rb") as f:
            self.caricati[(int(parti[1]), int(parti[2]))] = hashlib.sha256(f.read()).hexdigest()

    def ac_caricamento(self, match, numero, sha256):
        self.chiamate.append(("caricamento", match, numero))
        if self.impronte.get((match, numero)) != sha256 or self.caricati.get((match, numero)) != sha256:
            return "diverso"
        mancanti = [k for k in self.impronte if k[0] == match and k not in self.caricati]
        return "in_corso" if mancanti else "completata"  # il servizio sa quanti pezzi ha ricevuto in partita

    # ------------------------------------------------ punteggio
    def ac_risultato_ufficiale(self, match, nome_fonte, payload, squadre):
        self.risultati.append({"match": match, "fonte": "ufficiale", "nome_fonte": nome_fonte, "payload": payload, "squadre": squadre})
        return {"stato": "in_attesa", "fonte": "ufficiale"}

    def ac_risultato_capitano(self, match, punteggi, screenshot):
        self.risultati.append({"match": match, "fonte": "capitano", "punteggi": punteggi, "screenshot": screenshot})
        return {"stato": "da_confermare", "fonte": "capitano"}

    def ac_risultato_conferma(self, match):
        self.chiamate.append(("conferma", match))
        return {"ok": True}

    def ac_risultato_contesta(self, match, motivo):
        self.chiamate.append(("contesta", match, motivo))
        return {"ok": True}
