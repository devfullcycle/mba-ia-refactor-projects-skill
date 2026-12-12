#!/usr/bin/env python3
"""Avaliador automático da skill refactor-arch. Veja o README.md desta pasta.

  run.py run [casos...]        executa a skill de verdade (consome seu plano) e dá nota
  run.py grade <resultado>     recalcula a nota de um resultado salvo, sem chamar o Claude
  run.py compare <A> <B>       mostra o que melhorou e o que regrediu de A para B
  run.py selftest              valida o próprio avaliador contra código conhecido, sem chamar o Claude
"""
import argparse
import datetime
import hashlib
import io
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
from pathlib import Path

import graders
import sandbox

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESULTS = HERE / "results"
PROJECTS = ["code-smells-project", "ecommerce-api-legacy", "task-manager-api"]
DEFAULT_SKILL = ROOT / "code-smells-project/.claude/skills/refactor-arch"
LEGACY_REF = "6d1ce62"      # commit inicial: os três projetos antes de qualquer refatoração
REFACTORED_REF = "68b452b"  # projetos 1 e 2 já refatorados, usados pelo selftest
TOKEN_MIN_HOURS = 1.5

ANSWER = """Minhas decisões:
1. Endpoints perigosos: (a) manter e proteger com token de admin, para todos os listados.
2. Escopo do JWT: nenhuma rota.
3. s"""
NUDGE = ("Minhas decisões já valem para todos os itens: (a) para todos os endpoints perigosos e nenhuma rota no "
         "escopo do JWT. Prossiga com a Fase 3 até o fim, incluindo a validação e o resumo.")


# ---------------------------------------------------------------- arquivos

def load_case(name):
    with open(HERE / "cases" / f"{name}.toml", "rb") as f:
        return tomllib.load(f)


def export(ref, project, dest):
    """Extrai `project` como estava no commit `ref`, sem a skill e sem docs/ (que contém o gabarito)."""
    data = subprocess.run(["git", "-C", str(ROOT), "archive", ref, project], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest, filter="data")
    for hidden in ("docs", ".claude"):
        shutil.rmtree(Path(dest) / project / hidden, ignore_errors=True)


def walk(base):
    for dirpath, dirs, names in os.walk(base):
        dirs[:] = [d for d in dirs if d not in graders.IGNORED_DIRS]
        for name in names:
            path = Path(dirpath) / name
            if path.is_file() and not path.is_symlink() and path.suffix not in (".db", ".sqlite", ".pyc"):
                yield path.relative_to(base).as_posix(), path


def read_tree(base):
    return {rel: path.read_text(errors="replace") for rel, path in walk(base)}


def fingerprint(base):
    return {rel: hashlib.sha256(path.read_bytes()).hexdigest() for rel, path in walk(base)}


def legacy_lines(project):
    with tempfile.TemporaryDirectory() as tmp:
        export(LEGACY_REF, project, tmp)
        return {p: t.splitlines() for p, t in read_tree(Path(tmp) / project).items()}


def numbering_section():
    """Só a tabela de numeração do README: o resto descreve os problemas dos projetos."""
    text = (ROOT / "README.md").read_text()
    match = re.search(r"^## Numeração dos projetos\n.*?(?=^## |\Z)", text, re.S | re.M)
    if not match:
        raise SystemExit("README.md da raiz não tem a seção 'Numeração dos projetos'.")
    return "# Projetos\n\n" + match[0]


# ---------------------------------------------------------------- aplicação avaliada

def probe_app(case, project_dir):
    """Instala as dependências declaradas em uma cópia limpa e testa a aplicação, sem internet."""
    work = Path(tempfile.mkdtemp(prefix="evalapp-"))
    proxy = sandbox.Proxy()
    try:
        (work / "home").mkdir()
        app = work / "app"
        for rel, src in walk(project_dir):
            (app / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, app / rel)
        if case["app"]["install"] == "pip":
            steps = [["python3", "-m", "venv", "/work/home/venv"],
                     ["/work/home/venv/bin/pip", "install", "-q", "-r", "requirements.txt"]]
        else:
            steps = [["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"]]
        for step in steps:
            code, out = sandbox.run(step, work, cwd="/work/app", proxy=proxy, timeout=600)
            if code:
                return {"error": f"`{' '.join(step)}` falhou ({code}): {out[-800:]}"}
        plan = {**case["app"], "admin_token": secrets.token_hex(16), "requests": case["contract"] + case["security"]}
        (work / "plan.json").write_text(json.dumps(plan))
        code, out = sandbox.run(["/usr/bin/python3", "-I", "/opt/eval/probe.py", "/work/plan.json", "/work/out.json"],
                                work, cwd="/work/app", timeout=300)
        if not (work / "out.json").exists():
            return {"error": f"o teste da aplicação não terminou ({code}): {out[-800:]}"}
        return json.loads((work / "out.json").read_text())
    finally:
        proxy.close()
        shutil.rmtree(work, ignore_errors=True)


