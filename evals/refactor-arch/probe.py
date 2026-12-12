"""Roda dentro do sandbox, sem internet: sobe a aplicação, faz as requisições do caso e grava o resultado.

Uso: probe.py <plano.json> <saida.json>   (cwd = raiz do projeto)
Não julga nada: só registra o que aconteceu. O julgamento fica em graders.py.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

plan = json.load(open(sys.argv[1]))
base = f"http://127.0.0.1:{plan['port']}"
saved = {}


def request(method, path, body=None, raw=None, token=None, timeout=15):
    data = raw.encode() if raw is not None else None if body is None else json.dumps(body).encode()
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(base + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status, text = resp.status, resp.read().decode(errors="replace")
    except urllib.error.HTTPError as err:
        status, text = err.code, err.read().decode(errors="replace")
    except Exception as err:  # conexão recusada, reset, timeout
        return {"status": None, "error": f"{type(err).__name__}: {err}", "text": "", "json": None}
    try:
        parsed = json.loads(text)
    except ValueError:
        parsed = None
    return {"status": status, "text": text, "json": parsed}


def request_item(item):
    """`token` do caso: false = anônimo; texto = esse valor; ausente = credencial válida.

    A credencial válida é o JWT do login, se o caso já guardou um em `jwt`, ou o token de admin. Quais rotas usam
    cada um depende das decisões da Fase 2, então um 401/403 com o JWT é repetido com o token de admin.
    """
    token = item.get("token", True)
    tokens = [token] if token is not True else [t for t in (saved.get("jwt"), plan["admin_token"]) if t]
    for value in tokens:
        resp = request(item["method"], fill(item["path"]), fill(item.get("body")), item.get("raw"), value)
        if resp["status"] not in (401, 403):
            break
    return resp


def dig(value, dotted):
    for part in dotted.split("."):
        try:
            value = value[int(part)] if isinstance(value, list) else value[part]
        except (KeyError, IndexError, ValueError, TypeError):
            return None
    return value


def fill(value):
    """Troca "{nome}" pelos valores guardados; mantém o tipo quando o texto é só a variável."""
    if isinstance(value, dict):
        return {k: fill(v) for k, v in value.items()}
    if isinstance(value, list):
        return [fill(v) for v in value]
    if isinstance(value, str):
        whole = re.fullmatch(r"\{(\w+)\}", value)
        if whole and whole[1] in saved:
            return saved[whole[1]]
        return re.sub(r"\{(\w+)\}", lambda m: str(saved.get(m[1], m[0])), value)
    return value


result = {"setup": [], "booted": False, "responses": {}}
env = {**os.environ, "ADMIN_TOKEN": plan["admin_token"]}
for cmd in plan.get("setup", []):
    if not os.path.exists(cmd[-1]):
        result["setup"].append({"cmd": cmd, "skipped": True})
        continue
    done = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
    result["setup"].append({"cmd": cmd, "code": done.returncode, "tail": (done.stdout + done.stderr)[-1500:]})

log = open("/tmp/app.log", "w+")
app = subprocess.Popen(plan["start"], env=env, stdout=log, stderr=subprocess.STDOUT)
deadline = time.time() + 45
while time.time() < deadline and app.poll() is None:
    if request("GET", plan["ready"], timeout=3)["status"] is not None:
        result["booted"] = True
        break
    time.sleep(0.3)

if result["booted"]:
    for item in plan["requests"]:
        resp = request_item(item)
        for name, where in item.get("save", {}).items():
            found = dig(resp["json"], where)
            if found is not None:
                saved[name] = found
        resp["text"] = resp["text"][:20000]
        result["responses"][item["id"]] = resp

log.seek(0)
result["log_tail"] = log.read()[-4000:]
json.dump(result, open(sys.argv[2], "w"), ensure_ascii=False)
