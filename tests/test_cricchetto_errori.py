"""
tests/test_cricchetto_errori.py
===============================
Cricchetto sui messaggi di errore (SPEC 21.1, #77): un errore che arriva a una persona porta una CHIAVE dei file
delle lingue, non una frase. Tre controlli:
1. In cogs/ e core/ nessun `raise` di ValueError o di una sua sottoclasse (ImpostazioneNonValida, ErroreTesto, RegolaNonValida,
   ImportNonValido, ...; l'elenco si ricava dal codice) con una
   frase (tre lettere e uno spazio) come testo. `ESENTI_CLASSI` (classi intere) e `ESENTI_ERRORI` sono l'elenco COMPLETO di quelli che restano per scelta,
   ognuno con il motivo (errori di programmazione: nessuna persona li legge).
2. Ogni `ImpostazioneNonValida("chiave")` e `ErroreTesto("chiave")` usa una chiave che esiste nelle 10 lingue con gli
   stessi segnaposto (le chiavi composte `impval_ai_<campo>` si controllano per ogni campo).
3. Chi cattura un errore di `parse_duration` in cogs/ lo mostra con `testo_errore(errore, lingua)`, mai con `str(errore)`.
4. Nessun gestore di ValueError/ErroreTesto (cogs/ e core/) mostra l'errore con `str(errore)` o `{errore}`: si usa
   `testo_errore(errore, lingua)`. `ESENTI_GESTORI` e' l'elenco completo di chi lo fa per scelta.
Non aggiungere mai una riga a ESENTI_ERRORI o ESENTI_GESTORI per far passare il test: si converte l'errore.
Funzioni coperte: SPEC 21.1 (lingue), #77
"""

import ast
import json
import pathlib
import re

from core.ai_impostazioni import INTERVALLI
from core.i18n import LINGUE

RADICE = pathlib.Path(__file__).resolve().parent.parent
LETTERE = re.compile(r"[A-Za-zÀ-ÿ]{3,}")
SEGNO_DI_FRASE = re.compile(r"[\s:.,;!?]")  # una chiave dei file delle lingue non ha mai spazi o punteggiatura


def _nome(nodo: ast.AST) -> str:
    if isinstance(nodo, ast.Name):
        return nodo.id
    if isinstance(nodo, ast.Attribute):
        return nodo.attr
    return ""


def _classi_derivate(base: set[str]) -> set[str]:
    """I nomi delle classi di cogs/ e core/ che derivano (anche da lontano) da una delle classi `base`."""
    classi: list[ast.ClassDef] = []
    for cartella in ("cogs", "core"):
        for percorso in sorted((RADICE / cartella).rglob("*.py")):
            classi += [n for n in ast.walk(ast.parse(percorso.read_text(encoding="utf-8"))) if isinstance(n, ast.ClassDef)]
    trovate = set(base)
    cambiato = True
    while cambiato:
        cambiato = False
        for classe in classi:
            if classe.name not in trovate and any(_nome(b) in trovate for b in classe.bases):
                trovate.add(classe.name)
                cambiato = True
    return trovate


class _Frase:
    @staticmethod
    def search(testo: str):
        return LETTERE.search(testo) and SEGNO_DI_FRASE.search(testo)


FRASE = _Frase()

# Ogni sottoclasse di ValueError (anche indiretta) conta come ValueError: una frase scritta nel suo raise e' un errore.
ERRORI_DA_CONTROLLARE = _classi_derivate({"ValueError"})
# Le sottoclassi di ErroreTesto prendono una CHIAVE dei file delle lingue come primo argomento.
ERRORI_CON_CHIAVE = _classi_derivate({"ErroreTesto"})

