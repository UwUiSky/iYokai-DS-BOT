"""
tests/test_panel_copertura.py
=============================
Cricchetto della copertura del pannello (D16, #91): ogni impostazione che un comando scrive deve poter essere cambiata anche dal
pannello web, passando dallo STESSO punto unico. Il documento `revisione/02-piano/PANNELLO_COPERTURA.md` elenca ciò che c'è e ciò che manca.
Due controlli:
  1. le chiavi di `SETTINGS_SCHEMA` (le impostazioni dei server): sono in una scheda di modulo del pannello, o le scrive un punto
     unico usato da una pagina propria, o stanno in `KNOWN_SENZA_PANNELLO_CHIAVI`;
  2. le funzioni `modulo.imposta_*` del codice di `core/` chiamate dai comandi: le chiama una rotta del pannello (anche tramite il ponte),
     o scrivono solo chiavi già coperte, o stanno in `KNOWN_SENZA_PANNELLO_FUNZIONI`.
Un nome che ora ha il pannello si TOGLIE dall'insieme (il test lo chiede); non se ne aggiungono per far passare il test.
"""

import ast
import pathlib
import re

import tests.conftest  # noqa: F401  (le variabili d'ambiente prima degli import del progetto)

RADICE = pathlib.Path(__file__).resolve().parent.parent
DOCUMENTO = RADICE / "revisione" / "02-piano" / "PANNELLO_COPERTURA.md"

# Chiavi che il pannello cambia con una pagina propria, non con una scheda di modulo: chiave -> funzione del punto unico che la scrive.
CHIAVI_DI_UNA_PAGINA_PROPRIA = {
    "admin_role_id": "imposta_ruolo",
    "mod_role_id": "imposta_ruolo",
    "modban_role_id": "imposta_ruolo",
    "inviti_eta_minima_giorni": "imposta_opzioni",
    "inviti_rientri_finti": "imposta_opzioni",
    "inviti_link_role_id": "imposta_opzioni",
    "risposte_effimere": "imposta_risposte",
    "risposte_cancella_secondi": "imposta_risposte",
    "risposte_canale_bot": "imposta_risposte",
    "risposte_canale_bot_comandi": "imposta_risposte",
    "colore_successo": "imposta_risposte",
    "colore_errore": "imposta_risposte",
    "ticket_category_id": "imposta_configurazione",
    "ticket_roblox": "imposta_configurazione",
    "ticket_support_role_ids": "aggiungi_ruolo_supporto",
    "backup_restore_mode": "imposta_modo",
    "mod_dm_spenti": "imposta_dm",
    "verify_extra_role_ids": "imposta_ruoli_extra",
    "verify_sospesa_fino": "imposta_sospensione",
    "spam_trap_staff_role_ids": "modifica_ruoli_staff",
    "spam_trap_canali_extra": "imposta_canali_extra",
    "policy_comandi_off": "modifica_elenco",
    "policy_canali_ok": "modifica_elenco",
    "policy_canali_no": "modifica_elenco",
    "policy_ignora_ruoli": "modifica_elenco",
    "policy_ignora_utenti": "modifica_elenco",
    "policy_ruoli_richiesti": "modifica_ruolo_richiesto",
    "automod_emergenza": "imposta_config",
    "automod_parole_proprie": "aggiungi_voce",
    "automod_parole_lecite": "aggiungi_voce",
    "mod_aspetto_casi": "imposta_aspetto",
    "backup_auto_invite_on_join": "imposta_modo",
}
# Valori di stato scritti dal bot, non scelti da chi gestisce il server.
CHIAVI_INTERNE = frozenset({"logging_soundboard_watermark"})

