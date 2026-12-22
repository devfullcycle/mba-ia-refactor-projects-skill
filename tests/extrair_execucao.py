"""Extrai do log de uma sessão do Claude Code o registro público de uma execução da skill.

Uso: python3 -m tests.extrair_execucao <sessao.jsonl> <projeto 1-3> [--recusa]
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

from tests.original import PROJETOS, RAIZ

DESTINO = RAIZ / "reports" / "execucoes"


def anonimizar(valor):
    if isinstance(valor, str):
        codificada = re.sub(r"[^A-Za-z0-9]", "-", str(RAIZ))  # nome usado em ~/.claude/projects
        for caminho, troca in ((str(RAIZ), "<repo>"), (codificada, "<sessoes>"), (str(Path.home()), "~"), (Path.home().name, "<usuario>")):
            valor = valor.replace(caminho, troca)
        return valor
    if isinstance(valor, list):
        return [anonimizar(v) for v in valor]
    if isinstance(valor, dict):
        return {k: anonimizar(v) for k, v in valor.items()}
    return valor


def eventos(linhas):
    """Textos, ferramentas e respostas do usuário, na ordem em que ocorreram."""
    for linha in linhas:
        registro = json.loads(linha)
        tipo = registro.get("type")
        if tipo not in ("user", "assistant") or registro.get("isMeta"):
            continue
        conteudo = registro["message"].get("content")
        blocos = [{"type": "text", "text": conteudo}] if isinstance(conteudo, str) else conteudo
        for bloco in blocos:
            if bloco["type"] == "text":
                yield {"tipo": "usuario" if tipo == "user" else "texto", "texto": bloco["text"]}
            elif bloco["type"] == "tool_use":
                yield {"tipo": "ferramenta", "ferramenta": bloco["name"], "entrada": bloco["input"]}


def main():
    args = argparse.ArgumentParser()
    args.add_argument("sessao", type=Path)
    args.add_argument("projeto", type=int, choices=PROJETOS)
    args.add_argument("--recusa", action="store_true")
    a = args.parse_args()

    linhas = a.sessao.read_text(encoding="utf-8").splitlines()
    versao = next((r["version"] for r in map(json.loads, linhas) if r.get("version")), None)
    status = subprocess.run(["git", "status", "--short", "--", PROJETOS[a.projeto]],
                            cwd=RAIZ, capture_output=True, text=True, check=True).stdout.splitlines()
    saida = {
        "projeto": a.projeto,
        "claude_code": versao,
        "alteracoes_apos_execucao": status,
        "eventos": [{"n": i, **anonimizar(e)} for i, e in enumerate(eventos(linhas), 1)],
    }
    DESTINO.mkdir(parents=True, exist_ok=True)
    arquivo = DESTINO / f"projeto-{a.projeto}{'-recusa' if a.recusa else ''}.json"
    arquivo.write_text(json.dumps(saida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(arquivo.relative_to(RAIZ), len(saida["eventos"]), "eventos")


if __name__ == "__main__":
    main()