# {(file, inizio del testo): motivo}. Errori di programmazione o di chi gestisce il bot: nessun utente li legge.
_REPO = "controllo difensivo del repository: i comandi validano prima (Range, scelte) e nessun gestore mostra il testo"
_PROGRAMMA = "errore di programmazione, di avvio o di chi gestisce il bot: nessun utente lo legge"
_DIFESA = "controllo difensivo: il comando valida prima (Range, scelte) o il chiamante mostra un suo testo con chiave; nessun gestore mostra questo"
# Classi intere che restano in italiano: {nome della classe: motivo}. Solo errori che legge il proprietario del bot.
ESENTI_CLASSI: dict[str, str] = {
    "PatchRifiutata": "aggiornamento a caldo (/owner): lo legge solo il proprietario del bot, che scrive in italiano (D7)",
}
ESENTI_ERRORI: dict[tuple[str, str], str] = {
    ("cogs/automod/_comune.py", 'azione extra sconosciuta: '): _PROGRAMMA,
    ("cogs/logging/log_config.py", 'unsupported kind: '): _PROGRAMMA,
    ("cogs/moderation/_shared.py", 'serve un server'): _PROGRAMMA,
    ("cogs/utility/config_history.py", 'unsupported constant: '): _PROGRAMMA,
    ("core/ai/ai_moderazione_immagini.py", 'risposta di moderazione illeggibile'): _DIFESA,
    ("core/log/allegati_sicuri.py", 'chiave dei link vuota'): _PROGRAMMA,
    ("core/log/allegati_sicuri.py", 'nome non valido'): _PROGRAMMA,
    ("core/giochi/animali_avanzati_logic.py", 'Giorni non validi.'): _DIFESA,
    ("core/giochi/animali_avanzati_logic.py", 'Luogo sconosciuto: '): _DIFESA,
    ("core/giochi/animali_logic.py", 'Luogo sconosciuto: '): _DIFESA,
    ("core/automod/automod_avviso.py", 'Il testo va fino a  caratteri.'): _PROGRAMMA,
    ("core/automod/automod_calore_logic.py", 'impostazioni del calore fuori dai limiti'): _PROGRAMMA,
    ("core/automod/automod_calore_opzioni.py", 'campi del calore sconosciuti: '): _PROGRAMMA,
    ("core/automod/automod_regole_pannello.py", 'una finestra di Discord ha al massimo 5 '): _PROGRAMMA,
    ("core/giochi/bingo_image.py", 'Cartella non valida.'): _DIFESA,
    ("core/giochi/bingo_image.py", 'Numero non valido.'): _DIFESA,
    ("core/ai/boss_image.py", 'Immagine del boss troppo grande.'): _DIFESA,
    ("core/base/bot_identita.py", 'Bot sconosciuto: '): _DIFESA,
    ("core/base/bot_identita.py", "I bot musicali non hanno un'identità sce"): _DIFESA,
    ("core/base/bot_supervisor.py", 'serve esattamente un bot critico'): _PROGRAMMA,
    ("core/base/bounded_cache.py", 'max_size deve essere un intero positivo.'): _PROGRAMMA,
    ("core/economia/coin_games_logic.py", 'Il numero deve stare tra 0 e 36.'): _DIFESA,
    ("core/economia/coin_games_logic.py", 'Lato sconosciuto: '): _DIFESA,
    ("core/economia/coin_games_logic.py", 'Scelta non valida per : '): _DIFESA,
    ("core/economia/coin_games_logic.py", 'Scelta sconosciuta: '): _DIFESA,
    ("core/economia/coin_games_logic.py", 'Scommessa sconosciuta: '): _DIFESA,
    ("core/economia/coin_games_logic.py", 'Tipo di scommessa sconosciuto: '): _DIFESA,
    ("core/giochi/combattimento_logic.py", 'Servono da 2 a 6 giocatori diversi.'): _DIFESA,
    ("core/giochi/combattimento_logic.py", 'Vincitore fuori dalla partita.'): _DIFESA,
    ("core/comandi/command_groups.py", "'/ ' esiste già, di un altro cog: scegli"): _PROGRAMMA,
    ("core/comandi/command_groups.py", "'/' esiste già nell'albero: scegli un al"): _PROGRAMMA,
    ("core/comandi/command_groups.py", "Nell'albero esiste già '/' e non è il gr"): _PROGRAMMA,
    ("core/utilita/conteggio_logic.py", 'fuori misura'): _DIFESA,
    ("core/ai/creature_logic.py", 'Specie sconosciuta.'): _DIFESA,
    ("core/base/data_registry.py", "Colonna d'ordine non valida."): _PROGRAMMA,
    ("core/app/desktop_eventi.py", 'tipo di avviso sconosciuto: '): _PROGRAMMA,
    ("core/economia/guild_clan_logic.py", 'channels_already_unlocked non può essere'): _PROGRAMMA,
    ("core/economia/guild_clan_logic.py", 'total_voice_ticks non può essere negativ'): _PROGRAMMA,
    ("core/immagini/immagini_quarantena.py", 'nome di quarantena non valido'): _PROGRAMMA,
    ("core/immagini/immagini_sandbox.py", 'nome di quarantena non valido'): _PROGRAMMA,
    ("core/immagini/immagini_sandbox.py", 'richiesta di pixel non valida'): _PROGRAMMA,
    ("core/immagini/immagini_sandbox.py", 'tipo di conversione non valido'): _PROGRAMMA,
    ("core/immagini/immagini_sandbox.py", 'uscita illeggibile'): _PROGRAMMA,
    ("core/immagini/immagini_sandbox.py", 'uscita incompleta'): _PROGRAMMA,
    ("core/utilita/invio_file.py", 'Il limite deve essere almeno 1 byte.'): _PROGRAMMA,
    ("core/utilita/inviti_export_logic.py", 'formato sconosciuto'): _DIFESA,
    ("core/economia/leveling_logic.py", 'Azione sugli XP sconosciuta: '): _DIFESA,
    ("core/economia/leveling_logic.py", 'Azione sulle monete sconosciuta: '): _DIFESA,
    ("core/comandi/lingue_controllo.py", 'Codice di lingua non valido:  (esempi: p'): _PROGRAMMA,
    ("core/comandi/lingue_controllo.py", 'La cartella locales/ esiste già.'): _PROGRAMMA,
    ("core/giochi/minigames_logic.py", 'Scelta non valida: '): _DIFESA,
    ("core/giochi/minigames_logic.py", 'Un dado deve avere almeno 2 facce.'): _DIFESA,
    ("core/moderazione/moderation_opzioni.py", 'Azione sconosciuta: '): _DIFESA,
    ("core/moderazione/moderation_opzioni.py", 'I giorni vanno da 0 a .'): _DIFESA,
    ("core/moderazione/moderation_opzioni.py", 'I giorni vanno da 0 a 7.'): _DIFESA,
    ("core/moderazione/moderation_opzioni.py", 'I secondi vanno da  a .'): _DIFESA,
    ("core/moderazione/moderation_opzioni.py", 'Il testo va fino a  caratteri.'): _DIFESA,
    ("core/moderazione/moderation_opzioni.py", 'La durata va da 1 minuto a 28 giorni.'): _DIFESA,
    ("core/moderazione/moderation_opzioni.py", 'La soglia va da 0 a .'): _DIFESA,
    ("core/moderazione/moderation_opzioni.py", 'Modo sconosciuto: .'): _DIFESA,
    ("core/moderazione/moderazione_vocale_logic.py", 'azione vocale sconosciuta: '): _PROGRAMMA,
    ("core/musica/music_fleet.py", 'Attesi almeno  bot worker, ricevuti .'): _PROGRAMMA,
    ("core/giochi/passi_logic.py", 'Piani oltre la cima.'): _DIFESA,
    ("core/giochi/passi_logic.py", 'Scelta impossibile: non può vincere.'): _DIFESA,
    ("core/giochi/passi_logic.py", 'Scelta sconosciuta: '): _DIFESA,
    ("core/ticket/ticket_log_logic.py", 'Azione sconosciuta: '): _DIFESA,  # il comando offre solo le scelte di AZIONI (Choice)
    ("core/abbonamenti/premium.py", "Il modulo '' è marcato come sempre-gratu"): _PROGRAMMA,
    ("core/abbonamenti/premium.py", "Modulo '' non registrato."): _PROGRAMMA,
    ("core/abbonamenti/premium.py", "Modulo premium '' già registrato con una"): _PROGRAMMA,
    ("core/abbonamenti/premium.py", "Modulo premium '': categoria  non valida"): _PROGRAMMA,
    ("core/abbonamenti/premium_code_service.py", 'giorni deve essere positivo'): _PROGRAMMA,
    ("core/abbonamenti/premium_pricing_logic.py", 'Tier premium non definito: .'): _PROGRAMMA,
    ("core/abbonamenti/premium_pricing_logic.py", 'member_count non può essere negativo.'): _PROGRAMMA,
    ("core/abbonamenti/premium_pricing_logic.py", 'step deve essere positivo.'): _PROGRAMMA,
    ("core/economia/progressi_service.py", "L'obiettivo va da  a ."): _DIFESA,
    ("core/repositories/ai_gioco_repo.py", 'Campi del boss non validi: '): _REPO,
    ("core/repositories/ai_repo.py", 'Campi AI non validi: '): _REPO,
    ("core/repositories/ai_riepilogo_repo.py", 'Campi del riepilogo non validi: '): _REPO,
    ("core/repositories/ai_voce_repo.py", 'Campi della voce non validi: '): _REPO,
    ("core/repositories/ai_voce_repo.py", 'Tono non valido.'): _REPO,
    ("core/repositories/alert_options_repo.py", 'Campi non validi: '): _REPO,
    ("core/repositories/animali_repo.py", 'Specie sconosciuta: '): _REPO,
    ("core/repositories/animali_repo.py", 'Tipo sconosciuto: '): _REPO,
    ("core/repositories/auto_repo.py", 'Foto vuota o troppo grande.'): _REPO,
    ("core/repositories/autoresponder_repo.py", 'Campi non modificabili: '): _REPO,
    ("core/repositories/backup_automatico_repo.py", 'ore o copie fuori dai limiti'): _REPO,
    ("core/repositories/battaglie_repo.py", 'Vincitore e perdente coincidono.'): _REPO,
    ("core/repositories/contenuti_repo.py", 'Importo o tetto non validi.'): _REPO,
    ("core/repositories/counting_game_repo.py", 'modo o filtro sconosciuto'): _REPO,
    ("core/repositories/creature_repo.py", 'Non ci si sfida da soli.'): _REPO,
    ("core/repositories/creature_repo.py", 'Posta non valida.'): _REPO,
    ("core/repositories/custom_command_repo.py", 'Campi non modificabili: '): _REPO,
    ("core/repositories/duelli_repo.py", 'Non ci si sfida da soli.'): _REPO,
    ("core/repositories/duelli_repo.py", 'Posta non valida.'): _REPO,
    ("core/repositories/economia_repo.py", 'Il ruolo ha più di  membri.'): _REPO,
    ("core/repositories/economia_repo.py", 'Importi non validi.'): _REPO,
    ("core/repositories/economia_repo.py", "L'importo deve essere positivo."): _REPO,
    ("core/repositories/economia_repo.py", 'Premio periodico non valido.'): _REPO,
    ("core/repositories/gif_preferenze_repo.py", 'Preferenze delle GIF non valide.'): _REPO,
    ("core/repositories/giveaway_repo.py", 'Opzioni sconosciute: '): _REPO,
    ("core/repositories/greetings_repo.py", 'Posto sconosciuto: '): _REPO,
    ("core/repositories/guild_chest_repo.py", "L'importo da depositare in cassa deve es"): _REPO,
    ("core/repositories/guild_chest_repo.py", "L'importo da spendere dalla cassa deve e"): _REPO,
    ("core/repositories/guild_chest_repo.py", 'Serve almeno un utente da pagare.'): _REPO,
    ("core/repositories/guild_clan_repo.py", 'Il costo del canale deve essere positivo'): _REPO,
    ("core/repositories/guild_clan_repo.py", "L'importo XP da aggiungere deve essere p"): _REPO,
    ("core/repositories/guild_clan_repo.py", "L'importo da trasferire deve essere posi"): _REPO,
    ("core/repositories/guild_clan_repo.py", "L'importo donato deve essere positivo."): _REPO,
    ("core/repositories/guild_clan_repo.py", 'Non si può trasferire una tesoreria vers'): _REPO,
    ("core/repositories/guild_clan_repo.py", 'count deve essere positivo.'): _REPO,
    ("core/repositories/inventario_repo.py", 'Monete non valide.'): _REPO,
    ("core/repositories/inventario_repo.py", 'Non si regala a se stessi.'): _REPO,
    ("core/repositories/inviti_extra_repo.py", 'bonus fuori misura'): _REPO,
    ("core/repositories/leveling_repo.py", 'Colonna non ammessa: '): _REPO,
    ("core/repositories/leveling_repo.py", 'Il colore deve essere nel formato #RRGGB'): _REPO,
    ("core/repositories/leveling_repo.py", 'Il velo va da 0 a 100.'): _REPO,
    ("core/repositories/leveling_repo.py", "L'importo da spendere deve essere positi"): _REPO,
    ("core/repositories/leveling_repo.py", "L'importo da trasferire deve essere posi"): _REPO,
    ("core/repositories/leveling_repo.py", "La tassa deve stare tra 0 e l'importo (e"): _REPO,
    ("core/repositories/leveling_repo.py", 'Non si trasferiscono monete a se stessi.'): _REPO,
    ("core/repositories/leveling_repo.py", 'Puntata, restituzione o attesa non valid'): _REPO,
    ("core/repositories/leveling_repo.py", 'Tema sconosciuto: '): _REPO,
    ("core/repositories/leveling_repo.py", 'Tipo di XP sconosciuto: '): _REPO,
    ("core/repositories/leveling_ruoli_classifica_repo.py", 'Fascia sconosciuta: '): _REPO,
    ("core/repositories/live_role_repo.py", 'Campi non validi: '): _REPO,
    ("core/repositories/log_eventi_repo.py", 'interruttore dei log sconosciuto'): _REPO,
    ("core/repositories/log_ignora_repo.py", 'genere non ammesso: '): _REPO,
    ("core/repositories/log_personalizza_repo.py", 'formato di data sconosciuto: '): _REPO,
    ("core/repositories/log_personalizza_repo.py", 'interruttore sconosciuto: '): _REPO,
    ("core/repositories/log_personalizza_repo.py", 'testo del formato troppo corto o troppo '): _REPO,
    ("core/repositories/lotteria_repo.py", 'Percentuale non valida.'): _REPO,
    ("core/repositories/lotteria_repo.py", 'Prezzo o quantità non validi.'): _REPO,
    ("core/repositories/mercato_repo.py", 'Importo non valido.'): _REPO,
    ("core/repositories/mercato_repo.py", 'Offerta non valida.'): _REPO,
    ("core/repositories/mercato_repo.py", 'Quantità, prezzo o durata non validi.'): _REPO,
    ("core/repositories/modmail_repo.py", 'Opzione ModMail sconosciuta: '): _REPO,
    ("core/repositories/mondo_repo.py", 'Coltura o posto non validi.'): _REPO,
    ("core/repositories/mondo_repo.py", 'Giorni non validi.'): _REPO,
    ("core/repositories/mondo_repo.py", 'Mobile sconosciuto.'): _REPO,
    ("core/repositories/mondo_repo.py", 'Ordine non valido.'): _REPO,
    ("core/repositories/mondo_repo.py", 'Titolo, lato o quantità non validi.'): _REPO,
    ("core/repositories/music_jukebox_repo.py", 'Il prezzo del jukebox deve essere positi'): _REPO,
    ("core/repositories/music_jukebox_repo.py", 'Il rimborso del jukebox deve essere posi'): _REPO,
    ("core/repositories/negozio_repo.py", 'Sconto o durata non validi.'): _REPO,
    ("core/repositories/pannello_limiti_repo.py", 'ambito non valido'): _REPO,
    ("core/repositories/partite_repo.py", 'Puntata o attesa non valide.'): _REPO,
    ("core/repositories/partite_repo.py", 'Puntata, attesa o giocatori non validi.'): _REPO,
    ("core/repositories/partite_repo.py", 'Restituzione negativa.'): _REPO,
    ("core/repositories/pesca_repo.py", 'Attrezzo sconosciuto.'): _REPO,
    ("core/repositories/potenziamenti_repo.py", 'Prezzo o premio non validi.'): _REPO,
    ("core/repositories/potenziamenti_repo.py", 'Tipo sconosciuto: '): _REPO,
    ("core/repositories/profile_repo.py", 'Tipo sconosciuto: '): _REPO,
    ("core/repositories/reputazione_repo.py", 'Campo non valido.'): _REPO,
    ("core/repositories/reputazione_repo.py", 'Movimento non valido.'): _REPO,
    ("core/repositories/rete_repo.py", 'impostazione non valida: '): _REPO,
    ("core/repositories/rischio_repo.py", 'Importo o durata non validi.'): _REPO,
    ("core/repositories/rischio_repo.py", 'Importo o pausa non validi.'): _REPO,
    ("core/repositories/rischio_repo.py", "L'importo deve essere positivo."): _REPO,
    ("core/repositories/rischio_repo.py", 'Non ci si deruba da soli.'): _REPO,
    ("core/repositories/role_menu_repo.py", 'Campi non modificabili: '): _REPO,
    ("core/repositories/sociale_repo.py", 'Non ci si blocca da soli.'): _REPO,
    ("core/repositories/sociale_repo.py", 'Serve una coppia di persone diverse.'): _REPO,
    ("core/repositories/suggestions_config_repo.py", 'campi non validi'): _REPO,
    ("core/repositories/tela_repo.py", 'Casella o colore non validi.'): _REPO,
    ("core/repositories/tela_repo.py", 'Costo fuori misura.'): _REPO,
    ("core/repositories/tela_repo.py", 'Pausa fuori misura.'): _REPO,
    ("core/repositories/ticket_log_repo.py", 'Azione sconosciuta: '): _REPO,
    ("core/repositories/ticket_repo.py", "Priorità non valida: ''. Valori ammessi:"): _REPO,
    ("core/repositories/ticket_repo.py", 'colonna non ammessa: '): _REPO,
    ("core/repositories/user_app_repo.py", 'Impostazione sconosciuta: '): _REPO,
    ("core/repositories/voto_repo.py", 'Campo non valido.'): _REPO,
    ("core/tornei/rischio_logic.py", 'Luogo sconosciuto: '): _DIFESA,
    ("core/tornei/rischio_logic.py", 'Tipo di meme sconosciuto: '): _DIFESA,
    ("core/ruoli/ruoli_immagini.py", "L'immagine resta troppo pesante anche ri"): _DIFESA,
    ("core/immagini/safe_image.py", 'insieme di formati non ammesso'): _PROGRAMMA,
    ("core/giochi/sala_logic.py", 'Nessun corridore.'): _DIFESA,
    ("core/giochi/sala_logic.py", 'Scommessa sconosciuta: '): _DIFESA,
    ("core/giochi/sala_logic.py", 'Servono da 2 a 10 giocatori.'): _DIFESA,
    ("core/giochi/sala_logic.py", 'Una lettera dalla A alla Z.'): _DIFESA,
    ("core/base/scheduler.py", "Handler già registrato per action_type='"): _PROGRAMMA,
    ("core/comandi/setup_wizard_logic.py", 'total_steps deve essere positivo.'): _PROGRAMMA,
    ("core/immagini/sfondi_pronti.py", 'Sfondo troppo pesante.'): _DIFESA,
    ("core/giochi/tela_image.py", 'Zona non valida.'): _DIFESA,
    ("core/pannello/web_panel_accesso.py", 'rotta doppia nella tabella del pannello:'): _PROGRAMMA,
    ("core/utilita/welcome_image.py", 'Lo sfondo resta troppo pesante anche ric'): _DIFESA,
    ("core/backup/whitelabel_bot.py", 'Azione del marchio sconosciuta.'): _DIFESA,
    ("core/backup/whitelabel_bot.py", 'Testo di stato troppo lungo.'): _DIFESA,
    ("core/web/wiki_statica.py", 'percorso di comando non valido: '): _PROGRAMMA,
}


