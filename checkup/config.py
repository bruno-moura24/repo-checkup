"""Lê o checkup.toml e recusa valores que não fazem sentido."""

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

VERSAO_PYTHON = re.compile(r"3\.\d{1,2}")
PACOTE_SISTEMA = re.compile(r"[a-z0-9][a-z0-9+.-]*")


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
        raise ConfigInvalida(f'Versão do Python inválida: {valor!r}. Use texto, como "3.12".')
    return valor


def _lista(valor: object, campo: str) -> list[str]:
    if not isinstance(valor, list) or not all(isinstance(item, str) for item in valor):
        raise ConfigInvalida(f"{campo} precisa ser uma lista de textos.")
    return valor


def _so_conhecidos(dados: dict, conhecidos: set[str], onde: str) -> None:
    if estranhos := set(dados) - conhecidos:
        raise ConfigInvalida(f"Opção desconhecida em {onde}: {', '.join(sorted(estranhos))}")


def carregar(caminho: Path) -> Config:
    dados = tomllib.loads(caminho.read_text(encoding="utf-8"))
    _so_conhecidos(dados, {"python", "ignorar", "repos"}, caminho.name)
    padrao = _python(dados.get("python", "3.12"))

    repos = {}
    for nome, opcoes in dados.get("repos", {}).items():
        _so_conhecidos(opcoes, {"python", "sistema"}, f"repos.{nome}")
        sistema = _lista(opcoes.get("sistema", []), f"repos.{nome}.sistema")
        # Os nomes vão para a linha de comando do apt-get.
        for pacote in sistema:
            if not PACOTE_SISTEMA.fullmatch(pacote):
                raise ConfigInvalida(f"Nome de pacote inválido: {pacote!r}")
        repos[nome] = Ajuste(_python(opcoes.get("python", padrao)), tuple(sistema))

    return Config(padrao, frozenset(_lista(dados.get("ignorar", []), "ignorar")), repos)
