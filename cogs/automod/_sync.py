"""
cogs/automod/_sync.py
=====================
Porta la configurazione salvata nelle regole AutoMod di Discord (la decisione è in core/automod/automod_sync.py). Ogni comando
che cambia una parola la chiama subito.
Funzioni coperte: SPEC §6.1, §6.2 (AMD-013, 026, 027)
"""

from __future__ import annotations

import discord

from cogs.automod._comune import RULE_NAME_BADWORDS, RULE_NAME_INVITES
from core.automod_native_logic import (
    INVITE_REGEX_PATTERNS, MAX_CODICI_INVITO, codici_ammessi, codici_da_voci, voci_per_codici,
)
from core.automod_sync import (
    MAX_KEYWORD_LENGTH, MAX_KEYWORD_RULES, DesiredRule, ExistingRule, SyncAction, SyncActionType, compute_sync_plan,
)
from core.i18n import t
from core.motivi_salvati import motivo_registro
from core.repositories.automod_repo import automod_repo


# Pattern regex per riconoscere inviti Discord in ogni loro forma
# comune. Discord AutoMod applica i regex ai messaggi in arrivo.
def _build_desired_rules(
    custom_badwords: tuple[str, ...],
    block_invites: bool,
    last_synced_badwords: tuple[str, ...],
    last_synced_invite_regex: tuple[str, ...],
    inviti_ammessi: tuple[str, ...] = (),
    last_synced_invite_allow: tuple[str, ...] = (),
) -> list[DesiredRule]:
    """
    Costruisce le regole desiderate SEMPRE, anche quando il
    contenuto è vuoto (es. l'admin ha rimosso l'ultima parola): il
    merge a tre vie in core/automod/automod_sync.py deve comunque poter
    valutare se restano parole "dell'admin" da preservare o se la
    regola va eliminata — vedi compute_sync_plan().
    """
    return [
        DesiredRule(
            name=RULE_NAME_BADWORDS,
            keywords=custom_badwords,
            previously_synced_keywords=last_synced_badwords,
        ),
        DesiredRule(
            name=RULE_NAME_INVITES,
            regex_patterns=INVITE_REGEX_PATTERNS if block_invites else (),
            previously_synced_regex=last_synced_invite_regex,
            allow_list=voci_per_codici(inviti_ammessi) if block_invites else (),
            previously_synced_allow=last_synced_invite_allow,
        ),
    ]


# I testi di avviso della sincronizzazione stanno nei file delle lingue: `amsync_troncato` e `amsync_troppe_regole`.


def _regola_esistente(rule: discord.AutoModRule) -> ExistingRule:
    return ExistingRule(
        name=rule.name,
        keywords=tuple(rule.trigger.keyword_filter or ()),
        regex_patterns=tuple(rule.trigger.regex_patterns or ()),
        allow_list=tuple(rule.trigger.allow_list or ()),
    )


def _trigger_completo(action: SyncAction) -> discord.AutoModTrigger:
    """
    Trigger con tutti i campi: Discord sostituisce il trigger intero,
    quindi un campo lasciato fuori (espressioni regolari, lista delle
    eccezioni) verrebbe cancellato.
    """
    return discord.AutoModTrigger(
        type=discord.AutoModRuleTriggerType.keyword,
        keyword_filter=list(action.final_keywords),
        regex_patterns=list(action.final_regex),
        allow_list=list(action.final_allow_list),
    )


