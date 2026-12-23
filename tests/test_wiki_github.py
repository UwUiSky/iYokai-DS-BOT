"""
tests/test_wiki_github.py
=========================
La wiki (`docs/wiki/`), le guide (`docs/guide/`) e il README dicono la verità: le pagine generate sono aggiornate all'albero vero dei comandi, ogni comando e ogni opzione citati
nelle pagine scritte a mano esistono, e nessun collegamento porta a una pagina che non c'è.
Se fallisce per le pagine generate: `python3 scripts/genera_wiki_github.py` e si committano i file.
"""

import re

import discord
import pytest

from core.percorsi_comandi import id_comandi, imposta_id_comandi
from scripts import genera_wiki_github as wiki
from scripts.elenco_comandi_per_lingua import categorie
from tests.support.full_tree import build_separate_trees
from tests.test_command_tree_invariants import _albero_vero, _chiudi, _radici

_CITATO = re.compile(r"`/([a-z0-9-]+(?: [a-z0-9-]+)*)`")
_COLLEGAMENTO = re.compile(r"\]\(([^)#\s]+)(?:#[^)\s]*)?\)")
# Le pagine del sito si scrivono con la barra come i comandi: queste non sono comandi.
_PAGINE_DEL_SITO = {
    "app", "callback", "hub", "miei-dati", "premium", "privacy", "termini", "voto", "wiki",
}
_RADICE = wiki.CARTELLA.parent.parent


def _documenti():
    return [_RADICE / "README.md", _RADICE / "docs/LEGGIMI.md", *sorted((_RADICE / "docs/guide").glob("*.md")), *sorted(wiki.CARTELLA.glob("*.md"))]


_generate: dict[str, str] = {}
_comandi: set[str] = set()


def _raccogli(comando, prefisso: str = "") -> None:
    nome = f"{prefisso}{comando.name}"
    _comandi.add(nome)
    for figlio in getattr(comando, "commands", ()):
        _raccogli(figlio, f"{nome} ")


@pytest.fixture
async def albero():
    if not _generate:
        creato_qui, bot = await _albero_vero()
        try:
            radici = _radici(bot)
            for tipo in (discord.AppCommandType.message, discord.AppCommandType.user):
                radici += bot.tree.get_commands(type=tipo)
            altri = await build_separate_trees()
            app = {}
            for altro in altri:
                for c in altro.tree.get_commands():
                    app[id(c)] = f"app:{altro.istanza}"
                    radici.append(c)
            prima = id_comandi()
            imposta_id_comandi({})
            try:
                _generate.update(wiki.tutte(categorie(radici, app), app))
            finally:
                imposta_id_comandi(prima)
            for radice in radici:
                _raccogli(radice)
            for altro in altri:
                await altro.close()
        finally:
            await _chiudi(creato_qui, bot)
    return _generate, _comandi


@pytest.mark.asyncio
async def test_le_pagine_generate_sono_aggiornate(albero):
    generate, _ = albero
    vecchie = [
        nome for nome, testo in generate.items()
        if not (wiki.CARTELLA / nome).exists() or (wiki.CARTELLA / nome).read_text(encoding="utf-8") != testo
    ]
    assert vecchie == [], f"Pagine vecchie {vecchie}: lancia scripts/genera_wiki_github.py"


@pytest.mark.asyncio
async def test_i_comandi_citati_a_mano_esistono(albero):
    generate, comandi = albero
    sbagliati = []
    for pagina in _documenti():
        if pagina.name in generate:
            continue
        for citato in _CITATO.findall(pagina.read_text(encoding="utf-8")):
            if citato not in comandi and citato not in _PAGINE_DEL_SITO:
                sbagliati.append(f"{pagina.name}: /{citato}")
    assert sbagliati == []


def test_i_collegamenti_portano_a_un_file_che_esiste():
    rotti = []
    for pagina in _documenti():
        for verso in _COLLEGAMENTO.findall(pagina.read_text(encoding="utf-8")):
            if not verso.startswith(("https://", "http://")) and not (pagina.parent / verso).exists():
                rotti.append(f"{pagina.name} -> {verso}")
    assert rotti == []


