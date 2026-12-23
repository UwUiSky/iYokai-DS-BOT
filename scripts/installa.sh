#!/usr/bin/env bash
# installa.sh
# ===========
# Installa tutto ciò che serve a iYokai su un server Debian o Ubuntu (x86_64 o arm64), in un comando (AU, D161, #108):
# pacchetti di sistema, Python (quello del sistema, dalla 3.12 alla 3.14), PostgreSQL con utente e database, ffmpeg, Docker per Lavalink, utente di sistema,
# cartelle, file .env (con i segreti che sono solo nostri già generati), ambiente Python, servizio e Lavalink.
# Uso: sudo scripts/installa.sh [--prova] [--senza-domande] [--senza-servizio] [--senza-lavalink] [--ospita-ffmpeg]
#   --prova           mostra cosa farebbe, senza cambiare niente;
#   --senza-domande   non chiede nulla: token, MAIN_GUILD_ID e OWNER_ID restano da compilare nel .env (li elenca alla fine);
#   --senza-servizio  non installa il servizio di sistema; --senza-lavalink  salta Docker e Lavalink;
#   --ospita-ffmpeg   (facoltativo) scarica una volta ffmpeg di iYokai Desktop e il suo sorgente in data/rilasci/ffmpeg/ (AG, D163).
# Si può rilanciare quante volte si vuole: ciò che c'è già non si rifà e un .env esistente non si sovrascrive mai
# (si aggiungono solo le variabili nuove che mancano). Nessun segreto sullo schermo né nei log.

set -euo pipefail

PROVA=0; DOMANDE=1; SERVIZIO=1; LAVALINK=1; OSPITA_FFMPEG=0
for arg in "$@"; do
    case "$arg" in
        --prova) PROVA=1 ;;
        --senza-domande) DOMANDE=0 ;;
        --senza-servizio) SERVIZIO=0 ;;
        --senza-lavalink) LAVALINK=0 ;;
        --ospita-ffmpeg) OSPITA_FFMPEG=1 ;;
        *) printf '[installa] ERRORE: opzione sconosciuta: %s\n' "$arg" >&2; exit 1 ;;
    esac
done

CARTELLA=$(cd "$(dirname "$0")/.." && pwd)
UTENTE=iyokai
UTENTE_DB=iyokai
NOME_DB=iyokai_bot
PYTHON=""  # lo sceglie passo_python
FATTI=(); DA_FARE=()

# shellcheck source=permessi.sh
. "$CARTELLA/scripts/permessi.sh"

info()    { printf '[installa] %s\n' "$1"; }
errore()  { printf '[installa] ERRORE: %s\n' "$1" >&2; exit 1; }
avviso()  { printf '[installa] AVVISO: %s\n' "$1" >&2; }
esegui()  { if (( PROVA )); then info "(prova) $*"; else "$@"; fi; }
fatto()   { FATTI+=("$1"); }
da_fare() { DA_FARE+=("$1"); }

# 0. Controlli di base
[[ -r /etc/os-release ]] || errore "non riconosco il sistema (manca /etc/os-release)."
# shellcheck disable=SC1091
. /etc/os-release
case "${ID:-}${ID_LIKE:-}" in
    *debian*|*ubuntu*) ;;
    *) errore "serve Debian o Ubuntu (trovato: ${PRETTY_NAME:-sconosciuto})." ;;
esac
case "$(uname -m)" in
    x86_64|aarch64|arm64) ;;
    *) errore "architettura non supportata: $(uname -m) (servono x86_64 o arm64)." ;;
esac
(( PROVA )) || [[ $EUID -eq 0 ]] || errore "lancia lo script come amministratore (sudo)."
[[ -f "$CARTELLA/.env.example" && -f "$CARTELLA/requirements.lock" ]] || errore "$CARTELLA non sembra la cartella del bot."
info "Cartella del bot: $CARTELLA"

PASSI=(pacchetti python utente cartelle env database ambiente_python ospita_ffmpeg servizio lavalink)
passo_pacchetti() {
    info "Passo 1: pacchetti di sistema"
    export DEBIAN_FRONTEND=noninteractive
    esegui apt-get update -qq
    # build-essential, libffi, libssl: per compilare i pacchetti Python senza ruota pronta (arm64); libopus0: voce di Discord.
    esegui apt-get install -y -qq ca-certificates curl openssl unzip build-essential pkg-config libffi-dev libssl-dev \
        libopus0 ffmpeg postgresql postgresql-contrib
    fatto "pacchetti di sistema (ffmpeg, PostgreSQL, strumenti per compilare)"
}