# Funzioni che cambiano le scelte di UNA persona (il suo dispositivo, i suoi promemoria, il suo assistente): non sono del server e il pannello
# del server non le tocca. Ognuna ha già il suo posto: i comandi personali o l'app. Elenco esplicito, non cricchetto.
ESCLUSE_PERSONALI = frozenset({
    "auto_repo.imposta_foto", "contenuti_repo.imposta_righe",  # la foto della propria auto e le righe del proprio profilo
    "desktop_repo.imposta_ambiti", "desktop_repo.imposta_menzioni", "desktop_repo.imposta_parole", "desktop_repo.imposta_token",
    "voto_repo.imposta_auto", "gif_privacy_repo.imposta_blocca_tutti", "progressi_repo.imposta_promemoria", "progressi_service.imposta_promemoria",
    "ai_repo.imposta_assistente", "ai_repo.imposta_stile_consentito",
})
# Funzioni che salvano un riferimento o un passaggio di stato scritto dal bot o dallo staff su una cosa precisa, non una scelta del server.
ESCLUSE_DI_STATO = frozenset({
    "eventi_repo.imposta_messaggio", "eventi_repo.imposta_evento_discord", "sondaggi_repo.imposta_messaggio", "sondaggi_nativi_repo.imposta_messaggio",
    "reputazione_repo.imposta_punti", "iyokai_ac_servizio.imposta_stato",
    # Copie in memoria di una scelta già scritta dal punto unico, e un riempimento automatico dei dettagli di un brano: non sono impostazioni.
    "music_paese_logic.imposta_paese_globale", "music_sources.imposta_override", "music_settings_logic.imposta_parole_globali",
    "music_cartella_repo.imposta_dettagli",
    # Riferimenti a un thread o a un messaggio creati dal bot per un ticket o una proposta: stato, non scelte.
    "ticket_repo.imposta_note_thread", "ticket_standard_repo.imposta_messaggio",
    # Libreria globale e decisioni del proprietario: approvare o rifiutare una parola o un'immagine della libreria condivisa da tutti i server non è una scelta di un server.
    "odio_libreria_repo.imposta_stato", "immagini_trappola_service.imposta_stato",
    # Un'azione dello staff su una persona (blocco di un utente sulla tela), non una scelta del server.
    "tela_repo.imposta_blocco",
    # L'immagine di un menu dei ruoli arriva da un file: serve scaricarlo, controllarlo (tipo, peso, contenuti) e ricodificarlo come fa il comando. Il pannello non ha
    # ancora un caricamento di file con questi controlli: resta al comando `/admin-ruoli-menu immagine` finché non c'è (si toglie da qui quando nasce).
    "ruoli_extra_repo.imposta_immagine_menu",
})

KNOWN_SENZA_PANNELLO_CHIAVI = frozenset({
})
# Chiavi dismesse: restano nello schema (i vecchi valori salvati si leggono ancora) ma non vanno nel pannello. Elenco esplicito, non cricchetto.
ESCLUSE_DISMESSE = {"verify_condividi_nome": "D143: gli altri server non si nominano più"}
# Funzioni `imposta_*` senza rotta, che scrivono solo chiavi già nelle schede: funzione -> una di quelle chiavi.
FUNZIONI_CHE_SCRIVONO_CHIAVI_COPERTE = {
    "account_rubato_opzioni.imposta_minuti": "account_rubato_minuti_uguali",
    "log_webhook.imposta_a_nome_utente": "log_webhook_utente",
    "moderation_opzioni.imposta_giorni_ban": "mod_ban_giorni_messaggi",
    "moderation_opzioni.imposta_durata_timeout": "mod_timeout_predefinito",
    "moderation_opzioni.imposta_casi_esterni": "mod_casi_esterni",
    "moderation_opzioni.imposta_avviso_warn": "mod_avviso_warn_soglia",
    "moderation_opzioni.imposta_avviso_rientro": "mod_avviso_rientro",
    "moderation_opzioni.imposta_scadenza_automod": "mod_scadenza_automod_giorni",
    "moderation_opzioni.imposta_motivo_obbligatorio": "mod_motivo_obbligatorio",
    "moderation_opzioni.imposta_anonimo": "mod_anonimo",
    "moderation_opzioni.imposta_utente_vede_casi": "mod_utente_vede_casi",
    "moderation_opzioni.imposta_conferma": "mod_conferma",
    "moderation_opzioni.imposta_dm_testo": "mod_dm_testo_warn",
    "odio_opzioni.imposta_blocco": "odio_blocco_attivo",
    "odio_opzioni.imposta_richiami": "odio_richiami_soglia",
    "progressi_service.imposta_attivo": "progressi_attivi",
    "progressi_service.imposta_obiettivo_server": "progressi_obiettivo_server",
}
# Funzioni `imposta_*` di un repository il cui nome è uguale a quello di altre (così il nome da solo non basta): il punto unico che le chiama.
COPERTE_DA_UNA_FUNZIONE_DEL_PANNELLO = {
    "custom_command_repo.imposta_gruppo": "imposta_gruppo_tag",
    "ai_servizio.imposta_scelte_owner": "applica_scelte_ai",
    "music_owner_repo.imposta_fonte": "applica_musica_owner",
    "ruoli_extra_repo.imposta_gruppo": "imposta_gruppo_menu",
    "ruoli_extra_repo.imposta_colori": "imposta_colori_menu",
    "ticket_form_repo.imposta_aspetto": "imposta_aspetto_pannello",
    "ticket_form_repo.imposta_voto": "imposta_voto_pannello",
    "ticket_opzioni_repo.imposta_regola": "imposta_regola_accesso",
    "modmail_repo.imposta_categoria": "imposta_modmail",
    "lockdown_repo.imposta_gruppo": "imposta_gruppo_blocco",
    "sondaggi_repo.imposta_peso": "imposta_peso_sondaggio",
    "saved_embed_repo.imposta_colore": "imposta_colore_embed",
    "fun_impostazioni_repo.imposta_carte": "imposta_pacchetti_carte",
    "telefono_repo.imposta_canale": "imposta_canale_telefono",
    "mondo_repo.imposta_eventi": "imposta_eventi_casuali",
    "messaggi_auto_repo.imposta_citazioni": "imposta_messaggi_automatici",
    "web_repo.imposta_accorcia": "imposta_messaggi_automatici",
    "autorisposte_globali_repo.imposta_spente": "imposta_risposte_globali",
    "ai_voce_repo.imposta_evento": "imposta_evento_voce",
    "automod_regole_service.imposta_azioni_filtro": "imposta_azioni_del_filtro",
    "alert_gestione_repo.imposta_modello": "imposta_testo_avviso",
    "nsfw_servizio.imposta_attivo": "imposta_istanza_nsfw",
    "inviti_extra_repo.imposta_etichetta": "imposta_etichetta_invito",
    "iyokai_ac_servizio.imposta_documento": "imposta_documento",
    "negozio_repo.imposta_rotazione": "imposta_rotazione_negozio",
    "negozio_repo.imposta_a_rotazione": "imposta_oggetto_a_rotazione",
    "shop_repo.imposta_azione": "imposta_azione_oggetto",
    "ai_ticket_repo.imposta_prima_risposta": "imposta_ai_pannello",
    "ai_ticket_repo.imposta_riassunto": "imposta_ai_pannello",
}

