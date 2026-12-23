"""
core/log/intent_usage.py
========================
Elenco delle funzioni che usano ogni intent privilegiato (SPEC §19.8, D11): serve per la domanda a
Discord quando il bot supera i 10.000 utenti. Dati e testo in inglese (la domanda a Discord è in
inglese); `tests/test_intent_usage.py` controlla che ogni cog con un ascoltatore di quegli eventi sia
nell'elenco e che `docs/sviluppo/INTENT_PRIVILEGIATI.md` sia aggiornato (si rigenera con `genera_documento()`).
Funzioni coperte: SPEC §19.8
"""

from __future__ import annotations

from dataclasses import dataclass

INTENT_MEMBERS = "GUILD_MEMBERS"
INTENT_MESSAGE_CONTENT = "MESSAGE_CONTENT"
INTENT_PRESENCES = "GUILD_PRESENCES"

# Eventi che richiedono l'intent: l'AST dei cog si confronta con questi nomi.
EVENTI_MEMBRI = ("on_member_join", "on_member_remove", "on_member_update")
EVENTI_MESSAGGI = ("on_message", "on_message_edit")


@dataclass(frozen=True)
class UsoIntent:
    funzione: str
    file: str
    motivo: str


MOTIVAZIONE = {
    INTENT_MEMBERS: (
        "Members are needed to react to joins and leaves (verification, anti-raid, welcome, autoroles, "
        "invite tracking, restore), to detect role and nickname changes (logs, anti-nuke, clan and live roles) "
        "and to resolve members for moderation. Nothing is stored beyond what each feature needs; user data is "
        "listed in the privacy policy and can be exported or erased on request."
    ),
    INTENT_MESSAGE_CONTENT: (
        "Message content is needed by features that read what is written: AutoMod filters, anti-spam and spam-trap, "
        "XP for levelling, ticket and spam-trap transcripts, message logs for edits and deletions, snipe, "
        "auto-responders, custom commands, opt-in personal keyword alerts, the backup mirror, the music request channel and the optional AI "
        "features. Without it Discord delivers empty text and these features would look active but do nothing."
    ),
    INTENT_PRESENCES: (
        "Not requested by default. Only when the bot owner turns on AUTOMOD_STATO_ATTIVO (off by default) the bot asks "
        "for it, so that server AutoMod rules can check a member's custom status text against the server's banned words. "
        "Online status and activities are never stored."
    ),
}