def _ancore(pagina) -> set[str]:
    """Le ancore che GitHub dà ai titoli: il secondo titolo uguale prende `-1`, il terzo `-2`…"""
    viste: dict[str, int] = {}
    ancore = set()
    for titolo in re.findall(r"^#+ (.+)$", pagina.read_text(encoding="utf-8"), re.M):
        base = re.sub(r"[^\w\- ]", "", re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", titolo).strip().lower()).replace(" ", "-")
        ancore.add(f"{base}-{viste[base]}" if base in viste else base)
        viste[base] = viste.get(base, 0) + 1
    return ancore


def test_ogni_collegamento_a_un_titolo_trova_il_titolo():
    ancore = {p.name: _ancore(p) for p in wiki.CARTELLA.glob("*.md")}
    rotti = []
    for pagina in wiki.CARTELLA.glob("*.md"):
        for verso, titolo in re.findall(r"\]\(([\w-]*(?:\.md)?)#([^)\s]+)\)", pagina.read_text(encoding="utf-8")):
            if titolo not in ancore[verso or pagina.name]:
                rotti.append(f"{pagina.name} -> {verso}#{titolo}")
    assert rotti == []


def test_i_nomi_delle_pagine_sono_diversi_anche_senza_maiuscole():
    """Su Windows e Mac `Comandi-Ticket.md` e `Comandi-ticket.md` sono lo stesso file."""
    nomi = [p.name.lower() for p in wiki.CARTELLA.glob("*.md")]
    assert len(nomi) == len(set(nomi))


def test_non_restano_pagine_generate_di_gruppi_che_non_esistono_piu():
    gruppi = {f"{wiki._file_gruppo(g)}.md" for _, _, elenco in wiki.AREE.values() for g in elenco}
    assert {p.name for p in wiki.CARTELLA.glob("Gruppo-*.md")} == gruppi
    assert {f"Gruppo-{p.name}" for p in wiki.TESTI.glob("*.md")} == gruppi


@pytest.mark.asyncio
async def test_ogni_comando_ha_la_sua_spiegazione(albero):
    generate, _ = albero
    pagine = [testo for nome, testo in generate.items() if nome.startswith("Gruppo-")]
    schede = [scheda for testo in pagine for scheda in re.split(r"^### /", testo, flags=re.M)[1:]]
    assert len(schede) > 1200
    # Dopo il nome e la riga in grassetto viene la spiegazione scritta a mano, non subito l'elenco «Chi / Dove».
    assert [s.split("\n", 1)[0] for s in schede if re.match(r"[^\n]+\n\n\*\*[^\n]+\*\*\n\n+(- \*\*Chi|$)", s)] == []


@pytest.mark.parametrize(("esempio", "errore"), [
    ("/dado facce:6", None),
    ("/dado facce:sei", "vuole un numero"),
    ("/dado", "mancano le obbligatorie"),
    ("/dado facce:6 colore:rosso", "non esistono"),
    ("/dado facce:6 modo:lento", "non è tra"),
    ("/dado facce:6 modo:veloce segreto:sì", "True o False"),
    ("/dadi facce:6", "comincia con"),
])
def test_un_esempio_sbagliato_viene_scoperto(esempio, errore):
    @discord.app_commands.command(name="dado", description="prova")
    @discord.app_commands.choices(modo=[discord.app_commands.Choice(name="veloce", value="v")])
    async def dado(interaction: discord.Interaction, facce: int, modo: str | None = None, segreto: bool = False):
        pass

    trovato = wiki.controlla_esempio(esempio, "dado", dado)
    assert trovato is None if errore is None else errore in trovato


def test_ogni_pagina_si_raggiunge_dalla_barra_laterale():
    barra = set(_COLLEGAMENTO.findall((wiki.CARTELLA / "_Sidebar.md").read_text(encoding="utf-8")))
    pagine = {p.name for p in wiki.CARTELLA.glob("*.md") if not p.name.startswith("_")}
    assert pagine - barra == set()


def test_la_copia_per_github_non_lascia_collegamenti_rotti(tmp_path):
    """Nel repository della wiki non ci sono né `.md` nei collegamenti né le altre cartelle di `docs/`."""
    (tmp_path / ".git").mkdir()
    assert wiki.copia(tmp_path) == len(list(wiki.CARTELLA.glob("*.md")))
    for pagina in tmp_path.glob("*.md"):
        for verso in _COLLEGAMENTO.findall(pagina.read_text(encoding="utf-8")):
            assert verso.startswith("https://") or (tmp_path / f"{verso}.md").exists(), (pagina.name, verso)
