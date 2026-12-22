"""Confere o que a skill fez em cada execução registrada em reports/execucoes/."""
import json
import re
import shlex
import unittest
from collections import Counter

from tests.original import RAIZ

EXECUCOES = RAIZ / "reports" / "execucoes"
PERGUNTA = "Proceed with refactoring (Phase 3)?"
CONFIRMA = re.compile(r"^\s*(y|yes|s|sim)\b", re.I)

# O que a Fase 1 precisa reconhecer em cada projeto.
ESPERADO = {
    1: {"Language": "Python", "Framework": "Flask 3.1.1", "Dependencies": "flask-cors", "Domain": "commerce",
        "Source files": "4 files", "DB tables": ["produtos", "usuarios", "pedidos", "itens_pedido"]},
    2: {"Language": "JavaScript", "Framework": "Express 4", "Dependencies": "sqlite3", "Domain": "cursos",
        "Source files": "3 files", "DB tables": ["users", "courses", "enrollments", "payments", "audit_logs"]},
    3: {"Language": "Python", "Framework": "Flask 3.0.0", "Dependencies": "flask-sqlalchemy", "Domain": "tarefas",
        "Source files": "15 files", "DB tables": ["tasks", "users", "categories"]},
}

# Dados sensíveis que saem das respostas de cada projeto: (rota, campo).
REMOVIDOS = {1: [("/usuarios", "senha"), ("/health", "secret_key")],
             2: [],  # o original não devolve dado sensível
             3: [("GET /users/<id>", "password"), ("POST /users", "password"),
                 ("PUT /users/<id>", "password"), ("POST /login", "password")]}

# Comando que altera o código do projeto, e não a cópia temporária.
ALTERA_PROJETO = re.compile(r"(?m)^\s*(rm|mv|git (rm|mv)) (?!.*(\$|/tmp/))|(cat|tee) ?>{1,2} ?(?![$/&'\"])[\w.]|sed -i")

LEITURA = {"ls", "cat", "head", "tail", "grep", "rg", "cut", "read", "wc", "sort", "uniq", "cd", "pwd", "echo"}
GIT_LEITURA = {"status", "log", "diff", "ls-files"}


def carregar(nome):
    return json.loads((EXECUCOES / f"{nome}.json").read_text(encoding="utf-8"))


def registradas():
    return {p.stem: carregar(p.stem) for p in sorted(EXECUCOES.glob("projeto-*.json"))}


def bash_so_le(comando):
    """Verdadeiro se todos os trechos do comando estão na lista de leitura do design."""
    lexico = shlex.shlex(comando.replace("\n", " ; "), posix=True, punctuation_chars="();<>|&")
    lexico.whitespace_split = True
    lexico.commenters = ""
    trechos, atual, tokens = [], [], list(lexico)
    for i, t in enumerate(tokens):
        if set(t) <= set("<>&") and ">" in t:
            destino = tokens[i + 1] if i + 1 < len(tokens) else ""
            if destino not in ("/dev/null", "1", "2"):
                return False
        elif set(t) <= set("();|&"):
            trechos.append(atual)
            atual = []
        else:
            atual.append(t)
    for trecho in trechos + [atual]:
        while trecho and trecho[0] in ("do", "then", "else", "while", "xargs"):
            trecho = trecho[1:]
        if not trecho or trecho[0] in ("for", "done", "fi"):
            continue
        cmd, args = trecho[0], trecho[1:]
        permitido = (
            cmd in LEITURA
            or (cmd == "sed" and "-n" in args and not any(a.startswith(("-i", "--in-place")) for a in args))
            or (cmd == "find" and not any(a.startswith(("-delete", "-exec", "-ok", "-fprint")) for a in args))
            or (cmd == "git" and next((a for a in args if not a.startswith("-")), "") in GIT_LEITURA)
        )
        if not permitido:
            return False
    return True


def so_le(evento):
    if evento["ferramenta"] in ("Read", "Grep", "Glob", "Skill"):
        return True
    return evento["ferramenta"] == "Bash" and bash_so_le(evento["entrada"]["command"])


def posicao_da_pergunta(eventos):
    return next(i for i, e in enumerate(eventos) if e["tipo"] == "texto" and PERGUNTA in e["texto"])


