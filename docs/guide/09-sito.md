# 9. Il sito

Sta in un altro repository: [iYokai-Site](https://github.com/UwUiSky/iYokai-Site). Dentro ci sono **due siti**:

| Cartella | Cos'è |
|---|---|
| la principale | il sito di oggi |
| `iyokai-next/site` | quello nuovo, in costruzione |

## 9.1 Cosa serve

**Node.js 22** o più nuovo, da <https://nodejs.org> (versione LTS). Controlla: `node -v`.

```bash
git clone https://github.com/UwUiSky/iYokai-Site.git
cd iYokai-Site
```

## 9.2 Il sito di oggi

```bash
npm ci               # scarica le librerie
npm run dev          # lo apre dal vivo: si aggiorna mentre modifichi
npm run build        # lo compila nella cartella dist/
npm run preview      # mostra quello compilato
```

L'indirizzo da aprire lo stampa il comando, di solito `http://localhost:5173`.

## 9.3 Il sito nuovo

```bash
cd iyokai-next/site
npm ci
npm run dev
npm run lint         # controlla il codice
npm run build        # compila in iyokai-next/site/dist/
```

L'avviso «Some chunks are larger than…» non è un errore: la parte 3D è pesante.

## 9.4 Metterlo online

Il risultato è una cartella di file fermi, `dist/`: va su qualsiasi spazio web. Sul server del bot, con nginx:

```bash
sudo mkdir -p /var/www/iyokai
sudo cp -r dist/. /var/www/iyokai/
```

```nginx
server {
    listen 80;
    server_name tuosito.it www.tuosito.it;
    root /var/www/iyokai;
    location / { try_files $uri $uri/ /index.html; }
}
```

Poi `sudo nginx -t && sudo systemctl reload nginx` e `sudo certbot --nginx -d tuosito.it -d www.tuosito.it`.

Il repository ha anche un suo server e una configurazione Docker (cartelle `server/` e `deploy/`): servono alle pagine operative del sito, non ancora collaudate. Per ora il pannello vero è quello del bot.

## 9.5 La wiki sul sito

- Rimandare a GitHub: basta un link.
- Averla nel sito: `python3 scripts/genera_wiki.py`, nel repository **del bot**, scrive i comandi come pagine web pronte. Il pannello le mostra già su `/wiki`.
