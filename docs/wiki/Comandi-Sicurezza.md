<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Commands-Security.md)

# Comandi: Sicurezza e verifica

63 comandi. Come si configura, passo per passo: [Sicurezza e verifica](Sicurezza.md).

## [/admin-sicurezza](Gruppo-admin-sicurezza.md)

La sicurezza in generale: quanto è protetto il server, la scala delle punizioni, il panico, la trappola per gli spammer e le reti di ban tra server. Le due difese principali hanno un gruppo loro: [anti-raid](Gruppo-admin-sicurezza-antiraid.md) e [anti-nuke](Gruppo-admin-sicurezza-antinuke.md).

| Sottocategoria | Comandi |
|---|---|
| [Controllo generale](Gruppo-admin-sicurezza.md#controllo-generale) | [score](Gruppo-admin-sicurezza.md#admin-sicurezza-score), [heatmap](Gruppo-admin-sicurezza.md#admin-sicurezza-heatmap), [alt elenco](Gruppo-admin-sicurezza.md#admin-sicurezza-alt-elenco) |
| [Scala delle punizioni (escalation)](Gruppo-admin-sicurezza.md#scala-delle-punizioni-escalation) | [escalation enable](Gruppo-admin-sicurezza.md#admin-sicurezza-escalation-enable), [escalation set-step](Gruppo-admin-sicurezza.md#admin-sicurezza-escalation-set-step), [escalation remove-step](Gruppo-admin-sicurezza.md#admin-sicurezza-escalation-remove-step), [escalation status](Gruppo-admin-sicurezza.md#admin-sicurezza-escalation-status), [escalation set-reset-days](Gruppo-admin-sicurezza.md#admin-sicurezza-escalation-set-reset-days), [escalation reset](Gruppo-admin-sicurezza.md#admin-sicurezza-escalation-reset), [escalation disable](Gruppo-admin-sicurezza.md#admin-sicurezza-escalation-disable) |
| [Panico](Gruppo-admin-sicurezza.md#panico) | [panico attiva](Gruppo-admin-sicurezza.md#admin-sicurezza-panico-attiva), [panico togli](Gruppo-admin-sicurezza.md#admin-sicurezza-panico-togli), [panico stato](Gruppo-admin-sicurezza.md#admin-sicurezza-panico-stato), [panico configura](Gruppo-admin-sicurezza.md#admin-sicurezza-panico-configura) |
| [Trappola per spammer](Gruppo-admin-sicurezza.md#trappola-per-spammer) | [spamtrap](Gruppo-admin-sicurezza.md#admin-sicurezza-spamtrap) |
| [Ban globali della trappola](Gruppo-admin-sicurezza.md#ban-globali-della-trappola) | [globalban enable](Gruppo-admin-sicurezza.md#admin-sicurezza-globalban-enable), [globalban status](Gruppo-admin-sicurezza.md#admin-sicurezza-globalban-status), [globalban controlla](Gruppo-admin-sicurezza.md#admin-sicurezza-globalban-controlla), [globalban disable](Gruppo-admin-sicurezza.md#admin-sicurezza-globalban-disable) |
| [Rete di protezione](Gruppo-admin-sicurezza.md#rete-di-protezione) | [rete impostazioni](Gruppo-admin-sicurezza.md#admin-sicurezza-rete-impostazioni), [rete ban](Gruppo-admin-sicurezza.md#admin-sicurezza-rete-ban), [rete timeout-togli](Gruppo-admin-sicurezza.md#admin-sicurezza-rete-timeout-togli) |

## [/admin-sicurezza-antiraid](Gruppo-admin-sicurezza-antiraid.md)

Ferma le ondate di account falsi che entrano tutti insieme. Appena acceso funziona già con valori sensati; il resto serve ad adattarlo al tuo server.

| Sottocategoria | Comandi |
|---|---|
| [Accendere e controllare](Gruppo-admin-sicurezza-antiraid.md#accendere-e-controllare) | [enable](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-enable), [status](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-status), [alert-channel](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-alert-channel), [ping-ruoli](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-ping-ruoli) |
| [Quando è un raid](Gruppo-admin-sicurezza-antiraid.md#quando-è-un-raid) | [join-rate](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-join-rate), [account-age](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-account-age), [avatar-check](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-avatar-check), [username-check](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-username-check), [segnali](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-segnali) |
| [Cosa fare durante un raid](Gruppo-admin-sicurezza-antiraid.md#cosa-fare-durante-un-raid) | [lockdown-action](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-lockdown-action), [livello](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-livello) |
| [Filtri all'ingresso](Gruppo-admin-sicurezza-antiraid.md#filtri-allingresso) | [filtro-ingresso](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-filtro-ingresso), [nomi-vietati](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-nomi-vietati) |
| [Dopo il raid](Gruppo-admin-sicurezza-antiraid.md#dopo-il-raid) | [elenco](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-elenco), [rilascia](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-rilascia), [quarantine-hold](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-quarantine-hold), [segnala](Gruppo-admin-sicurezza-antiraid.md#admin-sicurezza-antiraid-segnala) |

## [/admin-sicurezza-antinuke](Gruppo-admin-sicurezza-antinuke.md)

Ferma chi distrugge il server **da dentro**: un admin impazzito, un account rubato, un bot malevolo. Conta le azioni pericolose di ognuno e, oltre la soglia, gli toglie il potere. Il ruolo del bot deve stare **in cima**, altrimenti non può fermare chi gli sta sopra.

| Sottocategoria | Comandi |
|---|---|
| [Accendere e controllare](Gruppo-admin-sicurezza-antinuke.md#accendere-e-controllare) | [enable](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-enable), [status](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-status), [canale-allarmi](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-canale-allarmi) |
| [Soglie e punizione](Gruppo-admin-sicurezza-antinuke.md#soglie-e-punizione) | [limits](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-limits), [punish-action](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-punish-action), [recovery](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-recovery), [guardie](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-guardie) |
| [Persone e bot fidati](Gruppo-admin-sicurezza-antinuke.md#persone-e-bot-fidati) | [trusted-add](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-trusted-add), [trusted-list](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-trusted-list), [trusted-remove](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-trusted-remove) |
| [Dopo un attacco](Gruppo-admin-sicurezza-antinuke.md#dopo-un-attacco) | [casi](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-casi), [rilascia](Gruppo-admin-sicurezza-antinuke.md#admin-sicurezza-antinuke-rilascia) |

## [/admin-sicurezza-verifica](Gruppo-admin-sicurezza-verifica.md)

Chi entra deve dimostrare di essere una persona prima di vedere il server. Si prepara una volta: un ruolo «verificato», un canale visibile a tutti, `setup` e poi `panel`.

| Sottocategoria | Comandi |
|---|---|
| [Preparare la verifica](Gruppo-admin-sicurezza-verifica.md#preparare-la-verifica) | [setup](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-setup), [panel](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-panel), [opzioni](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-opzioni), [tempi](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-tempi) |
| [Aiutare una persona](Gruppo-admin-sicurezza-verifica.md#aiutare-una-persona) | [manuale](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-manuale), [invia](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-invia), [tentativi](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-tentativi) |
| [Chi passa sempre e chi mai](Gruppo-admin-sicurezza-verifica.md#chi-passa-sempre-e-chi-mai) | [whitelist-add](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-whitelist-add), [whitelist-remove](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-whitelist-remove), [blacklist-add](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-blacklist-add), [blacklist-remove](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-blacklist-remove) |
| [Numeri](Gruppo-admin-sicurezza-verifica.md#numeri) | [statistiche](Gruppo-admin-sicurezza-verifica.md#admin-sicurezza-verifica-statistiche) |