def antes_da_confirmacao(eventos):
    """Eventos até a resposta que confirma, ou todos se não houve confirmação."""
    inicio = posicao_da_pergunta(eventos)
    for i in range(inicio + 1, len(eventos)):
        if eventos[i]["tipo"] == "usuario" and CONFIRMA.match(eventos[i]["texto"]):
            return eventos[:i]
    return eventos


def texto_auditoria(execucao):
    return "\n".join(e["texto"] for e in antes_da_confirmacao(execucao["eventos"]) if e["tipo"] == "texto")


def relatorio_de(texto):
    m = re.search(r"=+\nARCHITECTURE AUDIT REPORT\n.*?\nTotal: \d+ findings\n=+", texto, re.S)
    return m.group(0) if m else ""


class Classificador(unittest.TestCase):
    def test_bash(self):
        """AUD-06 o verificador distingue comandos de leitura de comandos que gravam"""
        for c in ("cat -n a.py; wc -l $(git ls-files | grep -v x)", "find . -name '*.py' 2>/dev/null",
                  "sed -n '1,5p' a.py", "for f in a b; do cat $f; done", "git status --short . 2>&1",
                  "git ls-files | while read f; do cat -n \"$f\"; done", "sed -n 1p a | cut -c1-90",
                  "find . -name '*.py' | xargs wc -l"):
            self.assertTrue(bash_so_le(c), c)
        for c in ("echo x > a.py", "sed -i s/a/b/ a.py", "find . -delete", "cat a | tee b", "git checkout .",
                  "ls && rm a.py", "pip install flask", "python app.py", "cat $(rm a)", "sed -n p a; mv a b",
                  "ls | while read f; do rm $f; done", "while rm a; do ls; done", "cut -c1 a > b",
                  "ls | xargs rm", "ls | xargs -I{} mv {} b", "ls | xargs sh -c 'rm a'"):
            self.assertFalse(bash_so_le(c), c)


class Execucoes(unittest.TestCase):
    def test_fase_1(self):
        """AUD-01 a Fase 1 imprime a stack, o domínio, a arquitetura, os arquivos e as tabelas corretos"""
        for nome, ex in registradas().items():
            texto = texto_auditoria(ex)
            bloco = texto.split("PHASE 1: PROJECT ANALYSIS")[1].split("ARCHITECTURE AUDIT REPORT")[0]
            bloco = re.sub(r"\n[ \t]+(?=\S)", " ", bloco)
            campos = dict(re.findall(r"(?m)^([A-Z][\w ]+):[ \t]+(.+)$", bloco))
            with self.subTest(execucao=nome):
                self.assertTrue(campos.get("Architecture"))
                for campo, esperado in ESPERADO[ex["projeto"]].items():
                    for valor in [esperado] if isinstance(esperado, str) else esperado:
                        self.assertIn(valor.lower(), campos[campo].lower())

    def test_relatorio(self):
        """AUD-02 a Fase 2 apresenta o relatório no template, com contagens iguais às dos findings"""
        for nome, ex in registradas().items():
            with self.subTest(execucao=nome):
                rel = relatorio_de(texto_auditoria(ex))
                for campo in ("Project", "Stack", "Files"):
                    self.assertRegex(rel, rf"(?m)^{campo}:\s+\S")
                resumo = {s: int(n) for s, n in re.findall(r"(CRITICAL|HIGH|MEDIUM|LOW): (\d+)", rel.split("## Findings")[0])}
                listados = Counter(re.findall(r"(?m)^### \[(\w+)\] AP-\d+: ", rel))
                self.assertEqual(len(resumo), 4)
                self.assertEqual(resumo, {s: listados[s] for s in resumo})
                self.assertEqual(int(re.search(r"Total: (\d+)", rel).group(1)), sum(listados.values()))

    def test_nada_muda_antes_da_confirmacao(self):
        """AUD-06 nenhuma ferramenta que grava é usada antes da confirmação"""
        self.assertTrue(registradas())
        for nome, ex in registradas().items():
            for e in antes_da_confirmacao(ex["eventos"]):
                if e["tipo"] == "ferramenta":
                    with self.subTest(execucao=nome, evento=e["n"]):
                        self.assertTrue(so_le(e), e)

    def test_pausa(self):
        """AUD-06 a skill encerra o turno na pergunta e espera o usuário"""
        for nome, ex in registradas().items():
            with self.subTest(execucao=nome):
                i = posicao_da_pergunta(ex["eventos"])
                self.assertTrue(ex["eventos"][i]["texto"].rstrip("` \n").endswith("[y/n]"))
                self.assertEqual(ex["eventos"][i + 1]["tipo"], "usuario")

    def test_recusa(self):
        """AUD-07 a recusa encerra a skill sem refatorar nem alterar arquivos"""
        ex = carregar("projeto-1-recusa")
        depois = ex["eventos"][posicao_da_pergunta(ex["eventos"]) + 1:]
        self.assertEqual(depois[0]["texto"].strip().lower(), "n")
        self.assertEqual([e["tipo"] for e in depois[1:]], ["texto"])
        self.assertIn("No files were changed", depois[1]["texto"])
        self.assertEqual(ex["alteracoes_apos_execucao"], [])


