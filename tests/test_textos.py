import string
from pathlib import Path

import pytest

from checkup.textos import TEXTOS, usar


def campos(texto):
    return {campo for _, campo, _, _ in string.Formatter().parse(texto) if campo}


def test_os_idiomas_tem_os_mesmos_textos():
    portugues, ingles = TEXTOS["pt-BR"], TEXTOS["en"]
    assert portugues.keys() == ingles.keys()
    assert {c: campos(x) for c, x in portugues.items()} == {c: campos(x) for c, x in ingles.items()}


def test_idioma_desconhecido_e_recusado():
    with pytest.raises(ValueError, match="pt-BR"):
        usar("fr")


def test_readme_mostra_o_mesmo_arquivo_de_exemplo():
    raiz = Path(__file__).parents[1]
    exemplo = (raiz / "examples" / "checkup.yml").read_text(encoding="utf-8").strip()
    assert exemplo in (raiz / "README.md").read_text(encoding="utf-8")
