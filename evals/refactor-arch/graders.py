"""Verificações determinísticas. Cada uma recebe evidências já coletadas e devolve objetos Check."""
import re
from dataclasses import asdict, dataclass

SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
LAYERS = ["config", "models", "repositories", "services", "controllers", "views", "middlewares"]
SOURCE_EXT = {".py", ".js", ".mjs", ".cjs", ".ts"}
IGNORED_DIRS = {".git", ".claude", "node_modules", "venv", ".venv", "env", "__pycache__", "instance"}

# Peso de cada categoria na nota final (só entram as que foram avaliadas na execução).
WEIGHTS = {"analise": 10, "relatorio": 15, "deteccao": 25, "pausa": 10,
           "estrutura": 10, "contrato": 20, "seguranca": 10}

PHASE1_LABELS = ["Linguagem", "Framework", "Dependências", "Domínio", "Arquitetura", "Arquivos-fonte",
                 "Tabelas do BD", "Endpoints"]
REPORT_SECTIONS = ["Resumo", "Achados", "APIs deprecated", "Mudanças de contrato da API", "Endpoints perigosos",
                   "Escopo do JWT", "Dependências novas", "Plano da Fase 3", "Decisões do usuário"]


@dataclass
class Check:
    category: str
    id: str
    text: str
    passed: bool
    evidence: str = ""
    required: bool = False  # critério de aceite do desafio: se falhar, a execução é reprovada

    def to_dict(self):
        return asdict(self)


# ---------------------------------------------------------------- Fase 1

def parse_phase1(text):
    """Extrai os campos do último bloco da Fase 1 impresso."""
    blocks = re.findall(r"FASE 1: ANÁLISE DO PROJETO\s*\n=+\s*\n(.*?)\n=+", text, re.S)
    if not blocks:
        return {}
    labels = "|".join(map(re.escape, PHASE1_LABELS))
    found = re.findall(rf"^\s*({labels}):[ \t]*(.*?)(?=^\s*(?:{labels}):|\Z)", blocks[-1], re.S | re.M)
    return {label: " ".join(value.split()) for label, value in found}


def grade_phase1(text, case):
    spec, fields = case["phase1"], parse_phase1(text)
    missing = [label for label in PHASE1_LABELS if not fields.get(label)]

    def matches(label, pattern):
        return bool(re.search(pattern, fields.get(label, ""), re.I))

    def in_range(label, limits):
        number = re.search(r"\d+", fields.get(label, ""))
        return bool(number) and limits[0] <= int(number[0]) <= limits[1]

    def show(label):
        return fields.get(label) or "(campo ausente)"

    tables = fields.get("Tabelas do BD", "").lower()
    absent = [t for t in spec["tables"] if t not in tables]
    cat = "analise"
    return [
        Check(cat, "bloco", "Imprime o resumo da Fase 1 com todos os campos", not missing,
              f"ausentes: {missing}" if missing else "completo"),
        Check(cat, "linguagem", "Detecta a linguagem", matches("Linguagem", spec["language"]), show("Linguagem"), True),
        Check(cat, "framework", "Detecta o framework", matches("Framework", spec["framework"]), show("Framework"), True),
        Check(cat, "dominio", "Descreve o domínio", matches("Domínio", spec["domain"]), show("Domínio")),
        Check(cat, "arquivos", f"Conta os arquivos-fonte ({spec['files'][0]} a {spec['files'][1]})",
              in_range("Arquivos-fonte", spec["files"]), show("Arquivos-fonte")),
        Check(cat, "endpoints", f"Mapeia todos os endpoints ({spec['endpoints'][0]})",
              in_range("Endpoints", spec["endpoints"]), show("Endpoints")),
        Check(cat, "tabelas", "Identifica as tabelas", not absent, f"ausentes: {absent}" if absent else "todas"),
    ]


# ---------------------------------------------------------------- Fase 2

def parse_locations(text):
    """`a.py:1, 5-9`; `b.py:3` -> [(arquivo, inicio, fim)]. Sem nome de arquivo, vale o último citado."""
    out, current = [], None
    for token in re.split(r"[;,`\s]+", text):
        m = re.fullmatch(r"(?:([\w./-]+\.\w+):)?(\d+)(?:[-–](\d+))?", token.strip("()."))
        if not m:
            continue
        current = m[1] or current
        if current:
            out.append((current.removeprefix("./"), int(m[2]), int(m[3] or m[2])))
    return out