def _testo_costante(nodo: ast.AST) -> str | None:
    """Il testo scritto nel codice: stringa, f-string (parti fisse) o somma di stringhe. None se non e' un testo."""
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
        return nodo.value
    if isinstance(nodo, ast.JoinedStr):
        return "".join(p.value for p in nodo.values if isinstance(p, ast.Constant) and isinstance(p.value, str))
    if isinstance(nodo, ast.BinOp) and isinstance(nodo.op, ast.Add):
        a, b = _testo_costante(nodo.left), _testo_costante(nodo.right)
        if a is not None or b is not None:
            return (a or "") + (b or "")
    return None


def _errori_sollevati():
    """[(file, riga, classe, testo, nodo del primo argomento)] per ogni `raise Classe(...)` in cogs/ e core/."""
    trovati = []
    for cartella in ("cogs", "core"):
        for percorso in sorted((RADICE / cartella).rglob("*.py")):
            albero = ast.parse(percorso.read_text(encoding="utf-8"))
            for nodo in ast.walk(albero):
                if not (isinstance(nodo, ast.Raise) and isinstance(nodo.exc, ast.Call) and nodo.exc.args):
                    continue
                classe = _nome(nodo.exc.func)
                if classe not in ERRORI_DA_CONTROLLARE:
                    continue
                primo = nodo.exc.args[0]
                trovati.append((str(percorso.relative_to(RADICE)), nodo.lineno, classe, _testo_costante(primo), primo))
    return trovati


