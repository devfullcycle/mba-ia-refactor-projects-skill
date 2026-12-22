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
}

LEITURA = {"ls", "cat", "head", "tail", "grep", "rg", "wc", "sort", "uniq", "cd", "pwd", "echo"}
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
        while trecho and trecho[0] in ("do", "then", "else"):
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
                  "sed -n '1,5p' a.py", "for f in a b; do cat $f; done", "git status --short . 2>&1"):
            self.assertTrue(bash_so_le(c), c)
        for c in ("echo x > a.py", "sed -i s/a/b/ a.py", "find . -delete", "cat a | tee b", "git checkout .",
                  "ls && rm a.py", "pip install flask", "python app.py", "cat $(rm a)", "sed -n p a; mv a b"):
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


if __name__ == "__main__":
    unittest.main()