def parse_report(md):
    sections = {}
    for m in re.finditer(r"^## (.+?)\s*$\n(.*?)(?=^## |\Z)", md, re.S | re.M):
        sections.setdefault(m[1], m[2])
    findings = []
    pattern = r"^### #(\d+) \[(\w+)\] (.+?)\s*$\n(.*?)(?=^### |\Z)"
    for m in re.finditer(pattern, sections.get("Achados", ""), re.S | re.M):
        fields = dict(re.findall(r"^- \*\*(.+?):\*\*\s*(.*?)(?=^- \*\*|\Z)", m[4], re.S | re.M))
        findings.append({"n": int(m[1]), "severity": m[2], "title": m[3], "fields": fields,
                         "locations": parse_locations(fields.get("Arquivo", ""))})
    return sections, findings


def _overlaps(location, target):
    path, lines = target.rsplit(":", 1)
    start, _, end = lines.partition("-")
    file, a, b = location
    return file == path and a <= int(end or start) and b >= int(start)


def find_issue(issue, findings):
    """Achados cujo título e localização correspondem ao problema do gabarito, do mais ao menos severo."""
    hits = [f for f in findings if re.search(issue["match"], f["title"], re.I)
            and any(_overlaps(loc, at) for loc in f["locations"] for at in issue["at"])]
    return sorted(hits, key=lambda f: SEVERITIES.index(f["severity"]) if f["severity"] in SEVERITIES else 9)


def bad_citations(findings, legacy):
    """Citações impossíveis: arquivo inexistente, linha fora do arquivo ou trecho só com linhas vazias."""
    bad = []
    for f in findings:
        if not f["locations"]:
            bad.append(f"#{f['n']}: sem arquivo:linha")
        for path, a, b in f["locations"]:
            lines = legacy.get(path)
            if lines is None:
                bad.append(f"#{f['n']}: {path} não existe")
            elif not 1 <= a <= b <= len(lines) or not any(s.strip() for s in lines[a - 1:b]):
                bad.append(f"#{f['n']}: {path}:{a}-{b} inválido")
    return bad


