"""
tests/test_cricchetto_frasi_nel_codice.py
=========================================
Cricchetto sulle lingue (SPEC 21.1, #77): nessun testo per gli utenti scritto nel codice. Ogni frase passa
da `locales/<lingua>/testi.json` (funzioni `t`, `testo_per`, `testo_guild`).
Cerca nei cog e in core le frasi passate a: send/edit/followup, embed (titolo, descrizione, campi, footer),
bottoni, menu a tendina, campi di testo e finestre.
I nomi delle scelte dei comandi (`app_commands.Choice(name=)`) e delle opzioni NON si cercano qui:
li traduce il traduttore dei comandi con `locales/*/comandi.json` (blocco D3).
KNOWN_FRASI e' l'elenco dei file ancora fuori regola con il numero di frasi: puo' solo scendere.
Quando sistemi un file togli la riga (o abbassa il numero); non aggiungerne mai per far passare il test.
"""

from tests.support.frasi_nel_codice import RADICE, trova_in_file, trova_tutte

# File fuori regola per scelta, con il motivo. I comandi `/owner` sono solo per il proprietario del bot
# (una persona sola, di lingua italiana): restano in italiano, come dice tests/test_i18n_cog_core.py.
ESENTI_FILE = {
    "cogs/utility/owner_premium.py": "comandi solo per il proprietario del bot (italiano)",
}

# File ancora da sistemare: {file: numero di frasi}. Deve solo scendere, fino a restare vuoto.
KNOWN_FRASI = {
    "cogs/automod/automod.py": 14,
    "cogs/automod/escalation.py": 9,
    "cogs/automod/parole_odio.py": 5,
    "cogs/logging/message_logs.py": 19,
    "cogs/moderation/actions.py": 14,
    "cogs/moderation/ban_appeal.py": 8,
    "cogs/moderation/case_system.py": 8,
    "cogs/moderation/channel_control.py": 2,
    "cogs/moderation/clear.py": 4,
    "cogs/moderation/opzioni.py": 24,
    "cogs/moderation/rischio_staff.py": 2,
    "cogs/moderation/shadowban.py": 4,
    "cogs/moderation/softban_mute.py": 10,
    "cogs/security/alt_detection.py": 3,
    "cogs/security/anti_nuke.py": 5,
    "cogs/security/anti_raid.py": 14,
    "cogs/security/global_ban.py": 1,
    "cogs/security/security_score.py": 5,
    "cogs/security/spam_trap.py": 26,
    "cogs/security/verify.py": 9,
    "core/automod_azioni.py": 5,
    "core/automod_odio_azioni.py": 9,
    "core/blacklist_tree.py": 1,
    "core/economia_sospensioni_view.py": 5,
    "core/security_access.py": 1,
}


def test_nessuna_frase_nuova_scritta_nel_codice():
    trovate = trova_tutte()
    nuove = []
    for file, frasi in trovate.items():
        if file in ESENTI_FILE:
            continue
        ammesse = KNOWN_FRASI.get(file, 0)
        if len(frasi) > ammesse:
            nuove += [f.breve() for f in frasi]
    assert nuove == [], "Frasi scritte nel codice: spostale in locales/<lingua>/testi.json (10 lingue): " + "; ".join(nuove[:40])


def test_l_elenco_dei_file_da_sistemare_scende_con_il_lavoro():
    trovate = trova_tutte()
    da_abbassare = []
    for file, ammesse in KNOWN_FRASI.items():
        ora = len(trovate.get(file, []))
        if ora < ammesse:
            da_abbassare.append(f"{file}: ora {ora}, nell'elenco {ammesse}")
    assert da_abbassare == [], "Abbassa o togli dall'elenco KNOWN_FRASI: " + "; ".join(da_abbassare)


def test_gli_esenti_esistono_ancora():
    for file in ESENTI_FILE:
        assert (RADICE / file).is_file(), file
    assert trova_in_file(RADICE / "tests/support/frasi_nel_codice.py") == []
