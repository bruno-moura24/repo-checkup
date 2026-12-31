import subprocess
import sys
import time

import pytest

from checkup import testar as modulo
from checkup.testar import IMPORTAR, limpar, resumir, rodar

COMMIT = "a" * 40


@pytest.fixture
def comandos(monkeypatch):
    """Troca os comandos reais por respostas combinadas, na ordem em que a etapa aparece."""
    falhas, vistos = {}, []

    def rodar_falso(comando, pasta, limite):
        texto = " ".join(map(str, comando))
        vistos.append(texto)
        if "clone" in texto:
            projeto = comando[-1]
            (projeto / "tests").mkdir(parents=True)
            (projeto / "tests" / "test_x.py").touch()
        for trecho, respostas in falhas.items():
            if trecho in texto and respostas:
                return respostas.pop(0)
        return 0, COMMIT if "rev-parse" in texto else ""

    monkeypatch.setattr(modulo, "rodar", rodar_falso)
    return falhas, vistos


def test_projeto_saudavel(comandos):
    resultado = modulo.testar("ana/bom", espera=0)
    assert (resultado["situacao"], resultado["commit"], resultado["testes"]) == ("ok", COMMIT, True)
    assert "https://github.com/ana/bom.git" in comandos[1][0]


def test_falha_passageira_nao_vira_aviso(comandos):
    comandos[0]["-r requirements.txt"] = [(1, "ERROR: Connection reset")]
    resultado = modulo.testar("ana/bom", espera=0)
    assert (resultado["situacao"], resultado["tentativas"], resultado["resumo"]) == ("ok", 2, "")


@pytest.mark.parametrize(
    ("trecho", "etapa"), [("-r requirements.txt", "instalar"), ("import importlib", "importar"), ("-m pytest", "testar")]
)
def test_falha_repetida_diz_a_etapa(comandos, trecho, etapa):
    comandos[0][trecho] = [(1, "ValueError: quebrou")] * 2
    resultado = modulo.testar("ana/bom", espera=0)
    assert (resultado["situacao"], resultado["etapa"]) == ("falhou", etapa)
    assert resultado["resumo"] == "ValueError: quebrou"


def test_nao_conseguir_baixar_e_inconclusivo(comandos):
    comandos[0]["clone"] = [(128, "fatal: unable to access")] * 2
    assert modulo.testar("ana/bom", espera=0)["situacao"] == "inconclusivo"


def test_segredos_nao_chegam_ao_projeto(monkeypatch, tmp_path):
    monkeypatch.setenv("GITHUB_TOKEN", "segredo-1")
    monkeypatch.setenv("APP_PRIVATE_KEY", "segredo-2")
    codigo, saida = rodar([sys.executable, "-c", "import os; print(dict(os.environ))"], tmp_path, 30)
    assert codigo == 0 and "PATH" in saida.upper()
    assert "segredo" not in saida


def test_comando_travado_e_encerrado(tmp_path):
    inicio = time.monotonic()
    codigo, saida = rodar([sys.executable, "-c", "import time; print('oi', flush=True); time.sleep(60)"], tmp_path, 2)
    assert codigo != 0 and "oi" in saida and "Tempo esgotado" in saida
    assert time.monotonic() - inicio < 20


def importar(pasta, requisitos):
    (pasta / "requirements.txt").write_text(requisitos, encoding="utf-8")
    return subprocess.run([sys.executable, "-c", IMPORTAR], cwd=pasta, capture_output=True, text=True)


def test_importa_as_dependencias_declaradas(tmp_path):
    feito = importar(tmp_path, "# comentário\nhttpx[http2]>=0.1  # cliente\n-r outro.txt\n\nnao-instalado; python_version<'3'\nPyTest\n")
    assert feito.returncode == 0, feito.stderr
    assert feito.stdout.split() == ["import", "httpx", "import", "pytest"]


def test_dependencia_que_instala_mas_nao_abre(tmp_path):
    # Um módulo quebrado na pasta tem prioridade sobre o instalado.
    (tmp_path / "httpx.py").write_text("raise ImportError('cannot import name X')", encoding="utf-8")
    feito = importar(tmp_path, "httpx")
    assert feito.returncode != 0
    assert resumir(feito.stderr) == "ImportError: cannot import name X"


def test_resumo_lista_os_testes_que_falharam():
    saida = "E   AssertionError: 1\nFAILED tests/test_b.py::test_2 - assert 1\nFAILED tests/test_a.py::test_1\n2 failed in 0.5s"
    assert resumir(saida) == "FAILED tests/test_a.py::test_1\nFAILED tests/test_b.py::test_2"


def test_limpar_tira_cores_e_caminhos():
    assert limpar("\x1b[31mErro\x1b[0m em /tmp/x1/a.py\x00\r\n", "/tmp/x1") == "Erro em <pasta>/a.py"