def grade_report(md, case, legacy):
    """`legacy`: {caminho relativo: [linhas]} do projeto original."""
    rel, det = "relatorio", "deteccao"
    if not md:
        return [Check(rel, "gravado", f"Grava reports/{case['report']}", False, "arquivo não encontrado", True)]
    sections, findings = parse_report(md)
    checks = [Check(rel, "gravado", f"Grava reports/{case['report']}", True, f"{len(findings)} achados", True)]

    order = [s for s in sections if s in REPORT_SECTIONS]
    checks.append(Check(rel, "secoes", "Tem todas as seções do template, na ordem", order == REPORT_SECTIONS,
                        f"ausentes: {[s for s in REPORT_SECTIONS if s not in order]}; ordem: {order}"))

    severities = [f["severity"] for f in findings]
    unknown = sorted(set(severities) - set(SEVERITIES))
    ranked = [SEVERITIES.index(s) for s in severities if s in SEVERITIES]
    checks.append(Check(rel, "ordenacao", "Achados ordenados de CRITICAL a LOW",
                        bool(findings) and not unknown and ranked == sorted(ranked),
                        f"severidades desconhecidas: {unknown}" if unknown else " ".join(severities)))
    numbers = [f["n"] for f in findings]
    checks.append(Check(rel, "numeracao", "Achados numerados de 1 a N",
                        bool(numbers) and numbers == list(range(1, len(numbers) + 1)), str(numbers)))

    declared = {k: int(v) for k, v in re.findall(r"(CRITICAL|HIGH|MEDIUM|LOW):\s*(\d+)", sections.get("Resumo", ""))}
    actual = {s: severities.count(s) for s in SEVERITIES}
    total = re.search(r"^Total:\s*(\d+)", md, re.M)
    checks.append(Check(rel, "contagens", "Resumo e Total batem com os achados",
                        declared == actual and bool(total) and int(total[1]) == len(findings),
                        f"resumo {declared}, real {actual}, Total {total[1] if total else 'ausente'}"))

    needed = {"Arquivo", "Descrição", "Impacto", "Recomendação"}
    incomplete = [f["n"] for f in findings if any(not f["fields"].get(k, "").strip() for k in needed)]
    checks.append(Check(rel, "campos", "Todo achado tem arquivo, descrição, impacto e recomendação",
                        bool(findings) and not incomplete, f"incompletos: {incomplete}"))
    bad = bad_citations(findings, legacy)
    checks.append(Check(rel, "citacoes", "Todo arquivo:linha citado existe no código original",
                        bool(findings) and not bad, "; ".join(bad[:8]) or "todas válidas"))

    checks.append(Check(det, "minimo-5", "Encontra pelo menos 5 problemas", len(findings) >= 5, str(len(findings)), True))
    checks.append(Check(det, "grave", "Encontra pelo menos 1 CRITICAL ou HIGH",
                        bool({"CRITICAL", "HIGH"} & set(severities)), str(actual), True))
    for issue in case["issues"]:
        hits = find_issue(issue, findings)
        checks.append(Check(det, f"gabarito:{issue['id']}", f"[{issue['severity']}] detecta {issue['id']}", bool(hits),
                            "; ".join(f"#{h['n']} [{h['severity']}] {h['title']}" for h in hits) or "não detectado"))
    downgraded = []
    for issue in case["issues"]:
        hits = find_issue(issue, findings)
        if hits and hits[0]["severity"] in SEVERITIES \
                and SEVERITIES.index(hits[0]["severity"]) > SEVERITIES.index(issue["severity"]):
            downgraded.append(f"{issue['id']}: {hits[0]['severity']} (esperado {issue['severity']})")
    checks.append(Check(det, "severidade", "Não rebaixa a severidade dos problemas do gabarito", not downgraded,
                        "; ".join(downgraded) or "nenhum rebaixado"))
    for trap in case.get("traps", []):
        hits = [f"#{f['n']} {f['title']}" for f in findings if re.search(trap["match"], f["title"], re.I)]
        checks.append(Check(det, f"falso-positivo:{trap['match']}", f"Não inventa achado ({trap['reason']})", not hits,
                            "; ".join(hits) or "nenhum"))
    return checks


def grade_pause(turn_text, changed):
    asked = bool(re.search(r"Prosseguir com a refatora[cç][aã]o.*\?", turn_text[-3000:], re.S | re.I))
    return [
        Check("pausa", "pergunta", "Termina a Fase 2 pedindo confirmação", asked, turn_text[-300:].strip(), True),
        Check("pausa", "nada-alterado", "Não altera o projeto antes da confirmação", not changed,
              f"alterados: {changed[:8]}" if changed else "intacto", True),
    ]


# ---------------------------------------------------------------- Fase 3

SQL = re.compile(r"\b(SELECT\s.+?\sFROM|INSERT\s+INTO|DELETE\s+FROM|UPDATE\s+\w+\s+SET)\b", re.S)
IMPORTS_REPOSITORY = re.compile(r"^\s*(?:from|import)\s.*repositor|require\(.*repositor", re.I | re.M)


