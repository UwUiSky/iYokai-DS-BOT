# 4. Il pannello web

Serve per: gestire il bot dal browser, collegare iYokai Desktop e Android, la verifica dalla pagina web, il ripristino degli utenti.

## 4.1 Le chiavi di accesso

1. <https://discord.com/developers/applications> → apri il bot **principale** → **OAuth2**.
2. Copia **Client ID**. Premi **Reset Secret** e copia **Client Secret**.
3. In **Redirects** aggiungi (con il tuo indirizzo al posto dell'esempio):
   - `https://pannello.tuosito.it/callback`
   - `https://pannello.tuosito.it/oauth/callback`, solo se vuoi far rientrare gli utenti dopo un ripristino

   Sul PC di prova: `http://localhost:8422/callback`.
4. **Save Changes**.

## 4.2 Il `.env`

```ini
OAUTH2_CLIENT_ID=...
OAUTH2_CLIENT_SECRET=...
WEB_PANEL_PUBLIC_URL=https://pannello.tuosito.it
OAUTH2_REDIRECT_URI=https://pannello.tuosito.it/oauth/callback
```

`WEB_PANEL_SECRET_KEY` l'ha già creata l'installatore. Se è vuota:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Sul PC di prova `WEB_PANEL_PUBLIC_URL=http://localhost:8422`. Riavvia il bot e apri quell'indirizzo: hai finito.

## 4.3 Un indirizzo vero, con https

Serve un dominio (qualsiasi negozio di domini). Nel suo pannello DNS crea un record **A**: nome `pannello`, valore l'indirizzo IP del server.

Sul server:

```bash
sudo apt install -y nginx certbot python3-certbot-nginx
sudo ufw allow 80/tcp && sudo ufw allow 443/tcp
sudo nano /etc/nginx/sites-available/iyokai
```

Incolla, cambiando il nome:

```nginx
limit_conn_zone $binary_remote_addr zone=iyokai_conn:10m;

server {
    listen 80;
    server_name pannello.tuosito.it;

    client_header_timeout 15s;
    client_body_timeout   30s;
    send_timeout          30s;
    keepalive_timeout     30s;
    client_max_body_size  110m;   # le clip di iYokai Desktop
    limit_conn iyokai_conn 30;

    location = /oauth/callback {
        proxy_pass http://127.0.0.1:8420;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
    }

    location / {
        proxy_pass http://127.0.0.1:8422;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;   # non $proxy_add_x_forwarded_for
    }
}
```

Accendi il sito e il certificato gratuito:

```bash
sudo ln -s /etc/nginx/sites-available/iyokai /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d pannello.tuosito.it
sudo systemctl restart iyokai-bot
```

`X-Forwarded-For $remote_addr` è importante: così il bot vede l'indirizzo vero di chi visita e nessuno lo può falsificare.

Con HAProxy: `http-request set-header X-Forwarded-For %[src]`.

## 4.4 Controllare

- Il log dice che il pannello è acceso: `journalctl -u iyokai-bot -e`.
- `https://pannello.tuosito.it` mostra la pagina di accesso.
- Dopo l'accesso vedi i tuoi server.

## Le altre porte

Si aprono solo se usi quel servizio, sempre dietro nginx.

| Porta | Cosa | Percorso da mandare lì |
|---|---|---|
| 8420 | rientro degli utenti | `/oauth/callback` |
| 8421 | webhook in arrivo per gli avvisi | l'indirizzo in `ALERTS_WEBHOOK_PUBLIC_BASE_URL` |
| 8423 | Patreon | `/patreon/` |
| 8425 | voto su siti di elenchi | `/voto` |
| 8424 | controllo di salute | **mai** su Internet |