def test_nessun_errore_con_una_frase_scritta_nel_codice():
    frasi = []
    for file, riga, classe, testo, _ in _errori_sollevati():
        if testo is None or not FRASE.search(testo) or classe in ESENTI_CLASSI:
            continue
        if any(f == file and testo.startswith(inizio) for (f, inizio) in ESENTI_ERRORI):
            continue
        frasi.append(f"{file}:{riga}: {classe}({testo[:50]!r})")
    assert frasi == [], "Errori con una frase nel codice: usa ErroreTesto/ImpostazioneNonValida con una chiave: " + "; ".join(frasi[:40])


def test_le_classi_esenti_esistono_ancora_e_hanno_un_motivo():
    for classe, motivo in ESENTI_CLASSI.items():
        assert motivo.strip(), classe
        assert classe in ERRORI_DA_CONTROLLARE, f"{classe} non e' piu' una sottoclasse di ValueError: toglila"


def test_gli_esenti_degli_errori_esistono_ancora():
    visti = {(file, testo) for file, _, _, testo, _ in _errori_sollevati() if testo}
    for (file, inizio), motivo in ESENTI_ERRORI.items():
        assert motivo.strip(), (file, inizio)
        assert any(f == file and t.startswith(inizio) for f, t in visti), f"{file}: {inizio!r} non serve piu', toglilo"