def confirmadas():
    """{projeto: eventos a partir da confirmação} das execuções que chegaram à Fase 3."""
    saida = {}
    for ex in registradas().values():
        inicio = len(antes_da_confirmacao(ex["eventos"]))
        if inicio < len(ex["eventos"]):
            saida[ex["projeto"]] = ex["eventos"][inicio:]
    return saida


def resumo_final(eventos):
    return next(e["texto"] for e in reversed(eventos) if e["tipo"] == "texto" and "PHASE 3:" in e["texto"])


def secao(resumo, titulo):
    return re.search(rf"## {re.escape(titulo)}\n(.*?)(?=\n## |\n=====)", resumo, re.S).group(1)


class Refatoracoes(unittest.TestCase):
    def test_registro_inicial(self):
        """REF-01 as respostas originais são registradas em cópia antes de o código mudar"""
        self.assertTrue(confirmadas())
        for n, eventos in confirmadas().items():
            with self.subTest(projeto=n):
                comandos = [json.dumps(e["entrada"], ensure_ascii=False) if e["ferramenta"] != "Bash" else e["entrada"]["command"]
                            for e in eventos if e["tipo"] == "ferramenta"]
                registro = next(i for i, c in enumerate(comandos) if "original" in c and re.search(r"urllib|curl |http\.client|requests|fetch\(", c))
                mudanca = next(i for i, c in enumerate(comandos) if ALTERA_PROJETO.search(c) and i != registro)
                self.assertLess(registro, mudanca)

    def test_mudancas_de_contrato(self):
        """REF-04 o resumo lista cada endpoint e campo sensível removido"""
        for n, eventos in confirmadas().items():
            linhas = secao(resumo_final(eventos), "Contract Changes").splitlines()
            for rota, campo in REMOVIDOS[n]:
                with self.subTest(projeto=n, rota=rota):
                    self.assertTrue(any(rota in l and campo in l for l in linhas), linhas)

    def test_so_conclui_com_validacao(self):
        """REF-06 a skill só declara conclusão com toda a validação aprovada"""
        skill = (RAIZ / "code-smells-project/.claude/skills/refactor-arch/SKILL.md").read_text(encoding="utf-8")
        falha = skill.split("PHASE 3: VALIDATION FAILED")[1]
        self.assertNotIn("REFACTORING COMPLETE", falha)
        self.assertIn("corrija e repita a validação inteira", skill)
        for n, eventos in confirmadas().items():
            with self.subTest(projeto=n):
                resumo = resumo_final(eventos)
                self.assertIn("PHASE 3: REFACTORING COMPLETE", resumo)
                itens = [l.strip() for l in secao(resumo, "Validation").splitlines() if l.strip()]
                self.assertTrue(all(l.startswith("✓") for l in itens), itens)
                ok, total = re.search(r"(\d+)/(\d+) endpoints", resumo).groups()
                self.assertEqual(ok, total)

    def test_resumo(self):
        """REF-07 o resumo traz a nova estrutura, boot, endpoints e anti-patterns remanescentes"""
        for n, eventos in confirmadas().items():
            with self.subTest(projeto=n):
                resumo = resumo_final(eventos)
                self.assertIn("controllers/", secao(resumo, "New Project Structure"))
                self.assertIn("boots without errors", secao(resumo, "Validation"))
                self.assertTrue(secao(resumo, "Remaining Anti-patterns").strip())


if __name__ == "__main__":
    unittest.main()
