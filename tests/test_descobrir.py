from pathlib import Path

import httpx
import pytest

from checkup.config import Ajuste, Config, ConfigInvalida, carregar
from checkup.descobrir import descobrir


def repo(nome, **mudancas):
    return {"name": nome, "full_name": f"ana/{nome}", "private": False, "fork": False,
            "archived": False, "language": "Python", "has_issues": True} | mudancas  # fmt: skip


def test_escolhe_so_projetos_publicos_em_python_com_requirements(falso, github):
    falso.repos = [
        repo("bom"), repo("sem-requirements"), repo("ignorado"), repo("site", language="Astro"),
        repo("copia", fork=True), repo("antigo", archived=True), repo("secreto", private=True),
        repo("sem-issues", has_issues=False),
    ]  # fmt: skip
    falso.arquivos = {(r["full_name"], "requirements.txt") for r in falso.repos if r["name"] != "sem-requirements"}

    config = Config(ignorar=frozenset({"ignorado"}), repos={"bom": Ajuste("3.11", ("libgl1", "ffmpeg"))})

    assert descobrir(github, "ana", config) == [
        {"nome": "bom", "repositorio": "ana/bom", "python": "3.11", "sistema": "libgl1 ffmpeg"}
    ]


def test_le_todas_as_paginas(falso, github):
    falso.repos = [repo(f"p{n}") for n in range(250)]
    falso.arquivos = {(r["full_name"], "requirements.txt") for r in falso.repos}
    assert len(descobrir(github, "ana", Config())) == 250


def test_leitura_e_repetida_quando_o_github_falha(falso, github):
    falso.repos = [repo("bom")]
    falso.arquivos = {("ana/bom", "requirements.txt")}
    falso.falhas = [502, httpx.ConnectError("caiu")]
    assert len(descobrir(github, "ana", Config())) == 1


def test_erro_do_github_nao_vira_projeto_sem_requirements(falso, github):
    falso.falhas = [403]
    with pytest.raises(httpx.HTTPStatusError):
        github.tem_arquivo("ana/bom", "requirements.txt")


def test_config_do_repositorio_e_valida():
    config = carregar(Path(__file__).parents[1] / "checkup.toml")
    assert config.ajuste("hand-gesture-ai").python == "3.11"
    assert config.ajuste("outro") == Ajuste("3.12")


@pytest.mark.parametrize(
    "texto",
    [
        "python = 3.10",  # sem aspas, viraria 3.1
        'python = "3.12; rm -rf /"',
        "ignorar = 'nome'",
        "ignorados = []",
        "[repos.x]\nsistema = ['libgl1; curl mal.example']",
        "[repos.x]\nsistema = ['--allow-unauthenticated']",
        "[repos.x]\nversao = '3.11'",
    ],
)
def test_config_invalida_e_recusada(tmp_path, texto):
    arquivo = tmp_path / "checkup.toml"
    arquivo.write_text(texto, encoding="utf-8")
    with pytest.raises(ConfigInvalida):
        carregar(arquivo)