def _testi() -> dict[str, dict[str, str]]:
    return {l: json.loads((RADICE / "locales" / l / "testi.json").read_text(encoding="utf-8")) for l in LINGUE}


def test_gli_errori_con_chiave_usano_chiavi_vere_in_tutte_le_lingue():
    testi = _testi()
    chiavi = set()
    for file, riga, classe, testo, primo in _errori_sollevati():
        if classe not in ERRORI_CON_CHIAVE:
            continue
        if isinstance(primo, ast.Constant):
            chiavi.add((f"{file}:{riga}", testo))
        elif isinstance(primo, ast.JoinedStr) and (testo or "").startswith("impval_ai_"):
            chiavi.update((f"{file}:{riga}", f"impval_ai_{campo}") for campo in INTERVALLI)
    assert chiavi, "nessun errore con chiave trovato: lo scanner e' rotto"
    mancanti = [f"{dove}: {k}" for dove, k in chiavi for lingua in testi if k not in testi[lingua]]
    assert mancanti == [], "Chiavi senza testo in una lingua: " + "; ".join(sorted(set(mancanti))[:30])
    segnaposto = re.compile(r"\{[^{}]*\}")
    diversi = [k for _, k in chiavi if len({frozenset(segnaposto.findall(testi[l][k])) for l in testi}) != 1]
    assert diversi == [], "Segnaposto diversi tra le lingue: " + ", ".join(sorted(set(diversi)))


