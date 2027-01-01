from pathlib import Path

import httpx
import pytest

from checkup.__main__ import main
from checkup.config import Ajuste, Config, ConfigInvalida, carregar, interpretar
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
        {"name": "bom", "repository": "ana/bom", "python": "3.11", "system": "libgl1 ffmpeg"}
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
        "python = '3.9'",  # a etapa de teste usa recursos do 3.10
        "python = ",
        "repos = 1",
        "[repos]\nx = 1",
    ],
)
def test_config_invalida_e_recusada(tmp_path, texto):
    arquivo = tmp_path / "checkup.toml"
    arquivo.write_text(texto, encoding="utf-8")
    with pytest.raises(ConfigInvalida):
        carregar(arquivo)


def test_config_aceita_os_nomes_em_ingles():
    config = interpretar("ignore = ['x']\n[repos.y]\npython = '3.11'\nsystem = ['ffmpeg']", "config")
    assert config == Config(ignorar=frozenset({"x"}), repos={"y": Ajuste("3.11", ("ffmpeg",))})


def test_projeto_sem_issues_serve_quando_o_aviso_vai_para_outro_repositorio(falso, github):
    falso.repos = [repo("sem-issues", has_issues=False)]
    falso.arquivos = {("ana/sem-issues", "requirements.txt")}
    assert descobrir(github, "ana", Config()) == []
    assert len(descobrir(github, "ana", Config(), exigir_issues=False)) == 1


@pytest.fixture
def comando(monkeypatch, github, tmp_path):
    """Roda o comando descobrir como a action, com a configuração em uma variável."""

    def rodar(config=""):
        monkeypatch.setattr("checkup.github.GitHub", lambda token: github)
        monkeypatch.setattr("sys.argv", ["checkup", "descobrir", "--dono", "ana"])
        monkeypatch.setenv("CHECKUP_CONFIG", config)
        monkeypatch.setenv("CHECKUP_IDIOMA", "en")
        monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "saida"))
        return main()

    return rodar


def test_comando_usa_a_configuracao_da_action(falso, comando, tmp_path):
    falso.repos = [repo("a"), repo("b")]
    falso.arquivos = {(r["full_name"], "requirements.txt") for r in falso.repos}
    assert comando("ignore = ['a']") == 0
    assert (tmp_path / "saida").read_text(encoding="utf-8").startswith('projects=[{"name": "b"')


def test_erro_de_configuracao_sai_no_idioma_escolhido(comando):
    with pytest.raises(SystemExit, match="Unknown option"):
        comando("ignored = []")


def test_projetos_demais_para_o_github(falso, comando):
    falso.repos = [repo(f"p{n}") for n in range(257)]
    falso.arquivos = {(r["full_name"], "requirements.txt") for r in falso.repos}
    with pytest.raises(SystemExit, match="256"):
        comando()
