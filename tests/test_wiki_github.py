"""
tests/test_wiki_github.py
=========================
La wiki (`docs/wiki/`), le guide (`docs/guide/`) e il README dicono la verità: le pagine generate sono aggiornate all'albero vero dei comandi, ogni
comando citato nelle pagine scritte a mano esiste, nessun collegamento porta a una pagina che non c'è, e la versione inglese dice le stesse cose.
Se fallisce per le pagine generate: `python3 scripts/genera_wiki_github.py` e si committano i file.
"""

import re

import discord
import pytest

from core.percorsi_comandi import id_comandi, imposta_id_comandi, percorso_localizzato
from scripts import genera_wiki_github as wiki
from scripts.elenco_comandi_per_lingua import categorie
from scripts.wiki_lingue import EN, PAGINE, PAGINE_DEL_SITO, Lingua
from tests.support.full_tree import build_separate_trees
from tests.test_command_tree_invariants import _albero_vero, _chiudi, _radici

_CITATO = re.compile(r"`/([a-z0-9-]+(?: [a-z0-9-]+)*)`")
_COLLEGAMENTO = re.compile(r"\]\(([^)#\s]+)(?:#[^)\s]*)?\)")
_RADICE = wiki.CARTELLA.parent.parent


def _documenti():
    return [_RADICE / "README.md", _RADICE / "docs/LEGGIMI.md", *sorted((_RADICE / "docs/guide").glob("*.md")), *sorted(wiki.CARTELLA.glob("*.md"))]


_generate: dict[str, str] = {}
_comandi: dict[str, set[str]] = {"it": set(), EN: set()}


def _raccogli(comando, prefisso: str = "") -> None:
    nome = f"{prefisso}{comando.name}"
    _comandi["it"].add(nome)
    _comandi[EN].add(percorso_localizzato(nome, EN))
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


def _inglesi() -> set[str]:
    """I nomi dei file delle pagine inglesi."""
    return {f"{inglese}.md" for _, inglese, _ in PAGINE.values()} | {p.name for p in wiki.CARTELLA.glob("Group-*.md")}


@pytest.mark.asyncio
async def test_i_comandi_citati_a_mano_esistono(albero):
    _, comandi = albero
    inglesi = _inglesi()
    a_mano = {f"{nome}.md" for coppia in PAGINE.items() for nome in (coppia[0], coppia[1][1])}
    sbagliati = []
    for pagina in _documenti():
        if pagina.parent == wiki.CARTELLA and pagina.name not in a_mano:
            continue  # le pagine dei gruppi citano anche le risposte del bot, che hanno i loro test
        esistono = comandi[EN if pagina.name in inglesi else "it"]
        for citato in _CITATO.findall(pagina.read_text(encoding="utf-8")):
            if citato not in esistono and citato not in PAGINE_DEL_SITO:
                sbagliati.append(f"{pagina.name}: /{citato}")
    assert sbagliati == []


@pytest.mark.parametrize("nome", sorted(set(PAGINE) - set(wiki.GENERATE) - set(wiki.AREE)))
def test_la_guida_inglese_cita_gli_stessi_comandi_e_le_stesse_pagine(nome):
    """La sorgente inglese usa i nomi italiani: un comando o un capitolo dimenticato nella traduzione si vede subito."""
    italiana = (wiki.CARTELLA / f"{nome}.md").read_text(encoding="utf-8").split("\n", 2)[2]
    italiana = re.sub(rf"{wiki.INIZIO_INDICE}.*{wiki.FINE_INDICE}", "", italiana, flags=re.S)
    inglese = (wiki.TESTI / "en" / "pagine" / f"{nome}.md").read_text(encoding="utf-8")
    assert sorted(_CITATO.findall(inglese)) == sorted(_CITATO.findall(italiana))
    assert len(re.findall(r"^#+ ", inglese, re.M)) == len(re.findall(r"^#+ ", italiana, re.M))
    assert len(re.findall(r"^\|", inglese, re.M)) == len(re.findall(r"^\|", italiana, re.M))
    pagine = [sorted(v for v in _COLLEGAMENTO.findall(t) if "Home" not in v) for t in (inglese, italiana)]
    assert pagine[0] == pagine[1]


