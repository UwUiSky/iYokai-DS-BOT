"""
tests/support/tornei_finto.py
=============================
Il servizio dei tornei FINTO (D166): il backend (ramo iyokai-ac) non c'è ancora, quindi il programma si prova contro questo.
Rispetta il contratto: ogni chiamata dei moduli vuole l'id del consenso; il consenso ha una scadenza; gli indirizzi dei pezzi sono
https firmati; il completamento confronta le impronte avute durante la partita con i file caricati.
"""

import hashlib

from desktop.iyokai_desktop.servizio import ErroreServizio

DOCUMENTI_MODULO = [
    {"tipo": "eula", "versione": "3", "titolo": "EULA del modulo", "testo": "Accetti le regole del modulo.\n" * 3},
    {"tipo": "privacy", "versione": "2", "titolo": "Privacy del modulo", "testo": "Ecco cosa registriamo.\n" * 3},
]
DOCUMENTI_TORNEO = [{"tipo": "regolamento", "versione": "7", "titolo": "Regolamento del torneo", "testo": "Si gioca a fair play.\n" * 3}]


class ServizioTorneiFinto:
    def __init__(self, ora=lambda: 1_000_000.0, documenti_modulo=None, match=None) -> None:
        self.ora = ora
        self.chiamate: list[tuple] = []
        self.documenti_modulo = documenti_modulo or DOCUMENTI_MODULO
        self.match = match if match is not None else {"match": {"id": "m1", "stato": "in_attesa", "turno": "Quarti", "avversari": ["Volpi"], "registrazione": {"attiva": True}, "punteggio": {"fonte": "manuale"}}}
        self.consensi: dict[str, dict] = {}
        self.impronte: dict[tuple, str] = {}
        self.caricati: dict[tuple, str] = {}
        self.richiesta = None
        self.finestra_fino = 1_000_000.0 + 7 * 86400
        self.errore_url = None
        self.punteggi: list[dict] = []
        self.classifica_dati = {"righe": [{"posizione": 1, "nome": "Volpi", "punti": 9}]}

    def _serve(self, consenso):
        assert consenso in self.consensi, f"chiamata senza un consenso valido: {consenso!r}"
        if self.ora() >= self.consensi[consenso]["scadenza"]:
            raise ErroreServizio("consenso_scaduto", 403)

    # ------------------------------------------------ moduli
    def moduli_documenti(self, modulo):
        self.chiamate.append(("documenti", modulo))
        return self.documenti_modulo

    def moduli_consenso(self, modulo, documenti, durata_s, torneo_id=None):
        self.chiamate.append(("consenso", modulo, tuple((d["tipo"], d["versione"]) for d in documenti), durata_s, torneo_id))
        identificativo = f"cns_{modulo}_{len(self.consensi):04d}_xx"
        self.consensi[identificativo] = {"modulo": modulo, "scadenza": self.ora() + durata_s, "torneo": torneo_id}
        return {"consenso_id": identificativo, "scadenza": self.consensi[identificativo]["scadenza"]}

    # ------------------------------------------------ torneo
    def torneo_codice(self, codice, consenso):
        self._serve(consenso)
        self.chiamate.append(("codice", codice))
        if codice == "SCADUTO-1":
            raise ErroreServizio("codice_scaduto", 410)
        if codice != "VOLPE-2026":
            raise ErroreServizio("torneo_non_trovato", 404)
        return {"torneo": {"id": "t1", "nome": "Coppa Volpe", "gioco": "CS2", "pubblico": True, "stato": "in_corso"}, "documenti": DOCUMENTI_TORNEO,
                "regolamento": "Regola uno.\nRegola due.", "dashboard": "https://x.example/t/t1"}

    def torneo_match(self, torneo_id, consenso):
        self._serve(consenso)
        self.chiamate.append(("match", torneo_id))
        return self.match

    def torneo_classifica(self, torneo_id, consenso, etag=None):
        self._serve(consenso)
        self.chiamate.append(("classifica", torneo_id, etag))
        if etag == "e1":
            return None, "e1"
        return self.classifica_dati, "e1"

    # ------------------------------------------------ registrazione
    def registrazione_avvia(self, match_id, consenso, dati):
        self._serve(consenso)
        self.chiamate.append(("avvia", match_id, dati))
        return {"finestra_fino": self.finestra_fino}

    def registrazione_impronta(self, match_id, consenso, indice, sha256, byte):
        self._serve(consenso)
        self.chiamate.append(("impronta", match_id, indice))
        self.impronte[(match_id, indice)] = sha256
        return {"esito": "ok"}

    def registrazione_richiesta(self, match_id, consenso):
        self._serve(consenso)
        return {"richiesta": self.richiesta}

    def registrazione_url_pezzo(self, match_id, consenso, indice):
        self._serve(consenso)
        self.chiamate.append(("url", match_id, indice))
        return f"https://deposito.example/{match_id}/{indice}?firma=abc"

    def carica_a_url_firmato(self, url, percorso, avanzamento=None):
        self.chiamate.append(("carica", url))
        if self.errore_url:
            raise self.errore_url
        indice = int(url.split("?")[0].rsplit("/", 1)[1])
        match_id = url.split("?")[0].rsplit("/", 2)[1]
        with open(percorso, "rb") as f:
            self.caricati[(match_id, indice)] = hashlib.sha256(f.read()).hexdigest()

    def registrazione_completa(self, match_id, consenso, pezzi):
        self._serve(consenso)
        self.chiamate.append(("completa", match_id))
        for p in pezzi:
            if self.impronte.get((match_id, p["indice"])) != self.caricati.get((match_id, p["indice"])):
                raise ErroreServizio("impronta_diversa", 409)
        return {"esito": "ok"}

    # ------------------------------------------------ punteggio
    def punteggio_ufficiale(self, match_id, consenso, dati):
        self._serve(consenso)
        self.punteggi.append({"match": match_id, **dati})
        return {"esito": "ok"}

    def punteggio_manuale(self, match_id, consenso, mio, avversario, screenshot):
        self._serve(consenso)
        self.punteggi.append({"match": match_id, "fonte": "manuale", "mio": mio, "avversario": avversario, "screenshot": screenshot})
        return {"esito": "da_confermare"}

    def punteggio_conferma(self, match_id, consenso, esito):
        self._serve(consenso)
        self.chiamate.append(("conferma", match_id, esito))
        return {"esito": "ok"}