# Il primo Python adatto (dalla 3.12 alla 3.14, D226), prima quello del sistema: lo aggiorna apt insieme al resto.
trova_python() {
    local nome
    for nome in python3 python3.14 python3.13 python3.12; do
        if "$nome" -c 'import sys, venv, ensurepip; sys.exit(not (3, 12) <= sys.version_info[:2] <= (3, 14))' >/dev/null 2>&1; then
            printf '%s' "$nome"
            return 0
        fi
    done
    return 1
}

passo_python() {
    info "Passo 2: Python (dalla 3.12 alla 3.14)"
    esegui apt-get install -y -qq python3 python3-venv python3-dev
    if ! PYTHON=$(trova_python); then
        if (( PROVA )); then
            PYTHON=python3
        elif [[ "${ID:-}" == "ubuntu" ]]; then
            info "Il Python di ${PRETTY_NAME:-questo sistema} non va bene: aggiungo il repository deadsnakes con la 3.13."
            esegui apt-get install -y -qq software-properties-common
            esegui add-apt-repository -y ppa:deadsnakes/ppa
            esegui apt-get update -qq
            esegui apt-get install -y -qq python3.13 python3.13-venv python3.13-dev
            PYTHON=$(trova_python) || errore "non riesco a installare Python 3.13."
        else
            errore "il Python di ${PRETTY_NAME:-questo sistema} non va bene: serve dalla 3.12 alla 3.14 (Debian 13, Ubuntu 24.04 o più nuovi)."
        fi
    fi
    fatto "Python con venv ($PYTHON)"
}

passo_utente() {
    info "Passo 3: utente di sistema"
    if id "$UTENTE" >/dev/null 2>&1; then
        info "L'utente $UTENTE c'è già."
    else
        esegui useradd --system --home-dir "$CARTELLA" --shell /usr/sbin/nologin "$UTENTE"
    fi
    fatto "utente di sistema $UTENTE (senza shell e senza password)"
}

passo_cartelle() {
    info "Passo 4: cartelle"
    esegui mkdir -p "$CARTELLA/logs" "$CARTELLA/data"
    esegui chown -R "$UTENTE:$UTENTE" "$CARTELLA/logs" "$CARTELLA/data"
    esegui install -d -m 755 /var/lib/iyokai
    esegui install -d -o "$UTENTE" -g "$UTENTE" -m 750 /var/lib/iyokai/allegati
    esegui blocca_codice "$CARTELLA" "$UTENTE"
    fatto "cartelle logs/ e data/ (le altre le crea il bot all'avvio); il codice è di root"
}

passo_env() {
    info "Passo 5: file .env"
    local env="$CARTELLA/.env" py=python3
    if (( PROVA )); then
        if [[ -f "$env" ]]; then info "(prova) aggiungerei solo le variabili nuove che mancano nel .env"; else info "(prova) creerei .env da .env.example con i segreti già generati (permessi 600)"; fi
        fatto "file .env (creato o completato, mai sovrascritto)"
        return
    fi
    if [[ ! -f "$env" && $DOMANDE -eq 1 && -t 0 ]]; then
        local v nome
        info "Servono 7 token (docs/guide/02-account-e-chiavi.md). Mentre li incolli non si vedono."
        for nome in YOKAI_BOT_TOKEN YOKAI_CREATOR_TOKEN MUSIC_TOKEN_{1..5}; do
            read -r -s -p "$nome (invio per lasciarlo vuoto): " v; echo
            [[ -n "$v" ]] && export "IYOKAI_IN_$nome=$v"
        done
        read -r -p "ID del tuo account Discord (OWNER_ID, invio per saltare): " v
        [[ "$v" =~ ^[0-9]+$ ]] && export IYOKAI_IN_OWNER_ID="$v"
        read -r -p "ID del server principale (MAIN_GUILD_ID, invio per saltare): " v
        [[ "$v" =~ ^[0-9]+$ ]] && export IYOKAI_IN_MAIN_GUILD_ID="$v"
    fi
    "$py" "$CARTELLA/scripts/prepara_env.py" prepara --env "$env" --esempio "$CARTELLA/.env.example"
    chown "$UTENTE:$UTENTE" "$env"; chmod 600 "$env"
    unset IYOKAI_IN_YOKAI_BOT_TOKEN IYOKAI_IN_YOKAI_CREATOR_TOKEN IYOKAI_IN_MUSIC_TOKEN_{1..5} IYOKAI_IN_OWNER_ID IYOKAI_IN_MAIN_GUILD_ID
    fatto "file .env (creato o completato, mai sovrascritto, permessi 600)"
    local m
    m=$("$py" "$CARTELLA/scripts/prepara_env.py" mancanti --env "$env" | paste -sd, -)
    [[ -n "$m" ]] && da_fare "compila nel .env: ${m//,/, }"
    return 0
}