@pytest.mark.asyncio
async def test_ogni_pagina_ha_la_sua_gemella_nell_altra_lingua(albero):
    generate, _ = albero
    inglesi = _inglesi()
    italiane = set(generate) - inglesi - {"_Sidebar.md"}
    assert len(inglesi) == len(italiane) > 110
    for nome in generate:
        if nome != "_Sidebar.md":
            gemella = re.search(r"^(?:🇬🇧|🇮🇹) \[[^]]+\]\(([\w-]+\.md)\)$", generate[nome], re.M)
            assert gemella and (gemella[1] in inglesi) != (nome in inglesi), nome
            assert f"]({nome})" in generate[gemella[1]].split("\n# ", 1)[0], nome


@pytest.mark.asyncio
async def test_l_indice_dalla_a_alla_z_ha_tutti_i_comandi(albero):
    generate, _ = albero
    for indice, gruppo in (("Indice-A-Z.md", "Gruppo-"), ("Index-A-Z.md", "Group-")):
        schede = sum(len(re.findall(r"^### /", testo, re.M)) for nome, testo in generate.items() if nome.startswith(gruppo))
        assert len(re.findall(r"^- \[", generate[indice], re.M)) == schede > 1200


@pytest.mark.asyncio
async def test_l_indice_porta_a_ogni_guida_e_a_ogni_gruppo(albero):
    generate, _ = albero
    inglesi = _inglesi()
    for indice, sue in (("Indice.md", set(generate) - inglesi), ("Index.md", inglesi)):
        attese = {n for n in sue if not n.startswith(("_", "Home", "Ind"))}
        assert attese - set(_COLLEGAMENTO.findall(generate[indice])) == set()


@pytest.fixture
def inglese():
    @discord.app_commands.command(name="dado", description="prova")
    async def dado(interaction: discord.Interaction, facce: int):
        pass

    return Lingua(EN, {"mod-ban ban": dado}, {"mod-ban", "mod-ban ban"})


@pytest.mark.parametrize(("scritto", "atteso"), [
    ("Usa `/mod-ban ban`.", "Usa `/mod-ban ban`."),
    ("[x](Primi-passi.md)", "[x](Getting-started.md)"),
    ("[x](it:Home.md)", "[x](Home.md)"),
    ("[x](Gruppo-music.md#the-queue)", "[x](Group-music.md#the-queue)"),
    ("`/privacy` e `!p`", "`/privacy` e `!p`"),
])
def test_un_testo_inglese_si_traduce(inglese, scritto, atteso):
    assert inglese.testo(scritto) == atteso


def test_un_comando_inventato_in_un_testo_inglese_ferma_il_generatore(inglese):
    with pytest.raises(SystemExit, match="non esiste"):
        inglese.testo("Usa `/mod-ban inventato2`")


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
    gruppi = {f"{wiki._file_gruppo(g)}.md" for _, elenco in wiki.AREE.values() for g in elenco}
    assert {p.name for p in wiki.CARTELLA.glob("Gruppo-*.md")} == gruppi
    assert len(list(wiki.CARTELLA.glob("Group-*.md"))) == len(gruppi)
    for cartella in (wiki.TESTI, wiki.TESTI / "en"):
        assert {f"Gruppo-{p.name}" for p in cartella.glob("*.md")} == gruppi
    a_mano = set(PAGINE) - set(wiki.GENERATE) - set(wiki.AREE)
    assert {p.stem for p in (wiki.TESTI / "en" / "pagine").glob("*.md")} == a_mano


@pytest.mark.asyncio
async def test_ogni_comando_ha_la_sua_spiegazione(albero):
    generate, _ = albero
    pagine = [testo for nome, testo in generate.items() if nome.startswith(("Gruppo-", "Group-"))]
    schede = [scheda for testo in pagine for scheda in re.split(r"^### /", testo, flags=re.M)[1:]]
    assert len(schede) > 2400
    # Dopo il nome e la riga in grassetto viene la spiegazione scritta a mano, non subito l'elenco «Chi / Dove».
    assert [s.split("\n", 1)[0] for s in schede if re.match(r"[^\n]+\n\n\*\*[^\n]+\*\*\n\n+(- \*\*(Chi|Who)|$)", s)] == []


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