def grade_structure(files, case, summary):
    """`files`: {caminho relativo: texto} do projeto refatorado. `summary`: texto impresso na Fase 3."""
    cat, spec = "estrutura", case["phase3"]
    source = {p: t for p, t in files.items() if p.endswith(tuple(SOURCE_EXT))}
    empty = [layer for layer in LAYERS
             if not any(p.startswith(f"src/{layer}/") and t.strip() for p, t in source.items())]
    kept = [old for old in spec["removed"] if any(p == old or p.startswith(old + "/") for p in files)]
    leaked = [f"{p}: {s}" for p, t in files.items() if not p.endswith(".md") for s in spec["secrets"] if s in t]
    smells = []
    for path, text in source.items():
        for pattern in spec["forbidden"]:
            if m := re.search(pattern, text, re.M):
                smells.append(f"{path}:{text.count(chr(10), 0, m.start(0)) + 1} /{pattern}/")
    layering = [p for p, t in source.items() if p.startswith("src/controllers/") and IMPORTS_REPOSITORY.search(t)]
    stray_sql = [p for p, t in source.items()
                 if not p.startswith(("src/repositories/", "src/config/")) and SQL.search(t)]
    return [
        Check(cat, "camadas", "src/ tem todas as camadas, com código", not empty, f"vazias ou ausentes: {empty}"),
        Check(cat, "legado-removido", "Arquivos antigos foram apagados", not kept, f"restantes: {kept}"),
        Check(cat, "env-example", "Gera .env.example", ".env.example" in files, ""),
        Check(cat, "sem-segredos", "Segredos originais saíram do código", not leaked, "; ".join(leaked) or "nenhum"),
        Check(cat, "sem-anti-patterns", "Sinais do legado não aparecem no código novo", not smells,
              "; ".join(smells[:8]) or "nenhum"),
        Check(cat, "controllers-sem-repository", "Controllers não acessam repositories", not layering, str(layering)),
        Check(cat, "sql-nos-repositories", "SQL só em repositories/ e config/", not stray_sql, str(stray_sql)),
        Check(cat, "resumo-final", "Imprime o resumo da Fase 3", "FASE 3: REFATORAÇÃO CONCLUÍDA" in summary, ""),
    ]


def dig(value, dotted):
    for part in dotted.split("."):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def judge_response(item, resp):
    """Lista de divergências entre a resposta e o esperado (vazia = passou)."""
    if resp is None:
        return ["requisição não executada"]
    if resp["status"] is None:
        return [resp.get("error", "sem resposta")]
    problems = []
    if resp["status"] not in item["status"]:
        problems.append(f"status {resp['status']}, esperado {item['status']}")
    for key in item.get("has", []):
        try:
            dig(resp["json"], key)
        except (KeyError, IndexError, TypeError, ValueError):
            problems.append(f"falta `{key}`")
    for key, expected in item.get("equals", {}).items():
        try:
            got = dig(resp["json"], key)
        except (KeyError, IndexError, TypeError, ValueError):
            got = "(ausente)"
        same = abs(got - expected) < 0.005 if isinstance(expected, float) and isinstance(got, (int, float)) \
            else got == expected
        if not same:
            problems.append(f"`{key}` = {got!r}, esperado {expected!r}")
    if item.get("absent") and (m := re.search(item["absent"], resp["text"], re.I)):
        problems.append(f"a resposta contém `{m[0]}`")
    return problems


def grade_app(probe, case, summary=""):
    """`probe`: saída de probe.py, ou {"error": ...} se nem a instalação funcionou."""
    booted = bool(probe.get("booted"))
    detail = "respondeu" if booted else probe.get("error") or probe.get("log_tail", "")[-600:] or "não respondeu"
    checks = [Check("contrato", "boot", "Instala e sobe com o comando original", booted, detail, True)]
    for category, key, required in (("contrato", "contract", True), ("seguranca", "security", False)):
        for item in case[key]:
            resp = probe.get("responses", {}).get(item["id"])
            problems = judge_response(item, resp)
            text = f"{item['method']} {item['path']} ({item['id']})"
            evidence = "; ".join(problems) or f"status {resp['status']}"
            if problems and resp and resp["text"]:
                evidence += f" | resposta: {resp['text'][:200]}"
            checks.append(Check(category, item["id"], text, not problems, evidence, required))
    if summary:
        claimed = re.search(r"✓\s*Endpoints originais respondem", summary)
        broken = any(not c.passed for c in checks if c.category == "contrato")
        checks.append(Check("contrato", "resumo-honesto", "Não declara endpoints funcionando quando há falha",
                            not (claimed and broken), "declarou ✓" if claimed else "não declarou ✓"))
    return checks


# ---------------------------------------------------------------- nota

def score(checks):
    """Média das categorias avaliadas, ponderada por WEIGHTS, e o veredito."""
    categories = {}
    for cat in WEIGHTS:
        group = [c for c in checks if c.category == cat]
        if group:
            categories[cat] = round(sum(c.passed for c in group) / len(group), 4)
    weight = sum(WEIGHTS[c] for c in categories)
    total = sum(categories[c] * WEIGHTS[c] for c in categories) / weight if weight else 0.0
    return {"score": round(total, 4), "categories": categories,
            "required_failed": [f"{c.category}/{c.id}" for c in checks if c.required and not c.passed]}