def test_chi_cattura_parse_duration_nei_cog_non_mostra_str_dell_errore():
    """Dopo `parse_duration` l'errore e' un ErroreDurata con la chiave: si traduce con testo_errore(errore, lingua)."""
    male = []
    for percorso in sorted((RADICE / "cogs").rglob("*.py")):
        albero = ast.parse(percorso.read_text(encoding="utf-8"))
        for prova in ast.walk(albero):
            if not isinstance(prova, ast.Try):
                continue
            chiama = any(
                isinstance(n, ast.Call) and _nome(n.func) == "parse_duration" for r in prova.body for n in ast.walk(r)
            )
            if not chiama:
                continue
            for gestore in prova.handlers:
                if not gestore.name:
                    continue
                for n in ast.walk(gestore):
                    usa_str = isinstance(n, ast.Call) and _nome(n.func) == "str" and any(
                        isinstance(a, ast.Name) and a.id == gestore.name for a in n.args
                    )
                    in_fstring = isinstance(n, ast.FormattedValue) and isinstance(n.value, ast.Name) and n.value.id == gestore.name
                    if usa_str or in_fstring:
                        male.append(f"{percorso.relative_to(RADICE)}:{n.lineno}")
    assert male == [], "str(errore) dopo parse_duration: usa testo_errore(errore, lingua): " + "; ".join(male)


