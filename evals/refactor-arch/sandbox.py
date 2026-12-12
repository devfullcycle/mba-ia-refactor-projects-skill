"""Executa comandos dentro do bubblewrap, com rede própria e saída só por um proxy com allowlist.

O código avaliado (gerado por IA) nunca enxerga o home do usuário nem os serviços locais. Como cada
sandbox tem o seu loopback, as portas 3000/5000 nunca conflitam com programas da máquina.
"""
import os
import shutil
import signal
import socket
import subprocess
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROXY_PORT = 18080
ALLOWED_HOSTS = (
    "anthropic.com", "claude.com", "claude.ai",
    "pypi.org", "pythonhosted.org",
    "npmjs.org", "nodejs.org",
    "github.com", "githubusercontent.com",  # binários pré-compilados do sqlite3
)
ETC = ("ssl", "pki", "ca-certificates", "ca-certificates.conf", "passwd", "group", "nsswitch.conf",
       "hosts", "ld.so.cache", "ld.so.conf", "ld.so.conf.d", "alternatives", "localtime", "mime.types")


def _allowed(host):
    return any(host == h or host.endswith("." + h) for h in ALLOWED_HOSTS)


def _pump(src, dst):
    try:
        while data := src.recv(65536):
            dst.sendall(data)
    except OSError:
        pass
    finally:
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass


class Proxy:
    """Proxy HTTP CONNECT em um socket unix, fora do sandbox."""

    def __init__(self):
        self.dir = tempfile.mkdtemp(prefix="evalproxy-")
        self.path = f"{self.dir}/proxy.sock"
        self.denied = set()
        self._srv = socket.socket(socket.AF_UNIX)
        self._srv.bind(self.path)
        self._srv.listen(64)
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        while True:
            try:
                conn, _ = self._srv.accept()
            except OSError:
                return
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn):
        with conn:
            try:
                head = b""
                while b"\r\n\r\n" not in head and len(head) < 65536:
                    chunk = conn.recv(4096)
                    if not chunk:
                        return
                    head += chunk
                head, rest = head.split(b"\r\n\r\n", 1)
                method, target = head.split(b"\r\n")[0].decode("latin1").split(" ")[:2]
                host, _, port = target.rpartition(":")
                if method != "CONNECT" or port != "443" or not _allowed(host):
                    self.denied.add(target)
                    conn.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
                    return
                with socket.create_connection((host, 443), timeout=30) as up:
                    up.settimeout(None)
                    conn.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
                    if rest:
                        up.sendall(rest)
                    t = threading.Thread(target=_pump, args=(conn, up), daemon=True)
                    t.start()
                    _pump(up, conn)
                    t.join()
            except (OSError, ValueError):
                return

    def close(self):
        self._srv.close()
        shutil.rmtree(self.dir, ignore_errors=True)


def node_root():
    """Diretório real de instalação do Node (resolve shims de asdf/nvm)."""
    out = subprocess.run(["node", "-p", "process.execPath"], capture_output=True, text=True, check=True)
    return Path(out.stdout.strip()).resolve().parent.parent


def claude_binary():
    found = shutil.which("claude")
    if not found:
        raise SystemExit("Não encontrei o comando `claude` no PATH.")
    return Path(found).resolve()


def run(cmd, work, cwd="/work", env=None, proxy=None, timeout=600, stdout=None, with_claude=False):
    """Roda `cmd` com `work` montado em /work (única área gravável). Sem `proxy`, não há rede externa.

    Devolve (código, saída). O código é 124 se o tempo esgotar.
    """
    args = ["bwrap", "--die-with-parent", "--new-session", "--unshare-all", "--clearenv",
            "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin", "--symlink", "usr/bin", "/sbin",
            "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
            "--bind", str(work), "/work",
            "--ro-bind", str(node_root()), "/opt/node",
            # Só os scripts auxiliares: os casos (gabarito) não podem ficar visíveis no sandbox.
            "--ro-bind", str(HERE / "bridge.py"), "/opt/eval/bridge.py",
            "--ro-bind", str(HERE / "probe.py"), "/opt/eval/probe.py"]
    for name in ETC:
        args += ["--ro-bind-try", f"/etc/{name}", f"/etc/{name}"]
    path = "/work/home/venv/bin:/opt/node/bin:/usr/bin"
    if with_claude:
        args += ["--ro-bind", str(claude_binary()), "/opt/claude/claude"]
        path = "/opt/claude:" + path
    variables = {"PATH": path, "HOME": "/work/home", "LANG": "C.UTF-8", "TERM": "dumb",
                 "PYTHONDONTWRITEBYTECODE": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1", **(env or {})}
    if proxy:
        url = f"http://127.0.0.1:{PROXY_PORT}"
        for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
            variables[key] = url
        variables["NO_PROXY"] = variables["no_proxy"] = "localhost,127.0.0.1,::1"
        args += ["--ro-bind", proxy.path, "/opt/eval/proxy.sock"]
        cmd = ["/usr/bin/python3", "-I", "/opt/eval/bridge.py", str(PROXY_PORT), *cmd]
    for key, value in variables.items():
        args += ["--setenv", key, value]
    args += ["--chdir", cwd, "--", *cmd]

    proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=stdout or subprocess.PIPE,
                            stderr=subprocess.STDOUT if stdout is None else subprocess.PIPE,
                            text=True, errors="replace", start_new_session=True)
    try:
        out, err = proc.communicate(timeout=timeout)
        return proc.returncode, (out or "") + (err or "")
    except BaseException as exc:
        try:
            os.killpg(proc.pid, signal.SIGKILL)  # o namespace de PIDs derruba todo o resto
        except ProcessLookupError:
            pass
        proc.communicate()
        if isinstance(exc, subprocess.TimeoutExpired):
            return 124, f"tempo esgotado ({timeout}s)"
        raise
