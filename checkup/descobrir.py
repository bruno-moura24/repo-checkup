"""Etapa 1: escolhe quais repositórios serão testados."""

from checkup.config import Config
from checkup.github import GitHub


def descobrir(github: GitHub, dono: str, config: Config, exigir_issues: bool = True) -> list[dict]:
    escolhidos = []
    for repo in github.repositorios(dono):
        if repo["private"] or repo["fork"] or repo["archived"] or repo["name"] in config.ignorar:
            continue
        if repo["language"] != "Python" or (exigir_issues and not repo["has_issues"]):
            continue
        if not github.tem_arquivo(repo["full_name"], "requirements.txt"):
            continue
        ajuste = config.ajuste(repo["name"])
        escolhidos.append(
            {
                "name": repo["name"],
                "repository": repo["full_name"],
                "python": ajuste.python,
                "system": " ".join(ajuste.sistema),
            }
        )
    return escolhidos
