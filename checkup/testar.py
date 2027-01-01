"""Etapa 2: instala um projeto do zero e roda os testes dele.

Executa código que não é desta ferramenta. Por isso não recebe token, usa só a
biblioteca padrão e entrega aos comandos um ambiente com poucas variáveis.
"""

import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from checkup.textos import t

ETAPAS = ("baixar", "instalar", "importar", "testar")
LIMITE_LOG = 6_000
MINUTO = 60

VARIAVEIS_PERMITIDAS = {
    "PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "TEMP", "TMP",
    "SYSTEMROOT", "COMSPEC", "PATHEXT", "USERPROFILE", "LOCALAPPDATA", "APPDATA",
}  # fmt: skip

# Roda dentro do ambiente do projeto e importa cada dependência declarada.
IMPORTAR = r"""
import importlib, re, sys
from importlib.metadata import packages_distributions
def normal(nome): return re.sub(r"[-_.]+", "-", nome).lower()
modulos = {}
for modulo, pacotes in packages_distributions().items():
    if modulo.isidentifier() and not modulo.startswith("_"):
        for pacote in pacotes: modulos.setdefault(normal(pacote), set()).add(modulo)
for linha in open("requirements.txt", encoding="utf-8-sig"):
    achado = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", linha)
    nome = normal(achado[1]) if achado else ""
    if nome not in modulos: continue
    candidatos = sorted(modulos[nome], key=lambda m: (normal(m) != nome, m))
    print("import", candidatos[0], flush=True)
    importlib.import_module(candidatos[0])
"""


class Falhou(Exception):
    def __init__(self, etapa: str, saida: str):
        super().__init__(etapa)
        self.etapa = etapa
        self.saida = saida


def _encerrar(processo: subprocess.Popen) -> None:
    """Encerra o comando e o que ele tiver iniciado."""
    if os.name == "posix":
        try:
            os.killpg(processo.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    else:
        processo.kill()


def rodar(comando: list, pasta: Path, limite: int) -> tuple[int, str]:
    ambiente = {nome: valor for nome, valor in os.environ.items() if nome.upper() in VARIAVEIS_PERMITIDAS}
    ambiente.update(PYTHONUTF8="1", PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_NO_INPUT="1", GIT_TERMINAL_PROMPT="0")
    # A saída vai para um arquivo: um processo esquecido pelo projeto não prende a leitura.
    with tempfile.TemporaryFile() as arquivo:
        processo = subprocess.Popen(
            [str(parte) for parte in comando],
            cwd=pasta,
            env=ambiente,
            stdin=subprocess.DEVNULL,
            stdout=arquivo,
            stderr=subprocess.STDOUT,
            start_new_session=os.name == "posix",
        )
        try:
            codigo = processo.wait(timeout=limite)
            aviso = ""
        except subprocess.TimeoutExpired:
            codigo = -1
            aviso = "\n" + t("tempo_esgotado", minutos=limite // MINUTO)
        _encerrar(processo)
        processo.wait()
        arquivo.seek(0, os.SEEK_END)
        arquivo.seek(max(0, arquivo.tell() - 200_000))
        return codigo, arquivo.read().decode("utf-8", errors="replace") + aviso


def limpar(texto: str, pasta: str = "") -> str:
    texto = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", texto).replace("\r\n", "\n").replace("\r", "\n")
    if pasta:
        texto = texto.replace(pasta, "<pasta>")
    return "".join(c for c in texto if c in "\n\t" or c.isprintable()).strip()


def resumir(saida: str) -> str:
    """A parte do erro que identifica o problema: testes que falharam ou a última linha de erro."""
    linhas = [linha.strip() for linha in saida.splitlines()]
    testes = sorted({linha.split(" - ")[0] for linha in linhas if re.match(r"(FAILED|ERROR) \S+", linha)
                     and ("::" in linha or ".py" in linha)})  # fmt: skip
    if testes:
        return "\n".join(testes[:10])
    for linha in reversed(linhas):
        if re.match(r"(ERROR:|error:|fatal:|Tempo esgotado|Timed out|[\w.]*(Error|Exception|NotFound)\b)", linha):
            return linha[:300]
    return next((linha[:300] for linha in reversed(linhas) if linha), t("sem_saida"))


def _tem_testes(projeto: Path) -> bool:
    pastas = [projeto, projeto / "tests", projeto / "test"]
    return any(next(pasta.glob(padrao), None) for pasta in pastas for padrao in ("test_*.py", "*_test.py"))


def _tentar(url: str, pasta: Path, resultado: dict) -> None:
    def exigir(etapa: str, comando: list, onde: Path, minutos: int, aceitos: tuple = (0,)) -> str:
        print(f"  {etapa}", flush=True)
        codigo, saida = rodar(comando, onde, minutos * MINUTO)
        if codigo not in aceitos:
            raise Falhou(etapa, limpar(saida, str(pasta)))
        return saida

    projeto = pasta / "projeto"
    exigir("baixar", ["git", "clone", "--quiet", "--depth", "1", url, projeto], pasta, 5)
    resultado["commit"] = exigir("baixar", ["git", "rev-parse", "HEAD"], projeto, 1).strip()

    exigir("instalar", [sys.executable, "-m", "venv", pasta / "venv"], pasta, 5)
    python = pasta / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    instalar = [python, "-m", "pip", "install", "--quiet", "--no-cache-dir"]
    try:
        exigir("instalar", [*instalar, "-r", "requirements.txt"], projeto, 25)
        exigir("importar", [python, "-c", IMPORTAR], projeto, 5)
        resultado["testes"] = _tem_testes(projeto)
        if resultado["testes"]:
            desenvolvimento = projeto / "requirements-dev.txt"
            extra = ["-r", "requirements-dev.txt"] if desenvolvimento.exists() else ["pytest"]
            exigir("instalar", [*instalar, *extra], projeto, 10)
            exigir("testar", [python, "-m", "pytest", "-q", "-p", "no:cacheprovider"], projeto, 15)
    finally:
        _, versoes = rodar([python, "-m", "pip", "freeze"], pasta, 2 * MINUTO)
        resultado["versoes"] = limpar(versoes)[:10_000]


def testar(repositorio: str, url: str | None = None, tentativas: int = 2, espera: float = 30) -> dict:
    """Repete uma vez antes de dar o projeto como quebrado: a internet também falha."""
    url = url or f"https://github.com/{repositorio}.git"
    for tentativa in range(1, tentativas + 1):
        resultado = {
            "repositorio": repositorio, "commit": "", "python": ".".join(map(str, sys.version_info[:3])),
            "situacao": "ok", "etapa": "", "resumo": "", "log": "", "versoes": "",
            "testes": False, "tentativas": tentativa,
        }  # fmt: skip
        pasta = Path(tempfile.mkdtemp(prefix="checkup-"))
        try:
            print(f"{repositorio}: tentativa {tentativa}", flush=True)
            _tentar(url, pasta, resultado)
            return resultado
        except Falhou as falha:
            # Não conseguir baixar não diz nada sobre o projeto.
            resultado["situacao"] = "inconclusivo" if falha.etapa == "baixar" else "falhou"
            resultado.update(etapa=falha.etapa, resumo=resumir(falha.saida), log=falha.saida[-LIMITE_LOG:])
            print(f"  falhou em {falha.etapa}: {resultado['resumo']}", flush=True)
        finally:
            shutil.rmtree(pasta, ignore_errors=True)
        if tentativa < tentativas:
            time.sleep(espera)
    return resultado
