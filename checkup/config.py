"""Lê o checkup.toml e recusa valores que não fazem sentido."""

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from checkup.textos import t

VERSAO_PYTHON = re.compile(r"3\.[1-9]\d")
PACOTE_SISTEMA = re.compile(r"[a-z0-9][a-z0-9+.-]*")
EM_INGLES = {"ignore": "ignorar", "system": "sistema"}


class ConfigInvalida(ValueError):
    pass


@dataclass(frozen=True)
class Ajuste:
    python: str
    sistema: tuple[str, ...] = ()


@dataclass(frozen=True)
class Config:
    python: str = "3.12"
    ignorar: frozenset[str] = frozenset()
    repos: dict[str, Ajuste] = field(default_factory=dict)

    def ajuste(self, nome: str) -> Ajuste:
        return self.repos.get(nome, Ajuste(self.python))


def _python(valor: object) -> str:
    if not isinstance(valor, str) or not VERSAO_PYTHON.fullmatch(valor):
        raise ConfigInvalida(t("config_python", valor=repr(valor)))
    return valor


def _lista(valor: object, campo: str) -> list[str]:
    if not isinstance(valor, list) or not all(isinstance(item, str) for item in valor):
        raise ConfigInvalida(t("config_lista", campo=campo))
    return valor


def _opcoes(dados: object, conhecidas: set[str], onde: str) -> dict:
    """Confere os nomes e traduz os que também existem em inglês."""
    if not isinstance(dados, dict):
        raise ConfigInvalida(t("config_tabela", campo=onde))
    traduzidas = {EM_INGLES.get(nome, nome): valor for nome, valor in dados.items()}
    if estranhas := set(traduzidas) - conhecidas:
        raise ConfigInvalida(t("config_desconhecida", onde=onde, opcoes=", ".join(sorted(estranhas))))
    return traduzidas


def carregar(caminho: Path) -> Config:
    return interpretar(caminho.read_text(encoding="utf-8"), caminho.name)


def interpretar(texto: str, origem: str) -> Config:
    try:
        dados = tomllib.loads(texto)
    except tomllib.TOMLDecodeError as erro:
        raise ConfigInvalida(t("config_ilegivel", erro=erro)) from erro
    dados = _opcoes(dados, {"python", "ignorar", "repos"}, origem)
    padrao = _python(dados.get("python", "3.12"))

    repos = {}
    ajustes = dados.get("repos", {})
    if not isinstance(ajustes, dict):
        raise ConfigInvalida(t("config_tabela", campo="repos"))
    for nome, opcoes in ajustes.items():
        opcoes = _opcoes(opcoes, {"python", "sistema"}, f"repos.{nome}")
        sistema = _lista(opcoes.get("sistema", []), f"repos.{nome}.sistema")
        # Os nomes vão para a linha de comando do apt-get.
        for pacote in sistema:
            if not PACOTE_SISTEMA.fullmatch(pacote):
                raise ConfigInvalida(t("config_pacote", valor=repr(pacote)))
        repos[nome] = Ajuste(_python(opcoes.get("python", padrao)), tuple(sistema))

    return Config(padrao, frozenset(_lista(dados.get("ignorar", []), "ignorar")), repos)
