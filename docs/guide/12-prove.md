# 12. Provare le modifiche

Per chi cambia il codice. I test usano un PostgreSQL vero e un Discord finto: non si collegano a niente.

## Preparare

Dalla cartella del repository, con il database `iyokai_test` della [guida 3.4](03-bot-sul-tuo-pc.md):

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
export DATABASE_URL="postgresql://iyokai:LA-PASSWORD@127.0.0.1:5432/iyokai_test"
```

Per usare più processi insieme l'utente deve poter creare database: `sudo -u postgres psql -c "ALTER USER iyokai CREATEDB;"`.

## Lanciare

| Vuoi | Comando |
|---|---|
| un file solo | `.venv/bin/python -m pytest -q tests/test_wiki_github.py` |
| ciò che riguarda i file cambiati | `.venv/bin/python scripts/smoke.py` |
| tutto (circa 15 minuti con 4 processori) | `scripts/suite.sh` |
| la finestra del Desktop | `pip install -r desktop/requisiti-prove-gui.txt`, poi `QT_QPA_PLATFORM=offscreen python -m pytest -q tests/test_desktop_gui_*.py` |

Lancia i test **senza** `OWNER_ID` e `MAIN_GUILD_ID` nell'ambiente.

## Rigenerare i documenti

Dopo aver aggiunto o cambiato un comando:

```bash
python3 scripts/elenco_comandi_per_lingua.py     # docs/comandi/
python3 scripts/genera_wiki_github.py            # pagine generate di docs/wiki/
```

Servono le stesse variabili obbligatorie del `.env`; vanno bene valori finti e il database di prova. Un test avvisa se te ne dimentichi.

## Prove dal vivo

`python scripts/collaudo.py` propone una per volta le prove da fare su Discord e segna l'esito: [COLLAUDO.md](../sviluppo/COLLAUDO.md).

## Correggere o aggiungere una lingua

I testi sono in `locales/<lingua>/`: `testi.json` (risposte) e `comandi.json` (nomi e descrizioni dei comandi).

- **Correggere:** cambia solo il testo e lascia uguali i segnaposto `{nome}`. Descrizioni: massimo 100 caratteri. Nomi dei comandi: minuscoli, senza spazi.
- **Aggiungere:** `python3 scripts/nuova_lingua.py <codice>` crea la cartella; poi il codice va in `LINGUE` e `NOMI_LINGUE` di `core/base/i18n.py`, e serve una migrazione che allarga il controllo di `user_language`.
- **Controllare:** `python3 scripts/controlla_lingue.py` elenca ciò che manca.

## Aggiornare le librerie

Si cambia `requirements.txt`, poi:

```bash
uv pip compile --universal --python-version 3.12 --generate-hashes --upgrade --exclude-newer <una settimana fa> requirements.txt -o requirements.lock
```

La settimana di attesa evita di installare un pacchetto appena manomesso.