passo_database() {
    info "Passo 6: database PostgreSQL"
    if (( PROVA )); then
        info "(prova) creerei l'utente $UTENTE_DB e il database $NOME_DB con la password scritta nel .env"
        fatto "utente e database PostgreSQL ($UTENTE_DB / $NOME_DB)"
        return
    fi
    systemctl enable --now postgresql >/dev/null 2>&1 || true
    local password
    if ! password=$(python3 "$CARTELLA/scripts/prepara_env.py" db-password --env "$CARTELLA/.env"); then
        da_fare "DATABASE_URL nel .env ha ancora la password segnaposto: imposta la password dell'utente $UTENTE_DB e crea il database $NOME_DB (deploy/postgres/README.md)"
        return 0
    fi
    # La password passa da stdin a psql: non finisce mai tra gli argomenti dei comandi.
    sudo -u postgres psql -v ON_ERROR_STOP=1 -q -d postgres >/dev/null <<SQL
DO \$\$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '$UTENTE_DB') THEN CREATE ROLE $UTENTE_DB LOGIN; END IF;
END \$\$;
ALTER ROLE $UTENTE_DB WITH PASSWORD '${password//\'/\'\'}';
SQL
    if [[ "$(sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='$NOME_DB'")" != 1 ]]; then
        sudo -u postgres createdb -O "$UTENTE_DB" "$NOME_DB"
    fi
    # Vuoto: la domenica il bot ci ripristina la copia della notte per provarla, poi lo svuota (D234).
    if [[ "$(sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='${NOME_DB}_prova_copia'")" != 1 ]]; then
        sudo -u postgres createdb -O "$UTENTE_DB" "${NOME_DB}_prova_copia"
    fi
    password=""
    fatto "utente e database PostgreSQL ($UTENTE_DB / $NOME_DB), password solo nel .env"
}

passo_ambiente_python() {
    stessa_versione() { [[ "$("$1" -I -V 2>/dev/null | cut -d. -f1,2)" == "$("$2" -I -V 2>/dev/null | cut -d. -f1,2)" ]]; }
    info "Passo 7: ambiente Python e requisiti"
    # A2: root non esegue MAI codice scrivibile da altri. Un .venv non di root (installazioni di prima) si rifà.
    if [[ -e "$CARTELLA/.venv" || -L "$CARTELLA/.venv" ]] && ! venv_fidato "$CARTELLA/.venv"; then
        avviso "il .venv non è solo di root: lo rifaccio da capo."
        esegui rm -rf "$CARTELLA/.venv"
    fi
    # Dopo un cambio di versione di Python il vecchio .venv non funziona più: si rifà.
    if [[ -e "$CARTELLA/.venv" ]] && ! stessa_versione "$CARTELLA/.venv/bin/python" "$PYTHON"; then
        info "Python è cambiato: rifaccio il .venv."
        esegui rm -rf "$CARTELLA/.venv"
    fi
    esegui "$PYTHON" -m venv "$CARTELLA/.venv"
    # -I: niente moduli presi dalla cartella da cui lanci lo script.
    esegui "$CARTELLA/.venv/bin/python" -I -m pip install --quiet --upgrade pip
    esegui "$CARTELLA/.venv/bin/python" -I -m pip install --quiet -r "$CARTELLA/requirements.lock"
    if (( ! PROVA )); then
        # Stessa impronta di avvia.sh: il prossimo avvio non reinstalla i requisiti.
        cksum "$CARTELLA/requirements.lock" | cut -d' ' -f1 | tr -d '\n' > "$CARTELLA/.venv/.requisiti"
    fi
    fatto "ambiente Python (.venv, di root) con requirements.lock"
}

passo_ospita_ffmpeg() {
    if (( ! OSPITA_FFMPEG )); then da_fare "(facoltativo) ospitare ffmpeg di iYokai Desktop: python3 scripts/ospita_ffmpeg.py"; return 0; fi
    info "Passo 7b: ffmpeg di iYokai Desktop ospitato sul server (build fissata, SHA-256 controllato, con il sorgente)"
    esegui sudo -u "$UTENTE" "$CARTELLA/.venv/bin/python" "$CARTELLA/scripts/ospita_ffmpeg.py"
    fatto "ffmpeg e il suo sorgente in data/rilasci/ffmpeg/"
}

passo_servizio() {
    if (( ! SERVIZIO )); then da_fare "installa il servizio di sistema: sudo scripts/installa_servizio.sh"; return 0; fi
    info "Passo 8: servizio di sistema"
    if (( ! PROVA )) && [[ -n "$(python3 "$CARTELLA/scripts/prepara_env.py" mancanti --env "$CARTELLA/.env")" ]]; then
        avviso "un token, OWNER_ID o MAIN_GUILD_ID mancano: il servizio non parte ora. Compila il .env, poi: sudo scripts/installa_servizio.sh"
        da_fare "dopo aver compilato il .env: sudo scripts/installa_servizio.sh"
        return 0
    fi
    if (( PROVA )); then
        info "(prova) lancerei scripts/installa_servizio.sh"
    else
        "$CARTELLA/scripts/installa_servizio.sh"
    fi
    fatto "servizio di sistema iyokai-bot (acceso e abilitato)"
}

passo_lavalink() {
    if (( ! LAVALINK )); then da_fare "Lavalink (musica): installa Docker e lancia ./avvia.sh"; return 0; fi
    info "Passo 9: Docker e Lavalink"
    if ! command -v docker >/dev/null 2>&1; then
        esegui apt-get install -y -qq docker.io
        esegui apt-get install -y -qq docker-compose-v2 || esegui apt-get install -y -qq docker-compose-plugin || esegui apt-get install -y -qq docker-compose
    fi
    esegui systemctl enable --now docker
    if (( PROVA )); then
        info "(prova) accenderei Lavalink con deploy/lavalink (docker compose up -d), password dal .env"
    else
        local pw
        pw=$(grep -E '^LAVALINK_PASSWORD=' "$CARTELLA/.env" | tail -n 1 | cut -d= -f2- || true)
        if [[ -z "$pw" || "$pw" == "CAMBIAMI" ]]; then
            avviso "LAVALINK_PASSWORD manca nel .env: salto Lavalink."
            da_fare "imposta LAVALINK_PASSWORD nel .env e rilancia questo script"
            return 0
        fi
        if ! (cd "$CARTELLA/deploy/lavalink" && LAVALINK_PASSWORD="$pw" docker compose up -d >/dev/null); then
            avviso "docker compose di Lavalink non è partito (guarda deploy/lavalink/README.md). Il bot parte lo stesso, senza musica."
            da_fare "Lavalink non è partito: vedi deploy/lavalink/README.md"
            return 0
        fi
    fi
    fatto "Docker e Lavalink (musica)"
}

for passo in "${PASSI[@]}"; do "passo_$passo"; done

printf '\n[installa] ===== Riepilogo =====\n'
printf '[installa] Fatto:\n'
for voce in "${FATTI[@]}"; do printf '  - %s\n' "$voce"; done
printf '[installa] Resta a te (solo ciò che hai tu):\n'
if (( PROVA )); then
    printf '  - (in prova non si sa) token, OWNER_ID e MAIN_GUILD_ID: li chiede lo script, o li compili nel .env\n'
elif (( ${#DA_FARE[@]} )); then
    for voce in "${DA_FARE[@]}"; do printf '  - %s\n' "$voce"; done
else
    printf '  - niente: il bot è installato e acceso.\n'
fi
printf '  - le chiavi dei servizi esterni che vuoi usare (Twitch, YouTube, ...): vedi .env.example\n'
(( PROVA )) && printf '[installa] (era una prova: non è stato cambiato niente)\n'
exit 0