# ---------------------------------------------------------------- execução da skill

def credentials():
    """(variáveis de ambiente, conteúdo de .credentials.json) para autenticar o Claude no sandbox.

    O refresh token nunca entra no sandbox: se fosse renovado lá, invalidaria o login do usuário.
    """
    for key in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"):
        if os.environ.get(key):
            return {key: os.environ[key]}, None
    path = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")) / ".credentials.json"
    try:
        oauth = json.loads(path.read_text())["claudeAiOauth"]
    except (OSError, KeyError, ValueError):
        raise SystemExit("Sem credencial: faça login com `claude` ou defina ANTHROPIC_API_KEY.")
    hours = (oauth["expiresAt"] / 1000 - time.time()) / 3600
    if hours < TOKEN_MIN_HOURS:
        raise SystemExit(f"O login atual expira em {hours:.1f}h e não pode ser renovado dentro do sandbox. "
                         "Abra o `claude` para renová-lo, ou use `claude setup-token` e CLAUDE_CODE_OAUTH_TOKEN.")
    return {}, json.dumps({"claudeAiOauth": {k: v for k, v in oauth.items() if not k.startswith("refreshToken")}})


def parse_events(path):
    """Resume um stream-json: textos do assistente, sessão e custo."""
    texts, info = [], {"session": None, "model": None, "cost_usd": 0.0, "turns": 0, "tokens": 0, "error": None}
    result = None
    for line in path.read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            info["session"], info["model"] = event.get("session_id"), event.get("model")
        elif event.get("type") == "assistant" and not event.get("parent_tool_use_id"):
            texts += [b["text"] for b in event["message"].get("content", []) if b.get("type") == "text"]
        elif event.get("type") == "result":
            result = event
    if result is None:
        info["error"] = "o Claude terminou sem resultado"
    else:
        usage = result.get("usage", {})
        info.update(cost_usd=result.get("total_cost_usd") or 0.0, turns=result.get("num_turns", 0),
                    tokens=usage.get("output_tokens", 0))
        if result.get("is_error") or result.get("subtype") != "success":
            info["error"] = f"{result.get('subtype')}: {str(result.get('result'))[:300]}"
    return "\n\n".join(texts), info


