"""Sobe a versão original e a refatorada de cada projeto e compara as respostas HTTP."""
import hashlib
import http.client
import io
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

from tests.original import COMMIT_ORIGINAL, PROJETOS, RAIZ

CACHE = RAIZ / "tests" / ".cache"
PORTAS = {1: 5000, 2: 3000, 3: 5000}
COMANDOS = {1: [["python", "app.py"]], 2: [["npm", "start"]], 3: [["python", "seed.py"], ["python", "app.py"]]}
IGNORADOS = shutil.ignore_patterns(".git", ".claude", ".env", "node_modules", ".venv", "venv", "__pycache__", "*.db", "instance")
DATA = re.compile(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(\.\d+)?")


def copiar(projeto, versao, destino):
    """Coloca em destino o código 'original' (commit base) ou 'atual' (árvore de trabalho)."""
    if versao == "atual":
        shutil.copytree(RAIZ / PROJETOS[projeto], destino, ignore=IGNORADOS)
        return
    pacote = subprocess.run(["git", "archive", f"{COMMIT_ORIGINAL}:{PROJETOS[projeto]}"],
                            cwd=RAIZ, capture_output=True, check=True).stdout
    destino.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(pacote)) as tar:
        tar.extractall(destino, filter="data")


def preparar_ambiente(projeto, pasta):
    """Instala as dependências uma vez por manifesto e devolve o PATH da aplicação."""
    manifesto = pasta / ("package-lock.json" if projeto == 2 else "requirements.txt")
    chave = hashlib.sha256(manifesto.read_bytes() + sys.version.encode()).hexdigest()[:12]
    ambiente = CACHE / f"{'node' if projeto == 2 else 'venv'}-{chave}"
    pronto = ambiente / ".pronto"
    if not pronto.exists():
        shutil.rmtree(ambiente, ignore_errors=True)
        ambiente.mkdir(parents=True)
        if projeto == 2:
            for nome in ("package.json", "package-lock.json"):
                shutil.copy(pasta / nome, ambiente)
            comandos = [["npm", "ci", "--no-audit", "--no-fund"]]
        else:
            comandos = [[sys.executable, "-m", "venv", str(ambiente)],
                        [str(ambiente / "bin" / "pip"), "install", "-q", "-r", str(manifesto)]]
        for comando in comandos:
            r = subprocess.run(comando, cwd=ambiente, capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(f"falha ao instalar dependências: {r.stdout}{r.stderr}")
        pronto.touch()
    if projeto == 2:
        shutil.copytree(ambiente / "node_modules", pasta / "node_modules", symlinks=True)
        return os.environ["PATH"]
    return f"{ambiente / 'bin'}{os.pathsep}{os.environ['PATH']}"


class Resposta:
    def __init__(self, status, texto):
        self.status, self.texto = status, texto
        try:
            self.json = json.loads(texto)
        except ValueError:
            self.json = None

    def __repr__(self):
        return f"{self.status} {self.texto[:300]}"


class Aplicacao:
    """Uma versão do projeto rodando em pasta temporária, na porta original. Use com `with`."""

    def __init__(self, projeto, versao="atual", env=None, arquivos=None):
        self.projeto, self.versao, self.env, self.arquivos = projeto, versao, env or {}, arquivos or {}
        self.porta = PORTAS[projeto]
        self.processo = None

    def __enter__(self):
        self.temp = tempfile.TemporaryDirectory(prefix="refactor-arch-")
        try:
            self.pasta = Path(self.temp.name) / "app"
            copiar(self.projeto, self.versao, self.pasta)
            for nome, dados in self.arquivos.items():
                (self.pasta / nome).parent.mkdir(exist_ok=True)
                (self.pasta / nome).write_bytes(dados)
            self.path = preparar_ambiente(self.projeto, self.pasta)
            self.arquivo_log = Path(self.temp.name) / "app.log"
            # Um banco recebido pronto não passa pelo seed, que apagaria os dados.
            for comando in [] if self.arquivos else COMANDOS[self.projeto][:-1]:
                self._rodar(comando).wait(60)
            self.iniciar()
        except BaseException:
            self.__exit__()
            raise
        return self

    def _rodar(self, comando):
        # Só o mínimo do ambiente: a aplicação precisa subir sem configuração (PRJ-01).
        env = {"PATH": self.path, "HOME": self.temp.name, "LANG": "C.UTF-8", "PYTHONUNBUFFERED": "1", **self.env}
        with open(self.arquivo_log, "ab") as log:
            return subprocess.Popen(comando, cwd=self.pasta, env=env, stdout=log, stderr=log,
                                    stdin=subprocess.DEVNULL, start_new_session=True)

    def iniciar(self):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", self.porta)) == 0:
                raise RuntimeError(f"a porta {self.porta} já está em uso; encerre o processo que a ocupa")
        self.processo = self._rodar(COMANDOS[self.projeto][-1])
        limite = time.time() + 30
        while time.time() < limite:
            if self.processo.poll() is not None:
                break
            try:
                self.chamar("GET", "/")
                return
            except OSError:
                time.sleep(0.1)
        raise RuntimeError(f"a aplicação não subiu:\n{self.log()}")

    def parar(self):
        if self.processo is None:
            return
        try:
            os.killpg(self.processo.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.processo.wait()
        self.processo = None
        limite = time.time() + 5
        while time.time() < limite:
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1", self.porta)):
                    return
            time.sleep(0.05)

    def __exit__(self, *_):
        self.parar()
        self.temp.cleanup()

    def log(self):
        return self.arquivo_log.read_text(encoding="utf-8", errors="replace")

    def chamar(self, metodo, rota, corpo=None, cabecalhos=None):
        """corpo: objeto vira JSON; bytes são enviados como estão, também com tipo JSON."""
        cabecalhos = dict(cabecalhos or {})
        dados = None
        if corpo is not None:
            dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode()
            cabecalhos.setdefault("Content-Type", "application/json")
        conexao = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=15)
        try:
            conexao.request(metodo, rota, dados, cabecalhos)
            r = conexao.getresponse()
            return Resposta(r.status, r.read().decode("utf-8", "replace"))
        finally:
            conexao.close()


def rodar_casos(projeto, versao, casos, env=None):
    """Envia os casos em ordem. Devolve {nome: resposta} e o log da aplicação."""
    respostas = {}
    with Aplicacao(projeto, versao, env) as app:
        for nome, *requisicao in casos:
            assert nome not in respostas, f"caso repetido: {nome}"
            respostas[nome] = app.chamar(*requisicao)
        return respostas, app.log()


def normalizar(valor, remover=()):
    """Troca o valor das datas, mantendo o formato, e tira os campos sensíveis."""
    if isinstance(valor, dict):
        return {k: normalizar(v, remover) for k, v in valor.items() if k not in remover}
    if isinstance(valor, list):
        return [normalizar(v, remover) for v in valor]
    if isinstance(valor, str):
        return DATA.sub(lambda m: re.sub(r"\d", "0", m.group(0)), valor)
    return valor


def campos(valor):
    """Todos os nomes de campo de uma resposta JSON."""
    if isinstance(valor, dict):
        return set(valor).union(*(campos(v) for v in valor.values()))
    if isinstance(valor, list):
        return set().union(*(campos(v) for v in valor))
    return set()


def fontes(projeto):
    """Arquivos de código do projeto na árvore de trabalho: {caminho relativo: texto}."""
    base = RAIZ / PROJETOS[projeto]
    r = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "--", "."],
                       cwd=base, capture_output=True, text=True, check=True)
    return {a: (base / a).read_text(encoding="utf-8") for a in r.stdout.splitlines()
            if a.endswith((".py", ".js")) and not a.startswith(".claude/") and (base / a).is_file()}
