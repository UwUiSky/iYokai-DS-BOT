<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Commands-AutoMod.md)

# Comandi: AutoMod

46 comandi. Come si configura, passo per passo: [AutoMod](AutoMod.md).

## [/admin-automod](Gruppo-admin-automod.md)

Il controllo automatico dei messaggi: parole vietate, insulti, immagini sospette, punteggi e registro di ciò che è successo. I filtri uno per uno (spam, maiuscole, link…) sono in [`/admin-automod-filtri`](Gruppo-admin-automod-filtri.md).

| Sottocategoria | Comandi |
|---|---|
| [Situazione](Gruppo-admin-automod.md#situazione) | [status](Gruppo-admin-automod.md#admin-automod-status), [log-channel](Gruppo-admin-automod.md#admin-automod-log-channel), [avviso](Gruppo-admin-automod.md#admin-automod-avviso), [mute-duration](Gruppo-admin-automod.md#admin-automod-mute-duration), [sync](Gruppo-admin-automod.md#admin-automod-sync) |
| [Parole vietate](Gruppo-admin-automod.md#parole-vietate) | [parole add](Gruppo-admin-automod.md#admin-automod-parole-add), [parole remove](Gruppo-admin-automod.md#admin-automod-parole-remove), [parole list](Gruppo-admin-automod.md#admin-automod-parole-list) |
| [Insulti d'odio](Gruppo-admin-automod.md#insulti-dodio) | [odio stato](Gruppo-admin-automod.md#admin-automod-odio-stato), [odio base](Gruppo-admin-automod.md#admin-automod-odio-base), [odio parola](Gruppo-admin-automod.md#admin-automod-odio-parola), [odio prova](Gruppo-admin-automod.md#admin-automod-odio-prova), [odio blocco](Gruppo-admin-automod.md#admin-automod-odio-blocco), [odio richiami](Gruppo-admin-automod.md#admin-automod-odio-richiami), [odio nomi](Gruppo-admin-automod.md#admin-automod-odio-nomi) |
| [Regole su misura](Gruppo-admin-automod.md#regole-su-misura) | [regole](Gruppo-admin-automod.md#admin-automod-regole), [liste](Gruppo-admin-automod.md#admin-automod-liste), [gruppo](Gruppo-admin-automod.md#admin-automod-gruppo), [calore](Gruppo-admin-automod.md#admin-automod-calore) |
| [Immagini e account rubati](Gruppo-admin-automod.md#immagini-e-account-rubati) | [immagini](Gruppo-admin-automod.md#admin-automod-immagini) |
| [Chi è escluso](Gruppo-admin-automod.md#chi-è-escluso) | [esenzioni role-add](Gruppo-admin-automod.md#admin-automod-esenzioni-role-add), [esenzioni role-remove](Gruppo-admin-automod.md#admin-automod-esenzioni-role-remove), [esenzioni channel-add](Gruppo-admin-automod.md#admin-automod-esenzioni-channel-add), [esenzioni channel-remove](Gruppo-admin-automod.md#admin-automod-esenzioni-channel-remove) |
| [Pulizia programmata](Gruppo-admin-automod.md#pulizia-programmata) | [pulizia](Gruppo-admin-automod.md#admin-automod-pulizia) |
| [Registro](Gruppo-admin-automod.md#registro) | [violazioni](Gruppo-admin-automod.md#admin-automod-violazioni), [riepilogo](Gruppo-admin-automod.md#admin-automod-riepilogo), [violazione-togli](Gruppo-admin-automod.md#admin-automod-violazione-togli), [azzera](Gruppo-admin-automod.md#admin-automod-azzera) |

## [/admin-automod-filtri](Gruppo-admin-automod-filtri.md)

I filtri pronti, uno per uno. Si accendono con la soglia di base e poi si regolano guardando il log. Consiglio: accendine due o tre per volta, con la sola azione «cancella», e aggiungi le punizioni dopo qualche giorno.

| Sottocategoria | Comandi |
|---|---|
| [Cosa succede quando un filtro scatta](Gruppo-admin-automod-filtri.md#cosa-succede-quando-un-filtro-scatta) | [actions-set](Gruppo-admin-automod-filtri.md#admin-automod-filtri-actions-set) |
| [Spam](Gruppo-admin-automod-filtri.md#spam) | [anti-spam-messages](Gruppo-admin-automod-filtri.md#admin-automod-filtri-anti-spam-messages), [anti-spam-emoji](Gruppo-admin-automod-filtri.md#admin-automod-filtri-anti-spam-emoji), [anti-spam-sticker](Gruppo-admin-automod-filtri.md#admin-automod-filtri-anti-spam-sticker), [anti-attachment](Gruppo-admin-automod-filtri.md#admin-automod-filtri-anti-attachment), [anti-mention](Gruppo-admin-automod-filtri.md#admin-automod-filtri-anti-mention), [messaggi](Gruppo-admin-automod-filtri.md#admin-automod-filtri-messaggi) |
| [Forma del testo](Gruppo-admin-automod-filtri.md#forma-del-testo) | [anti-caps](Gruppo-admin-automod-filtri.md#admin-automod-filtri-anti-caps), [anti-zalgo](Gruppo-admin-automod-filtri.md#admin-automod-filtri-anti-zalgo), [forma-testo](Gruppo-admin-automod-filtri.md#admin-automod-filtri-forma-testo) |
| [Link e inviti](Gruppo-admin-automod-filtri.md#link-e-inviti) | [invites](Gruppo-admin-automod-filtri.md#admin-automod-filtri-invites), [phishing](Gruppo-admin-automod-filtri.md#admin-automod-filtri-phishing), [anti-link-mode](Gruppo-admin-automod-filtri.md#admin-automod-filtri-anti-link-mode), [anti-link-domain](Gruppo-admin-automod-filtri.md#admin-automod-filtri-anti-link-domain) |
| [File e canali speciali](Gruppo-admin-automod-filtri.md#file-e-canali-speciali) | [contenuto](Gruppo-admin-automod-filtri.md#admin-automod-filtri-contenuto), [canale-media](Gruppo-admin-automod-filtri.md#admin-automod-filtri-canale-media) |
| [Emergenza](Gruppo-admin-automod-filtri.md#emergenza) | [emergenza](Gruppo-admin-automod-filtri.md#admin-automod-filtri-emergenza) |