# Gestori che usano l'errore senza `testo_errore`, per scelta: {(file, nome della funzione che li contiene): motivo}.
_CODICE = "il testo dell'errore e' un codice o una chiave dei file delle lingue, non una frase: lo traduce chi lo mostra"
ESENTI_GESTORI: dict[tuple[str, str], str] = {
    ("cogs/moderation/case_system.py", "motivo_aggiungi"): _CODICE + " (_motivo_non_valido)",
    ("cogs/moderation/case_system.py", "motivo_modifica"): _CODICE + " (_motivo_non_valido)",
    ("cogs/voice_temp/voice_temp.py", "voicetemp_opzioni"): _CODICE + " (testo_per)",
    ("core/base/bot_identita.py", "applica_identita"): _CODICE + " (idn_*)",
    ("core/comandi/procedura_guidata.py", "_conferma_premuto"): "i callback di conferma sollevano ValueError con un testo gia' tradotto con t(lingua)",
}
# ValueError e ogni sottoclasse di ErroreTesto (RegolaNonValida, ImportNonValido, ...). Le altre sottoclassi di ValueError portano
# una chiave nel testo (`t(str(errore), lingua)`) e il controllo 1 vieta di scriverci una frase.
CLASSI_GESTITE = ({"ValueError"} | ERRORI_CON_CHIAVE) - set(ESENTI_CLASSI)
USI_AMMESSI = {"testo_errore", "isinstance", "type", "getattr"}  # e i log (logger.*) e `raise ... from errore`