USI: dict[str, tuple[UsoIntent, ...]] = {
    INTENT_MEMBERS: (
        UsoIntent("Join and leave logs, nickname and role changes", "cogs/logging/basic_logs.py", "Audit trail for staff"),
        UsoIntent("Advanced logs (account age, invite used)", "cogs/logging/advanced_logs.py", "Audit trail for staff"),
        UsoIntent("Verification gate and captcha", "cogs/security/verify.py", "Give or withhold access on join"),
        UsoIntent("Anti-raid (join bursts, new accounts)", "cogs/security/anti_raid.py", "Protect the server from raids"),
        UsoIntent("Anti-nuke (mass removals, permission changes)", "cogs/security/anti_nuke.py", "Protect the server from nukes"),
        UsoIntent("Permission heatmap and security score", "cogs/security/permission_heatmap.py", "Show who holds risky permissions"),
        UsoIntent("Spam-trap", "cogs/security/spam_trap.py", "Catch compromised accounts"),
        UsoIntent("AutoMod rules on joins, leaves, nicknames and roles", "cogs/automod/eventi.py",
                  "Apply the server's own AutoMod rules to member events"),
        UsoIntent("Autoroles and sticky roles", "cogs/utility/autoroles.py", "Give roles on join, restore on return"),
        UsoIntent("Welcome and goodbye messages", "cogs/utility/greetings.py", "Greet members"),
        UsoIntent("Personal roles", "cogs/utility/ruoli_extra.py", "Delete a member's personal role when they leave"),
        UsoIntent("Name history and returning members", "cogs/moderation/nickname.py",
                  "Remember nicknames and give back nickname or voice mute to members who rejoin (off by default)"),
        UsoIntent("Targeted lockdown", "cogs/security/lockdown.py", "Kick or ban new members during a lockdown, if the staff chose so"),
        UsoIntent("Shadowban", "cogs/moderation/shadowban.py", "Give the shadowban role back to members who leave and rejoin"),
        UsoIntent("Invite tracking", "cogs/utility/invites.py", "Credit the inviter"),
        UsoIntent("Restore after a server backup", "cogs/utility/restore.py", "Return members to their roles"),
        UsoIntent("Backup of member roles", "cogs/utility/backup.py", "Keep the role snapshot up to date"),
        UsoIntent("Birthdays", "cogs/utility/birthdays.py", "Clean up on leave"),
        UsoIntent("Hate-word moderation", "cogs/automod/parole_odio.py", "Check names of new members"),
        UsoIntent("Moderation actions and cases", "cogs/moderation/actions.py", "Re-apply mutes and bans on rejoin"),
        UsoIntent("Case system", "cogs/moderation/case_system.py", "Track rejoin of sanctioned members"),
        UsoIntent("Softban and mute", "cogs/moderation/softban_mute.py", "Re-apply a mute on rejoin"),
        UsoIntent("Tickets", "cogs/tickets/tickets.py", "Close the ticket of a member who left"),
        UsoIntent("Modmail", "cogs/tickets/modmail.py", "Close the thread of a member who left"),
        UsoIntent("Level resets on leave or ban (off by default)", "cogs/leveling/azzeramenti.py", "Reset the XP of a member who left, only if the server turned it on"),
        UsoIntent("Economy starting balance and balance of who leaves", "cogs/leveling/economia.py", "Give the starting coins to a new member; clear the balance of one who left if the server chose so"),
        UsoIntent("Level reward roles on rejoin", "cogs/leveling/_guadagno_xp.py", "Give a returning member the reward roles of their level"),
        UsoIntent("Button polls", "cogs/utility/sondaggi_bottoni.py", "Remove the vote of a member who left or was banned"),
        UsoIntent("Tag triggers on roles", "cogs/utility/inneschi.py", "Run a tag when the server's chosen role is given or taken"),
        UsoIntent("Second accounts of banned users", "cogs/security/alt_detection.py",
                  "With verification on, check a new member against accounts banned for the same device (staff alert, no automatic decision on IP alone)"),
    ),
    INTENT_MESSAGE_CONTENT: (
        UsoIntent("Channel triggers for tags", "cogs/utility/inneschi.py",
                  "Pass the message text to the tag the staff linked to that channel"),
        UsoIntent("Prefix command aliases", "cogs/utility/alias_comandi.py",
                  "Read messages that start with the server's alias prefix (for example !p) and run the matching command"),
        UsoIntent("Guess the song game", "cogs/music/indovina.py",
                  "Compare answers in the game channel with the song title, only during a game"),
        UsoIntent("Reaction on a new member's first message", "cogs/utility/greetings.py",
                  "Only who wrote is checked, the text is never read"),

        UsoIntent("Coin event in a channel", "cogs/leveling/evento_monete.py", "Give coins for a message in the channel the staff chose (the text is not read)"),
        UsoIntent("Reputation by thanks", "cogs/leveling/reputazione.py", "Read a message only in the channels the staff chose, to see \"thanks @member\" and give one reputation point (off by default)"),
        UsoIntent("Coins per message", "cogs/leveling/stipendi.py", "Give coins for a message in the channels the staff chose (the text is not read)"),
        UsoIntent("AutoMod filters", "cogs/automod/_controllo.py", "Read text to apply the server rules"),
        UsoIntent("Compromised account defence", "cogs/automod/account_rubato.py",
                  "Spot the same scam message sent in many channels and stop it"),
        UsoIntent("Trap image filter", "cogs/automod/immagini.py", "Check images in a sandbox before members open them"),
        UsoIntent("Message logs (edits and deletions)", "cogs/logging/message_logs.py", "Audit trail for staff"),
        UsoIntent("Desktop alerts (opt-in keywords, mentions, replies)", "cogs/utility/desktop_menzioni.py", "Tell the person who turned alerts on that they were mentioned or a chosen word was written"),
        UsoIntent("Snipe", "cogs/utility/snipe.py", "Show the last deleted or edited message where allowed"),
        UsoIntent("Levelling (XP per message)", "cogs/leveling/_guadagno_xp.py", "Count messages, ignore spam"),
        UsoIntent("Activity statistics", "cogs/utility/activity_stats.py", "Count messages per channel"),
        UsoIntent("Spam-trap", "cogs/security/spam_trap.py", "Detect messages in the trap channel"),
        UsoIntent("Tickets (activity)", "cogs/tickets/tickets.py", "Note that a person wrote, to close only idle tickets; the text is not read"),
        UsoIntent("Tickets (transcripts)", "cogs/tickets/_trascrizioni.py", "Save the transcript when the ticket is closed"),
        UsoIntent("Modmail", "cogs/tickets/modmail.py", "Relay messages between member and staff"),
        UsoIntent("Auto-responders", "cogs/utility/autoresponder.py", "Reply to triggers set by the server"),
        UsoIntent("Custom commands", "cogs/utility/custom_commands.py", "Run commands defined by the server"),
        UsoIntent("Sticky messages", "cogs/utility/sticky_messages.py", "Keep a message at the bottom of a channel"),
        UsoIntent("Backup mirror", "cogs/utility/backup_mirror.py", "Copy messages to the backup server"),
        UsoIntent("Server phone", "cogs/fun/telefono.py", "During a call the staff accepted, pass the text written in the phone channel to the other server; the text is never stored"),
        UsoIntent("Coin games", "cogs/fun/coin_games.py", "Count messages for coin rewards"),
        UsoIntent("Music request channel", "cogs/music/request_channel.py", "Read song requests written in a channel"),
        UsoIntent("Support threads (iYokai App)", "cogs/user_app/supporto_staff.py", "Forward the staff's replies to the person who asked"),
        UsoIntent("AI help desk", "cogs/ai/helpdesk.py", "Answer questions, only with the server's consent"),
        UsoIntent("AI moderation", "cogs/ai/moderazione.py", "Judge flagged messages, only with the server's consent"),
        UsoIntent("AI translation", "cogs/ai/traduzione.py", "Translate messages, only with the server's consent"),
        UsoIntent("AI channel summary", "cogs/ai/riepilogo.py", "Summarise a channel the staff chose, only with the server's consent"),
        UsoIntent("AI ticket assistant", "cogs/ai/ticket_ai.py", "Suggest a first answer inside tickets, only with the server's consent"),
        UsoIntent("Yokai voice", "cogs/ai/voce.py", "Read or transcribe a message when someone asks, only with the server's consent"),
        UsoIntent("Counting channel", "cogs/utility/conteggio.py", "Read the number written in the counting channel chosen by the staff"),
        UsoIntent("Auto-publish and auto-threads", "cogs/utility/messaggi_auto.py", "Act on messages in the channels the staff chose"),
        UsoIntent("Starboard auto channel", "cogs/utility/starboard.py", "Copy messages of the chosen channel to the board"),
        UsoIntent("Group games (typing, acronyms)", "cogs/fun/giochi_gruppo.py", "Read answers only in the channel of a running game, only from players"),
        UsoIntent("Long slowmode", "cogs/moderation/channel_control.py", "Enforce a slowmode longer than 6 hours chosen by the staff; only the time of the last message is kept"),
    ),
    INTENT_PRESENCES: (
        UsoIntent("AutoMod rules on custom status (off by default)", "cogs/automod/eventi.py",
                  "Check the custom status text against the server rules"),
    ),
}


def file_elencati(intent: str) -> set[str]:
    return {u.file for u in USI[intent]}


def genera_documento() -> str:
    """Il testo di `docs/sviluppo/INTENT_PRIVILEGIATI.md`: motivazione e funzioni per ogni intent."""
    righe = [
        "# Privileged intents: where and why iYokai uses them",
        "",
        "Generated from `core/log/intent_usage.py` (`tests/test_intent_usage.py` keeps it in sync). "
        "Used for the privileged intents application to Discord (D11).",
    ]
    for intent, usi in USI.items():
        righe += ["", f"## {intent}", "", MOTIVAZIONE[intent], ""]
        if not usi:
            righe.append("No feature uses this intent.")
            continue
        righe += ["| Feature | File | Why |", "|---|---|---|"]
        righe += [f"| {u.funzione} | `{u.file}` | {u.motivo} |" for u in usi]
    return "\n".join(righe) + "\n"
