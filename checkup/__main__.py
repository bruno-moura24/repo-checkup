"""Linha de comando: python -m checkup descobrir | testar | avisar"""

import argparse
import json
import os
import sys
from pathlib import Path


def _anexar(variavel: str, texto: str) -> None:
    if caminho := os.environ.get(variavel):
        with open(caminho, "a", encoding="utf-8") as arquivo:
            arquivo.write(texto + "\n")


def _descobrir(args: argparse.Namespace) -> int:
    from checkup.config import carregar
    from checkup.descobrir import descobrir
    from checkup.github import GitHub

    repos = descobrir(GitHub(os.environ.get("GITHUB_TOKEN")), args.dono, carregar(args.config))
    lista = json.dumps(repos, ensure_ascii=False)
    print(lista)
    _anexar("GITHUB_OUTPUT", f"repos={lista}")
    return 0


def _testar(args: argparse.Namespace) -> int:
    # Roda no Python do projeto testado, sem as dependências desta ferramenta.
    from checkup.testar import testar

    resultado = testar(args.repositorio)
    pasta = args.saida / f"resultado-{args.repositorio.split('/')[-1]}"
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{args.repositorio}: {resultado['situacao']}")
    return 0


def _avisar(args: argparse.Namespace) -> int:
    from checkup.avisar import avisar, tabela
    from checkup.github import GitHub

    if not args.simular and not (args.autor and os.environ.get("GITHUB_TOKEN")):
        sys.exit("Para alterar issues, informe --autor e GITHUB_TOKEN. Para só ver o resultado, use --simular.")
    repos = json.loads(args.repos.read_text(encoding="utf-8") if args.repos else os.environ["REPOS"])
    github = GitHub(os.environ.get("GITHUB_TOKEN"))
    linhas, completo = avisar(github, repos, args.resultados, args.autor, args.simular)
    texto = tabela(linhas, args.simular)
    print(texto)
    _anexar("GITHUB_STEP_SUMMARY", texto)
    return 0 if completo else 1


def main() -> int:
    for saida in (sys.stdout, sys.stderr):
        saida.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="checkup")
    comandos = parser.add_subparsers(required=True)

    descobrir = comandos.add_parser("descobrir", help="lista os repositórios que serão testados")
    descobrir.add_argument("--dono", default=os.environ.get("GITHUB_REPOSITORY_OWNER"))
    descobrir.add_argument("--config", type=Path, default=Path("checkup.toml"))
    descobrir.set_defaults(func=_descobrir)

    testar = comandos.add_parser("testar", help="instala um repositório do zero e roda os testes")
    testar.add_argument("repositorio", help="dono/nome")
    testar.add_argument("--saida", type=Path, default=Path("resultados"))
    testar.set_defaults(func=_testar)

    avisar = comandos.add_parser("avisar", help="abre, atualiza ou fecha as issues")
    avisar.add_argument("--repos", type=Path, help="lista gerada por descobrir (padrão: variável REPOS)")
    avisar.add_argument("--resultados", type=Path, default=Path("resultados"))
    avisar.add_argument("--autor", help="login do GitHub App, como repo-checkup[bot]")
    avisar.add_argument("--simular", action="store_true", help="mostra o que faria, sem alterar nada")
    avisar.set_defaults(func=_avisar)

    args = parser.parse_args()
    if "dono" in args and not args.dono:
        parser.error("informe --dono")
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
