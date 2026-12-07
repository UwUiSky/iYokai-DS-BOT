# Scheda DK1 — Correzioni dalla caccia al programma per PC (iYokai Desktop)

Ramo `fix/desktop-caccia`, copia `/home/user/wt-desktop-caccia`, database `iyokai_wdesk`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wdesk`). Rapporto: `.claude/rapporti/caccia_desktop.md`. Issue #178.
Prove: `/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/desktop/test_prova_*.py`
(lancio: `PYTHONPATH=. QT_QPA_PLATFORM=offscreen <python> -m pytest -p tests.conftest -c pytest.ini <file>`).

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta, mai due pytest insieme. Prima il test rosso.

## Voci (confermati)
1. Cambio torneo: il consenso alla registrazione (e la scelta del microfono) vale per UN torneo; passando a un altro
   torneo la registrazione si spegne finché non si accetta di nuovo per quello.
2. Il consenso «tornei» del torneo lasciato si revoca sul servizio.
3. Spegnere un modulo: ffmpeg e invio delle impronte fuori dal filo grafico; un errore del servizio (503/401/rete) non
   impedisce la revoca (che resta in coda e si riprova).
4. Impostazioni: un blocco per `_salva` e scrittura atomica (file temporaneo + `os.replace`); un file illeggibile non
   cancella i valori (non si sovrascrive con `{}`).
5. Ultima versione vista: una per canale; un rilascio ritirato non blocca per sempre (rifiuto solo se più vecchia di
   quella installata o della vista sullo stesso canale; niente «firma non valida» falso).
6. «Più tardi» con l'installatore già pronto: non si riscarica.
7. Il giro ogni 5 s salta se quello di prima è ancora in corso; nessuna impronta inviata due volte.
8. Risposte troncate/riga di stato storta → `rete_non_raggiungibile`; corpo d'errore JSON non dizionario gestito.
9. Le 11 chiavi mancanti nelle 10 lingue di `desktop/.../lingue/*.json` (con un test che confronta le chiavi usate).
## Plausibili (da fare, piccoli)
10. Ascolto avvisi: su 403 e 426 si ferma e lo dice.
11. Cambio dell'indirizzo del servizio: il codice personale non si manda al nuovo indirizzo; si chiede di ricollegarsi.
12. «Scollega» revoca sempre sul servizio (anche senza elenco caricato), poi toglie il codice dal PC.
13. All'uscita le revoche in coda si mandano (con un tempo massimo breve) o restano salvate per il prossimo avvio.
14. Vista web integrata: navigazione limitata all'host del pannello; il resto si apre nel browser di sistema.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-web.md`.
- Solo i test delle voci + test del Desktop toccati + cricchetti (frasi, cancello).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #178`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Passo live `DSK-CACCIA` in VERIFICA_LIVE. Rapporto breve.