KNOWN_SENZA_PANNELLO_FUNZIONI = frozenset({
})


def _identificatori(sorgente: str) -> set[str]:
    return {n.id for n in ast.walk(ast.parse(sorgente)) if isinstance(n, ast.Name)} | {
        n.attr for n in ast.walk(ast.parse(sorgente)) if isinstance(n, ast.Attribute)
    }


def _nomi_raggiunti_dal_pannello() -> set[str]:
    """Ogni nome usato dalle rotte `web_panel_*`, più quelli usati dalle funzioni del ponte che le rotte chiamano (a cascata)."""
    nomi: set[str] = set()
    for p in (RADICE / "core").glob("web_panel*.py"):
        nomi |= _identificatori(p.read_text(encoding="utf-8"))
    ponte = ast.parse((RADICE / "core" / "panel_bridge.py").read_text(encoding="utf-8"))
    corpi = {f.name: _identificatori(ast.unparse(f)) for f in ponte.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
    cambiato = True
    while cambiato:
        cambiato = False
        for nome, usati in corpi.items():
            if nome in nomi and not usati <= nomi:
                nomi |= usati
                cambiato = True
    return nomi


def _funzioni_imposta_dei_comandi() -> set[str]:
    """
    `modulo.imposta_*`: funzioni pubbliche di `core/` (fuori da pannello e ponte) che un file dei comandi nomina insieme al suo modulo
    (così due funzioni con lo stesso nome in moduli diversi non si confondono).
    """
    comandi = [p.read_text(encoding="utf-8") for p in (RADICE / "cogs").rglob("*.py")]
    trovate = set()
    for p in (RADICE / "core").rglob("*.py"):
        if p.name.startswith("web_panel") or p.name == "panel_bridge.py":
            continue
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if not (isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("imposta_")):
                continue
            if any(re.search(r"\b" + p.stem + r"\b", c) and re.search(r"\b" + n.name + r"\b", c) for c in comandi):
                trovate.add(f"{p.stem}.{n.name}")
    return trovate


def _chiavi_delle_schede() -> set[str]:
    from core.config_impostazioni import SCHEDE

    return {c.chiave for campi in SCHEDE.values() for c in campi}


def test_ogni_chiave_dei_server_ha_il_pannello_o_sta_nel_cricchetto():
    from cogs.utility.config_history import CHIAVI_SOLO_PROPRIETARIO, SETTINGS_SCHEMA

    pannello = _nomi_raggiunti_dal_pannello()
    senza = {
        k for k in SETTINGS_SCHEMA
        if k not in _chiavi_delle_schede() and k not in CHIAVI_SOLO_PROPRIETARIO and k not in CHIAVI_INTERNE and k not in ESCLUSE_DISMESSE
        and not (k in CHIAVI_DI_UNA_PAGINA_PROPRIA and CHIAVI_DI_UNA_PAGINA_PROPRIA[k] in pannello)
    }
    assert senza == KNOWN_SENZA_PANNELLO_CHIAVI, (
        f"Chiavi senza pannello non elencate: {sorted(senza - KNOWN_SENZA_PANNELLO_CHIAVI)}. "
        f"Chiavi che ora hanno il pannello (toglile dal cricchetto): {sorted(KNOWN_SENZA_PANNELLO_CHIAVI - senza)}"
    )


def test_ogni_funzione_imposta_dei_comandi_ha_la_rotta_o_sta_nel_cricchetto():
    pannello = _nomi_raggiunti_dal_pannello()
    chiavi = _chiavi_delle_schede()
    senza = {
        f for f in _funzioni_imposta_dei_comandi()
        if f.split(".")[1] not in pannello and COPERTE_DA_UNA_FUNZIONE_DEL_PANNELLO.get(f) not in pannello and FUNZIONI_CHE_SCRIVONO_CHIAVI_COPERTE.get(f) not in chiavi
        and f not in ESCLUSE_PERSONALI and f not in ESCLUSE_DI_STATO
    }
    assert senza == KNOWN_SENZA_PANNELLO_FUNZIONI, (
        f"Funzioni senza pannello non elencate: {sorted(senza - KNOWN_SENZA_PANNELLO_FUNZIONI)}. "
        f"Funzioni che ora hanno il pannello (toglile dal cricchetto): {sorted(KNOWN_SENZA_PANNELLO_FUNZIONI - senza)}"
    )


def test_le_chiavi_dichiarate_coperte_esistono():
    from cogs.utility.config_history import SETTINGS_SCHEMA

    for chiave in (*CHIAVI_DI_UNA_PAGINA_PROPRIA, *CHIAVI_INTERNE, *FUNZIONI_CHE_SCRIVONO_CHIAVI_COPERTE.values()):
        assert chiave in SETTINGS_SCHEMA, chiave
    assert not set(CHIAVI_DI_UNA_PAGINA_PROPRIA) & _chiavi_delle_schede()
    pannello = _nomi_raggiunti_dal_pannello()
    assert not {f for f in FUNZIONI_CHE_SCRIVONO_CHIAVI_COPERTE if f.split(".")[1] in pannello}  # se ha la rotta non serve la scorciatoia
    assert set(FUNZIONI_CHE_SCRIVONO_CHIAVI_COPERTE) <= _funzioni_imposta_dei_comandi()


def test_ogni_applica_del_ponte_ha_una_rotta():
    """Una funzione `applica_*` del ponte che nessuna rotta chiama è un'impostazione che il pannello non sa ancora cambiare."""
    ponte = ast.parse((RADICE / "core" / "panel_bridge.py").read_text(encoding="utf-8"))
    nomi_rotte: set[str] = set()
    for p in (RADICE / "core").glob("web_panel*.py"):
        nomi_rotte |= _identificatori(p.read_text(encoding="utf-8"))
    applica = {f.name for f in ponte.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith("applica_")}
    assert applica and not (applica - nomi_rotte), sorted(applica - nomi_rotte)


def test_le_funzioni_escluse_esistono_e_non_sono_nel_cricchetto():
    candidate = _funzioni_imposta_dei_comandi()
    assert ESCLUSE_PERSONALI <= candidate and ESCLUSE_DI_STATO <= candidate
    assert not (ESCLUSE_PERSONALI | ESCLUSE_DI_STATO) & KNOWN_SENZA_PANNELLO_FUNZIONI


def test_il_documento_di_copertura_elenca_ogni_nome_del_cricchetto():
    testo = DOCUMENTO.read_text(encoding="utf-8")
    for nome in sorted(KNOWN_SENZA_PANNELLO_CHIAVI | KNOWN_SENZA_PANNELLO_FUNZIONI):
        assert f"`{nome}`" in testo, nome
