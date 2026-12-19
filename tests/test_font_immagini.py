"""
tests/test_font_immagini.py
===========================
D177 (#180): font Noto (OFL) per giapponese, coreano, cinese e cirillico nelle immagini. La scelta parte dal testo
da disegnare, non dalla lingua del server; i font stanno in assets/fonts con la licenza accanto e pesano poco.
"""

import io
import pathlib

import pytest
from PIL import Image

from core import font_immagini as fi
from core import rank_card_image as rc

CARTELLA = pathlib.Path(__file__).resolve().parent.parent / "assets" / "fonts"


@pytest.mark.parametrize("testo,atteso", [
    ("Mario", None), ("Zoë Łukasz", None), ("", None), ("😀", None),
    ("こんにちは", "ja"), ("カタカナ", "ja"), ("山田はな", "ja"),
    ("홍길동", "ko"), ("한글 abc", "ko"),
    ("李明", "han"), ("Иван", "cirillico"), ("Київ", "cirillico"),
])
def test_script_del_testo(testo, atteso):
    assert fi.script_del_testo(testo) == atteso


def test_kana_vince_sul_han_e_il_cirillico_non_copre_il_cjk():
    assert fi.script_del_testo("東京タワー") == "ja"
    assert fi.script_del_testo("Иван 山田") == "han"


def test_han_senza_kana_segue_la_lingua_se_la_si_conosce():
    assert fi.nome_file_font("李明", lingua="ja").startswith("NotoSansJP")
    assert fi.nome_file_font("李明", lingua="ko").startswith("NotoSansKR")
    assert fi.nome_file_font("李明", lingua="zh-CN").startswith("NotoSansSC")
    assert fi.nome_file_font("李明").startswith("NotoSansSC")


def test_testo_latino_usa_il_font_di_prima():
    assert fi.nome_file_font("Mario") is None


def test_i_font_e_la_licenza_sono_in_assets_e_pesano_poco():
    nomi = {p.name for p in CARTELLA.iterdir()}
    assert "OFL.txt" in nomi
    for nome in ("NotoSansJP", "NotoSansKR", "NotoSansSC", "NotoSans"):
        assert any(n.startswith(nome + "-Bold") for n in nomi), nome
    assert sum(p.stat().st_size for p in CARTELLA.iterdir()) < 5 * 1024 * 1024
    assert "SIL OPEN FONT LICENSE" in (CARTELLA / "OFL.txt").read_text(encoding="utf-8")


@pytest.mark.parametrize("testo", ["山田太郎", "こんにちは", "홍길동", "李明", "Иван", "Київ Їжак", "Mario"])
def test_il_nome_non_perde_lettere(testo):
    font = rc.carica_font(40, testo)
    assert rc.senza_quadrati(testo, font) == testo


def test_senza_il_font_giusto_il_giapponese_si_perderebbe():
    """Prova che il test sopra serve: il font di base non sa disegnare il giapponese."""
    base = rc.carica_font(40)
    assert rc.senza_quadrati("山田太郎", base) != "山田太郎"


def test_la_rank_card_disegna_un_nome_giapponese():
    dati = rc.DatiRankCard(nome="山田太郎", livello=3, xp_nel_livello=10, xp_richiesti=100, xp_totale=500, posizione=1, coin=5)
    png = rc.render_rank_card(dati, None)
    img = Image.open(io.BytesIO(png))
    assert img.size == (rc.LARGHEZZA, rc.ALTEZZA)
    vuota = rc.render_rank_card(rc.DatiRankCard(nome="Utente", livello=3, xp_nel_livello=10, xp_richiesti=100, xp_totale=500, posizione=1, coin=5), None)
    assert png != vuota



def test_gli_altri_disegni_usano_il_font_giusto():
    """Meme, testo-immagine e grafici: il font Noto solo per i testi che ne hanno bisogno."""
    assert fi.carica(20, "hello") is None
    assert fi.carica(20, "こんにちは") is not None
    from core import gruppo_logic, meme_logic, server_stats_image as ss

    png = gruppo_logic.disegna_testo("日本語のテキスト")
    assert Image.open(io.BytesIO(png)).size[0] == 900
    base = Image.new("RGB", (200, 200), "white")
    buf = io.BytesIO()
    base.save(buf, format="PNG")
    assert meme_logic.render_meme(buf.getvalue(), "こんにちは", "") is not None
    assert ss.render_bar_chart(["あ", "い"], [1, 2], "メッセージ")[:4] == b"\x89PNG"


def test_i_testi_cirillici_e_cjk_non_sono_quadrati():
    """Il pixel del disegno cambia tra «niente» e un testo scritto: il font li sa disegnare."""
    for testo in ("Привет", "こんにちは", "안녕하세요", "你好"):
        tela = Image.new("L", (300, 80), 0)
        from PIL import ImageDraw
        ImageDraw.Draw(tela).text((5, 5), testo, font=rc.carica_font(40, testo), fill=255)
        assert tela.getbbox() is not None


def test_gli_effetti_sull_avatar_usano_il_font_del_nome(monkeypatch):
    """Lapide, ricercato e pingato mostrano un nome giapponese o cirillico (D177): il font Noto viene chiesto."""
    from core import font_immagini, image_effects_logic as ef

    chiesti = []
    vero = font_immagini.carica

    def spia(dimensione, testo, lingua=None):
        chiesti.append(testo)
        return vero(dimensione, testo, lingua)

    monkeypatch.setattr(font_immagini, "carica", spia)
    base = Image.new("RGB", (64, 64), "white")
    buf = io.BytesIO()
    base.save(buf, format="PNG")
    dati = buf.getvalue()
    assert ef.effetto_rip(dati, "山田太郎")[:4] == b"\x89PNG"
    assert ef.effetto_ricercato(dati, "Иван")[:4] == b"\x89PNG"
    assert ef.effetto_pingato(dati, "김철수")[:4] == b"\x89PNG"
    assert {"山田太郎", "Иван", "@김철수 ha pingato tutti"} <= set(chiesti)