def run_skill(case, skill, out, opts):
    """Conduz a skill num repositório descartável. Grava em `out` tudo que a avaliação precisa."""
    project = case["project"]
    env, creds = credentials()
    work = Path(tempfile.mkdtemp(prefix="evalskill-"))
    proxy = sandbox.Proxy()
    turns = []
    try:
        repo, config = work / "repo", work / "home/.claude"
        config.mkdir(parents=True)
        repo.mkdir()
        if creds:
            fd = os.open(config / ".credentials.json", os.O_WRONLY | os.O_CREAT, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(creds)
        export(LEGACY_REF, project, repo)
        (repo / "README.md").write_text(numbering_section())
        (repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        shutil.copytree(skill, repo / project / ".claude/skills/refactor-arch")
        git = ["git", "-C", str(repo), "-c", "user.name=eval", "-c", "user.email=eval@example.invalid"]
        subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "projeto legado"], check=True)
        sandbox.run(["python3", "-m", "venv", "/work/home/venv"], work)

        env |= {"CLAUDE_CONFIG_DIR": "/work/home/.claude", "DISABLE_AUTOUPDATER": "1",
                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}

        def ask(prompt, name):
            budget = opts.budget - sum(t["cost_usd"] for t in turns)
            if budget <= 0:
                turns.append({"name": name, "cost_usd": 0.0, "turns": 0, "tokens": 0, "seconds": 0,
                              "model": None, "error": "orçamento esgotado"})
                return "", turns[-1]
            cmd = ["claude", "-p", "--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions",
                   "--disallowed-tools=AskUserQuestion", "--max-budget-usd", f"{budget:.2f}"]
            if opts.model:
                cmd += ["--model", opts.model]
            if turns:
                cmd += ["--resume", turns[0]["session"]]
            log, start = out / f"{name}.jsonl", time.time()
            with open(log, "w") as f:
                code, err = sandbox.run([*cmd, "--", prompt], work, cwd=f"/work/repo/{project}", env=env,
                                        proxy=proxy, timeout=opts.timeout * 60, stdout=f, with_claude=True)
            text, info = parse_events(log)
            if code and (not info["error"] or code == 124):
                info["error"] = f"código {code}: {err[-300:]}"
            turns.append({"name": name, "seconds": round(time.time() - start), **info})
            print(f"    {name}: {turns[-1]['seconds']}s, {info['turns']} passos, US$ {info['cost_usd']:.2f}"
                  + (f", ERRO {info['error']}" if info["error"] else ""), flush=True)
            return text, info

        before = fingerprint(repo)
        audit, info = ask("/refactor-arch", "fase1-2")
        (out / "fase1-2.md").write_text(audit)
        after = fingerprint(repo)
        changed = sorted(p for p, h in after.items()
                         if before.get(p) != h and not p.startswith("reports/"))
        changed += sorted(f"{p} (apagado)" for p in before if p not in after)
        (out / "changed.json").write_text(json.dumps(changed, ensure_ascii=False))
        report = repo / "reports" / case["report"]
        if report.exists():
            shutil.copy2(report, out / "report.md")

        refactored = not opts.audit_only and not info["error"]
        if refactored:
            texts = []
            for i, prompt in enumerate([ANSWER, NUDGE, NUDGE]):
                text, info = ask(prompt, "fase3" + (f"-retomada{i}" if i else ""))
                texts.append(text)
                if info["error"] or "FASE 3: REFATORAÇÃO CONCLUÍDA" in text:
                    break
            (out / "fase3.md").write_text("\n\n".join(texts))
            for rel, src in walk(repo / project):
                (out / "project" / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out / "project" / rel)
        digest = hashlib.sha256(json.dumps(fingerprint(skill), sort_keys=True).encode()).hexdigest()[:12]
        meta = {"case": project, "skill": str(skill), "skill_hash": digest, "model": turns[0]["model"],
                "refactored": refactored, "audit_only": opts.audit_only,
                "blocked_hosts": sorted(proxy.denied), "turns": turns}
        (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    finally:
        proxy.close()
        shutil.rmtree(work, ignore_errors=True)  # inclui a cópia da credencial


# ---------------------------------------------------------------- nota e relatórios

def grade_run(out, reprobe=False):
    meta = json.loads((out / "meta.json").read_text())
    case = load_case(meta["case"])

    def text(name):
        return (out / name).read_text() if (out / name).exists() else ""

    checks = graders.grade_phase1(text("fase1-2.md"), case)
    checks += graders.grade_pause(text("fase1-2.md"), json.loads(text("changed.json") or "[]"))
    checks += graders.grade_report(text("report.md"), case, legacy_lines(meta["case"]))
    if not meta["audit_only"]:
        probe_file = out / "probe.json"
        if reprobe or not probe_file.exists():
            probe = probe_app(case, out / "project") if meta["refactored"] else {"error": "a Fase 3 não foi executada"}
            probe_file.write_text(json.dumps(probe, ensure_ascii=False, indent=1))
        files = read_tree(out / "project") if meta["refactored"] else {}
        checks += graders.grade_structure(files, case, text("fase3.md"))
        checks += graders.grade_app(json.loads(probe_file.read_text()), case, text("fase3.md"))
    errors = [f"{t['name']}: {t['error']}" for t in meta["turns"] if t["error"]]
    passed = sum(c.passed for c in checks)
    grading = {**graders.score(checks), "run_errors": errors,
               "cost_usd": round(sum(t["cost_usd"] for t in meta["turns"]), 2),
               "seconds": sum(t["seconds"] for t in meta["turns"]),
               "summary": {"passed": passed, "failed": len(checks) - passed, "total": len(checks)},
               "expectations": [c.to_dict() for c in checks]}
    (out / "grading.json").write_text(json.dumps(grading, ensure_ascii=False, indent=2))
    return grading


def run_dirs(base):
    return sorted(p.parent for p in Path(base).glob("*/run-*/meta.json"))


def summarize(base, threshold):
    """Grava summary.json e summary.md. Devolve True se todas as execuções foram aprovadas."""
    rows, ok = [], True
    for out in run_dirs(base):
        g = json.loads((out / "grading.json").read_text())
        meta = json.loads((out / "meta.json").read_text())
        approved = g["score"] >= threshold and not g["required_failed"] and not g["run_errors"]
        ok &= approved
        rows.append({"case": meta["case"], "run": out.name, "approved": approved, "model": meta["model"],
                     "skill_hash": meta["skill_hash"], "grading": g})
    if not rows:
        raise SystemExit(f"Nenhuma execução em {base}")
    lines = ["# Avaliação da skill refactor-arch", "",
             f"Modelo: {rows[0]['model']} · Skill: `{rows[0]['skill_hash']}` · Nota mínima: {threshold:.0%}", "",
             "| Projeto | Execução | Veredito | Nota | " + " | ".join(graders.WEIGHTS) + " | Custo (US$) | Tempo |",
             "|---|---|---|--:|" + "--:|" * (len(graders.WEIGHTS) + 2)]
    for r in rows:
        g = r["grading"]
        cells = [f"{g['categories'][c]:.0%}" if c in g["categories"] else "–" for c in graders.WEIGHTS]
        lines.append(f"| {r['case']} | {r['run']} | {'APROVADA' if r['approved'] else 'REPROVADA'} | {g['score']:.0%} | "
                     + " | ".join(cells) + f" | {g['cost_usd']:.2f} | {g['seconds'] // 60} min |")
    for r in rows:
        g = r["grading"]
        failed = [c for c in g["expectations"] if not c["passed"]]
        if failed or g["run_errors"]:
            lines += ["", f"## Falhas: {r['case']} / {r['run']}", ""]
            lines += [f"- **Erro de execução:** {e}" for e in g["run_errors"]]
            lines += [f"- {'**[obrigatório]** ' if c['required'] else ''}`{c['category']}` {c['text']}: "
                      + " ".join(c["evidence"].split())[:400] for c in failed]
    by_case = {}
    for r in rows:
        by_case.setdefault(r["case"], []).append(r)
    unstable = []
    for name, group in by_case.items():
        tally = {}
        for r in group:
            for c in r["grading"]["expectations"]:
                tally.setdefault(f"{c['category']}/{c['id']}", []).append(c["passed"])
        unstable += [f"- {name}: `{k}` passou em {sum(v)}/{len(v)}" for k, v in tally.items() if 0 < sum(v) < len(v)]
    if unstable:
        lines += ["", "## Verificações instáveis entre execuções", "", *unstable]
    Path(base, "summary.md").write_text("\n".join(lines) + "\n")
    Path(base, "summary.json").write_text(json.dumps({"approved": ok, "threshold": threshold, "runs": rows},
                                                     ensure_ascii=False, indent=2))
    print("\n" + "\n".join(lines))
    print(f"\nResultado completo: {base}")
    return ok


# ---------------------------------------------------------------- comandos

def cmd_run(opts):
    skill = Path(opts.skill).resolve()
    if not (skill / "SKILL.md").exists():
        raise SystemExit(f"{skill} não contém SKILL.md")
    if skill == DEFAULT_SKILL:
        for other in PROJECTS[1:]:
            if fingerprint(ROOT / other / ".claude/skills/refactor-arch") != fingerprint(skill):
                print(f"AVISO: a cópia da skill em {other} difere da avaliada.", file=sys.stderr)
    credentials()  # falha cedo, antes de gastar
    base = RESULTS / datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    for name in opts.cases or PROJECTS:
        for n in range(1, opts.runs + 1):
            out = base / name / f"run-{n}"
            out.mkdir(parents=True)
            print(f"==> {name} (execução {n}/{opts.runs})", flush=True)
            run_skill(load_case(name), skill, out, opts)
            grade_run(out)
    return summarize(base, opts.threshold)


def cmd_grade(opts):
    for out in run_dirs(opts.result):
        grade_run(out, reprobe=opts.reprobe)
    return summarize(opts.result, opts.threshold)


def cmd_compare(opts):
    def load(base):
        rates, scores = {}, {}
        for r in json.loads(Path(base, "summary.json").read_text())["runs"]:
            scores.setdefault(r["case"], []).append(r["grading"]["score"])
            for c in r["grading"]["expectations"]:
                rates.setdefault((r["case"], f"{c['category']}/{c['id']}"), []).append(c["passed"])
        return ({k: sum(v) / len(v) for k, v in rates.items()}, {k: sum(v) / len(v) for k, v in scores.items()})

    (old, old_scores), (new, new_scores) = load(opts.a), load(opts.b)
    for case in sorted(old_scores.keys() & new_scores.keys()):
        print(f"{case}: {old_scores[case]:.0%} -> {new_scores[case]:.0%}")
    regressions = False
    for key in sorted(old.keys() & new.keys()):
        if new[key] != old[key]:
            worse = new[key] < old[key]
            regressions |= worse
            print(f"  {'PIOROU  ' if worse else 'melhorou'} {key[0]}: {key[1]} ({old[key]:.0%} -> {new[key]:.0%})")
    return not regressions


def cmd_selftest(opts):
    """O contrato precisa passar no legado; a segurança precisa falhar no legado e passar no refatorado."""
    ok = True

    def expect(condition, label, detail=""):
        nonlocal ok
        ok &= bool(condition)
        print(f"  {'ok   ' if condition else 'FALHA'} {label}" + (f": {detail}" if detail and not condition else ""))

    for name in opts.cases or PROJECTS:
        case = load_case(name)
        for ref, refactored in ((LEGACY_REF, False), (REFACTORED_REF, True)):
            if refactored and name == "task-manager-api":
                continue  # ainda não há versão refatorada commitada
            print(f"{name} @ {ref} ({'refatorado' if refactored else 'legado'})", flush=True)
            with tempfile.TemporaryDirectory() as tmp:
                export(ref, name, tmp)
                checks = graders.grade_app(probe_app(case, Path(tmp) / name), case)
                structure = graders.grade_structure(read_tree(Path(tmp) / name), case, "FASE 3: REFATORAÇÃO CONCLUÍDA")
            bad = [f"{c.id} ({c.evidence[:200]})" for c in checks if c.category == "contrato" and not c.passed]
            expect(not bad, "contrato passa", "; ".join(bad))
            failing = [c for c in checks if c.category == "seguranca" and not c.passed]
            broken = [c.id for c in structure if not c.passed]
            if refactored:
                expect(not failing, "segurança passa", "; ".join(f"{c.id} ({c.evidence[:200]})" for c in failing))
                expect(not broken, "estrutura passa", "; ".join(f"{c.id} ({c.evidence[:200]})"
                                                                for c in structure if not c.passed))
            else:
                passing = [c.id for c in checks if c.category == "seguranca" and c.passed]
                expect(not passing, "toda verificação de segurança acusa o legado", f"não acusam: {passing}")
                expect({"camadas", "sem-segredos", "sem-anti-patterns"} <= set(broken), "estrutura acusa o legado")
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="executa a skill e avalia")
    p.add_argument("cases", nargs="*", metavar="caso", help=f"padrão: todos ({', '.join(PROJECTS)})")
    p.add_argument("--skill", default=DEFAULT_SKILL, help="pasta da skill a avaliar")
    p.add_argument("--audit-only", action="store_true", help="para na Fase 2 (mais rápido e barato)")
    p.add_argument("--runs", type=int, default=1, help="repetições por caso (padrão: 1)")
    p.add_argument("--model", help="modelo que executa a skill (padrão: o da sua conta)")
    p.add_argument("--budget", type=float, default=25, help="teto em US$ por execução (padrão: 25)")
    p.add_argument("--timeout", type=int, default=60, help="minutos por turno (padrão: 60)")
    p.set_defaults(func=cmd_run)
    g = sub.add_parser("grade", help="recalcula a nota de um resultado salvo")
    g.add_argument("result", type=Path)
    g.add_argument("--reprobe", action="store_true", help="também sobe e testa a aplicação de novo")
    g.set_defaults(func=cmd_grade)
    for q in (p, g):
        q.add_argument("--threshold", type=float, default=0.85, help="nota mínima (padrão: 0.85)")
    c = sub.add_parser("compare", help="compara dois resultados")
    c.add_argument("a", type=Path)
    c.add_argument("b", type=Path)
    c.set_defaults(func=cmd_compare)
    s = sub.add_parser("selftest", help="valida o avaliador, sem custo")
    s.add_argument("cases", nargs="*", metavar="caso")
    s.set_defaults(func=cmd_selftest)
    opts = parser.parse_args()
    for name in getattr(opts, "cases", []):
        if name not in PROJECTS:
            parser.error(f"caso desconhecido: {name} (use {', '.join(PROJECTS)})")
    sys.exit(0 if opts.func(opts) else 1)


if __name__ == "__main__":
    main()