def _padri(albero: ast.AST) -> dict[ast.AST, ast.AST]:
    return {figlio: padre for padre in ast.walk(albero) for figlio in ast.iter_child_nodes(padre)}


def _funzione_di(nodo: ast.AST, padri: dict) -> str:
    while nodo in padri:
        nodo = padri[nodo]
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return nodo.name
    return ""


def test_nessun_gestore_mostra_l_errore_senza_testo_errore():
    male = []
    for cartella in ("cogs", "core"):
        for percorso in sorted((RADICE / cartella).rglob("*.py")):
            albero = ast.parse(percorso.read_text(encoding="utf-8"))
            padri = _padri(albero)
            file = str(percorso.relative_to(RADICE))
            for gestore in ast.walk(albero):
                if not (isinstance(gestore, ast.ExceptHandler) and gestore.name):
                    continue
                tipi = gestore.type.elts if isinstance(gestore.type, ast.Tuple) else [gestore.type]
                if not any(_nome(t) in CLASSI_GESTITE for t in tipi if t is not None):
                    continue
                funzione = _funzione_di(gestore, padri)
                if (file, funzione) in ESENTI_GESTORI:
                    continue
                for uso in ast.walk(gestore):
                    if not (isinstance(uso, ast.Name) and uso.id == gestore.name and isinstance(uso.ctx, ast.Load)):
                        continue
                    chiamata = padri.get(uso)
                    if isinstance(chiamata, ast.Attribute):  # errore.chiave, errore.valori: lo legge chi lo rilancia
                        continue
                    if isinstance(chiamata, ast.Call) and _nome(chiamata.func) in USI_AMMESSI:
                        continue
                    if isinstance(chiamata, ast.Call) and _nome(getattr(chiamata.func, "value", chiamata.func)) in {"logger", "logging"}:
                        continue
                    nodo = uso
                    for _ in range(4):  # `raise X(...) from errore`, `logger.warning(..., errore)`
                        nodo = padri.get(nodo, nodo)
                        if isinstance(nodo, ast.Raise) and nodo.cause is uso:
                            break
                    else:
                        male.append(f"{file}:{uso.lineno} ({funzione})")
                        continue
    assert male == [], "Errore mostrato senza testo_errore(errore, lingua): " + "; ".join(male[:40])


def test_gli_esenti_dei_gestori_esistono_ancora():
    funzioni = set()
    for cartella in ("cogs", "core"):
        for percorso in sorted((RADICE / cartella).rglob("*.py")):
            albero = ast.parse(percorso.read_text(encoding="utf-8"))
            for n in ast.walk(albero):
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    funzioni.add((str(percorso.relative_to(RADICE)), n.name))
    for (file, funzione), motivo in ESENTI_GESTORI.items():
        assert motivo.strip() and (file, funzione) in funzioni, f"{file}:{funzione} non esiste piu': toglilo"
