"""
tests/test_percorsi_nei_testi.py
================================
Cricchetto D1/#77: nei testi di tutte le lingue (testi.json e le descrizioni di comandi.json) un comando si cita
solo con il segnaposto `{cmd:percorso}`, e il percorso esiste davvero nell'albero dei comandi. Un percorso scritto
a mano (`/admin-livelli config`) fa fallire il test: con i nomi localizzati sarebbe sbagliato per chi non parla italiano.
"""

import json
import re

import pytest

from core import percorsi_comandi as pc
from core.i18n import LINGUE, percorso_comandi, percorso_testi
from scripts import percorsi_nei_testi as conv
from tests.support.full_tree import build_separate_trees
from tests.test_command_tree_invariants import _albero_vero, _chiudi, _radici

URL = re.compile(r"https?://\S+")


def _tutti_i_testi():
    """(dove, testo) di ogni testo di ogni lingua che può citare un comando."""
    for lingua in LINGUE:
        for chiave, testo in json.loads(percorso_testi(lingua).read_text(encoding="utf-8")).items():
            yield f"{lingua}/testi/{chiave}", testo
        comandi = json.loads(percorso_comandi(lingua).read_text(encoding="utf-8"))
        for sezione in ("descrizioni", "parametri", "aiuto"):
            for chiave, testo in comandi.get(sezione, {}).items():
                yield f"{lingua}/comandi/{sezione}/{chiave}", testo


def test_nessun_percorso_scritto_a_mano_in_nessuna_lingua():
    a_mano = []
    for dove, testo in _tutti_i_testi():
        pulito = URL.sub("", pc.SEGNAPOSTO.sub("", testo))
        if pc.PERCORSO_A_MANO.search(pulito):
            a_mano.append(dove)
    assert a_mano == [], f"Percorsi scritti a mano (usa {{cmd:percorso}}; script: scripts/percorsi_nei_testi.py): {a_mano[:10]}"


def test_nessun_segnaposto_dentro_gli_apici_del_codice():
    """Il segnaposto porta già i suoi apici, o diventa una menzione cliccabile: dentro altri apici si vedrebbe rotto."""
    rotti = [dove for dove, testo in _tutti_i_testi() if re.search(r"`\{cmd:", testo)]
    assert rotti == [], f"Scrivi {{cmd:percorso}} `opzione:valore`, non `{{cmd:percorso}} opzione:valore`: {rotti[:10]}"


@pytest.mark.asyncio
async def test_ogni_segnaposto_punta_a_un_comando_che_esiste():
    creato_qui, bot = await _albero_vero()
    try:
        radici = _radici(bot)
        # Anche gli alberi delle app separate (NSFW, App): i loro comandi si citano nei testi.
        altri = await build_separate_trees()
        for altro in altri:
            radici += altro.tree.get_commands()
        veri = pc.percorsi_dell_albero(radici)
        for altro in altri:
            await altro.close()
    finally:
        await _chiudi(creato_qui, bot)
    inesistenti = sorted({(p, dove) for dove, testo in _tutti_i_testi() for p in pc.segnaposto_del_testo(testo) if p not in veri})
    assert inesistenti == [], f"Segnaposto verso comandi che non esistono: {inesistenti[:10]}"


def test_ogni_segnaposto_e_scritto_bene_e_ha_nomi_validi_in_ogni_lingua():
    from core.command_translator import MAX_DESCRIZIONE, nome_valido

    for dove, testo in _tutti_i_testi():
        # nessuna graffa lasciata a metà dopo il segnaposto
        assert "{cmd:" not in pc.SEGNAPOSTO.sub("", testo), dove
    for lingua in LINGUE:
        for dove, testo in _tutti_i_testi():
            if not dove.startswith(f"{lingua}/comandi/descrizioni") and not dove.startswith(f"{lingua}/comandi/parametri"):
                continue
            risolto = pc.sostituisci_percorsi_semplici(testo, lingua)
            assert len(risolto) <= MAX_DESCRIZIONE, f"{dove}: {len(risolto)} caratteri dopo i percorsi"
            for p in pc.segnaposto_del_testo(testo):
                assert all(nome_valido(s) for s in pc.percorso_localizzato(p, lingua).split(" ")), (dove, p)


def test_converti_percorso_vero_vecchio_e_localizzato():
    chiavi = {"admin-livelli config": "admin-livelli config", "admin-bot": "admin-bot", "vecchio uno": "admin-bot"}
    nuovo, persi = conv.converti_testo("Usa `/admin-livelli config`, poi /vecchio uno. Vedi https://x.it/admin-bot e/o /admin-bot-altro", chiavi)
    assert nuovo == "Usa {cmd:admin-livelli config}, poi {cmd:admin-bot}. Vedi https://x.it/admin-bot e/o /admin-bot-altro"
    assert persi == ["/admin-bot-altro"]  # confine di parola: «admin-bot» non si prende un pezzo di «admin-bot-altro»


def test_converti_non_tocca_le_barre_normali():
    nuovo, persi = conv.converti_testo("Ein-/ausschalten (a)/(b) e/o 1/2 und /ban", {"ban": "ban"})
    assert nuovo == "Ein-/ausschalten (a)/(b) e/o 1/2 und {cmd:ban}" and persi == []


def test_il_vecchio_percorso_d137_si_porta_al_nuovo():
    vecchi = conv.percorsi_vecchi()
    assert vecchi and all(" " in n or n for n in vecchi.values())