async def _sync_guild(guild: discord.Guild, lingua: str = "it") -> str | None:
    """
    Allinea le regole AutoMod di Discord alla configurazione salvata:
    legge le regole, calcola il piano (core/automod/automod_sync.py) ed esegue
    creazioni, modifiche e cancellazioni. Dopo ogni scrittura riuscita
    salva in `automod_last_synced` la parte voluta da iYokai: serve al
    giro dopo per distinguere le nostre parole da quelle dell'admin.

    Restituisce un avviso per l'admin (limite di Discord raggiunto,
    errore di Discord), altrimenti None.
    """
    try:
        rules = await guild.fetch_automod_rules()
    except discord.Forbidden:
        return t("amsync_no_permessi", lingua)
    except discord.HTTPException as errore:
        return t("amsync_errore_lettura", lingua, errore=str(errore)[:200])

    # Indicizzato per nome, serve per recuperare l'oggetto AutoModRule
    # vero su cui chiamare .edit()/.delete() quando il piano lo richiede.
    rules_by_name = {rule.name: rule for rule in rules}
    regole_a_parole = sum(
        1 for rule in rules if rule.trigger.type == discord.AutoModRuleTriggerType.keyword
    )

    config = await automod_repo.get_config(guild.id)
    last_synced_badwords, _ = await automod_repo.get_last_synced(guild.id, RULE_NAME_BADWORDS)
    _, last_synced_invite_regex = await automod_repo.get_last_synced(guild.id, RULE_NAME_INVITES)
    last_synced_invite_allow = await automod_repo.get_last_synced_allow(guild.id, RULE_NAME_INVITES)

    # Inviti da lasciar passare: quelli scelti e, se richiesto, quelli del server.
    propri: tuple[str, ...] = ()
    avvisi_inviti: list[str] = []
    if config.block_invites and config.invite_own:
        # L'invito personalizzato (discord.gg/nome) non è in guild.invites().
        personalizzato = getattr(guild, "vanity_url_code", None)
        try:
            propri = tuple(invito.code for invito in await guild.invites())
        except discord.HTTPException:
            # Un errore di Discord non deve togliere le eccezioni di prima:
            # si tengono quelle dell'ultimo sync riuscito.
            propri = codici_da_voci(last_synced_invite_allow)
            avvisi_inviti.append(t("amsync_inviti_illeggibili", lingua))
        if isinstance(personalizzato, str) and personalizzato:
            propri = (personalizzato, *propri)
    inviti_ammessi, troppi_inviti = codici_ammessi(config.invite_allowed, propri)
    if troppi_inviti:
        avvisi_inviti.append(t("amsync_troppi_inviti", lingua, max=MAX_CODICI_INVITO))

    # Una parola oltre il limite farebbe rifiutare a Discord tutta la
    # regola: la si lascia fuori e lo si dice.
    parole_valide = tuple(w for w in config.custom_badwords if len(w) <= MAX_KEYWORD_LENGTH)
    parole_troppo_lunghe = len(config.custom_badwords) - len(parole_valide)

    desired = _build_desired_rules(
        parole_valide,
        config.block_invites,
        last_synced_badwords,
        last_synced_invite_regex,
        inviti_ammessi,
        last_synced_invite_allow,
    )
    plan = compute_sync_plan([_regola_esistente(rule) for rule in rules], desired)

    avvisi: list[str] = list(avvisi_inviti)
    if parole_troppo_lunghe:
        avvisi.append(t("amsync_parole_lunghe", lingua, n=parole_troppo_lunghe, max=MAX_KEYWORD_LENGTH))
    if any(action.truncated for action in plan):
        avvisi.append(t("amsync_troncato", lingua))

    for action in plan:
        if action.action == SyncActionType.SKIP:
            continue

        try:
            if action.action == SyncActionType.DELETE:
                existing_rule = rules_by_name.get(action.name)
                if existing_rule is not None:
                    await existing_rule.delete(reason=await motivo_registro(guild, "reg_automod_nessun_contenuto_residuo_da_mantenere"))
                    regole_a_parole -= 1
                await automod_repo.clear_last_synced(guild.id, action.name)
                continue

            if action.action == SyncActionType.CREATE:
                if regole_a_parole >= MAX_KEYWORD_RULES:
                    avvisi.append(t("amsync_troppe_regole", lingua, max=MAX_KEYWORD_RULES))
                    continue
                await guild.create_automod_rule(
                    name=action.name,
                    event_type=discord.AutoModRuleEventType.message_send,
                    trigger=_trigger_completo(action),
                    actions=[
                        discord.AutoModRuleAction(type=discord.AutoModRuleActionType.block_message)
                    ],
                    enabled=True,
                    reason=await motivo_registro(guild, "reg_automod_sincronizzazione_automatica_iyokai_autom"),
                )
                regole_a_parole += 1
            else:
                await rules_by_name[action.name].edit(
                    trigger=_trigger_completo(action),
                    reason=await motivo_registro(guild, "reg_automod_sincronizzazione_automatica_iyokai_autom"),
                )
        except discord.HTTPException as errore:
            # last_synced resta quello vecchio: al prossimo giro si riprova.
            avvisi.append(t("amsync_rifiutata", lingua, nome=action.name, errore=str(errore)[:200]))
            continue

        await automod_repo.set_last_synced(
            guild.id, action.name, action.own_keywords, action.own_regex, action.own_allow_list
        )

    return "\n".join(dict.fromkeys(avvisi)) or None
