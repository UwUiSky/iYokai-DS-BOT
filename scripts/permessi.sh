# permessi.sh
# ===========
# Chi può scrivere cosa nella cartella del bot (B13, A2). Si include con `source` da installa.sh e installa_servizio.sh
# (girano come amministratore). Il codice e .venv restano di root: un bot bucato non lascia niente che riparta
# all'avvio successivo né che l'amministratore esegua al prossimo lancio. Il bot scrive solo in logs/ e data/.

# Vero se in .venv è tutto di root e nessun altro può scriverci: solo allora root può eseguirlo.
venv_fidato() {
    [[ -z "$(find "$1" \( ! -user root -o \( ! -type l -perm /022 \) \) -print -quit)" ]]
}

# blocca_codice CARTELLA UTENTE: tutto di root tranne logs/, data/ e .env (.venv si controlla a parte).
blocca_codice() {
    local cartella=$1 utente=$2
    chown root:root "$cartella"
    chmod go-w "$cartella"
    find "$cartella" -mindepth 1 -maxdepth 1 ! -name logs ! -name data ! -name .env ! -name .venv \
        -exec chown -R root:root {} + -exec chmod -R go-w {} +
    # le chiavi dei fornitori AI: le legge il bot, nessun altro
    if [[ -f "$cartella/config/ai_fornitori.env" ]]; then
        chown "root:$utente" "$cartella/config/ai_fornitori.env"
        chmod 640 "$cartella/config/ai_fornitori.env"
    fi
}
