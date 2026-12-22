import re
import subprocess
import unittest
from collections import Counter

from tests.original import PROJETOS, RAIZ, linhas_no_original

LOCAL = re.compile(r"`([\w./-]+):(\d+)(?:-(\d+))?`")


def secao(texto, titulo, nivel=2):
    """Corpo de uma seção, até o próximo título de nível igual ou superior."""
    # Comentários em blocos de código não são títulos; a máscara mantém as posições.
    mascara = re.sub(r"(?ms)^```.*?^```", lambda b: b.group(0).replace("#", " "), texto)
    m = re.search(rf"^{'#' * nivel} {re.escape(titulo)}\s*$(.*?)(?=^#{{1,{nivel}}} |\Z)", mascara, re.M | re.S)
    return texto[m.start(1):m.end(1)] if m else ""


def analise_manual(projeto):
    """Problemas da análise manual: severidade, padrão, locais e justificativa."""
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    corpo = secao(secao(readme, "Análise Manual"), f"Projeto {projeto}: {PROJETOS[projeto]}", 3)
    problemas = []
    for linha in corpo.splitlines():
        celulas = [c.strip() for c in linha.strip().strip("|").split("|")]
        if len(celulas) == 4 and celulas[0] in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
            locais = [(a, int(i), int(f or i)) for a, i, f in LOCAL.findall(celulas[2])]
            problemas.append({"severidade": celulas[0], "problema": celulas[1], "locais": locais, "motivo": celulas[3]})
    return problemas


class AnaliseManual(unittest.TestCase):
    def test_distribuicao(self):
        """DOC-01 cada projeto tem 5 ou mais problemas na distribuição exigida"""
        for n in PROJETOS:
            with self.subTest(projeto=n):
                c = Counter(p["severidade"] for p in analise_manual(n))
                self.assertGreaterEqual(sum(c.values()), 5)
                self.assertGreaterEqual(c["CRITICAL"] + c["HIGH"], 1)
                self.assertGreaterEqual(c["MEDIUM"], 2)
                self.assertGreaterEqual(c["LOW"], 2)

    def test_locais_e_motivo(self):
        """DOC-01 cada problema cita linhas existentes no original e justifica a relevância"""
        for n in PROJETOS:
            for p in analise_manual(n):
                with self.subTest(projeto=n, problema=p["problema"]):
                    self.assertTrue(p["locais"], "sem arquivo e linha")
                    self.assertGreater(len(p["motivo"]), 20)
                    for arquivo, inicio, fim in p["locais"]:
                        total = linhas_no_original(n, arquivo)
                        self.assertIsNotNone(total, f"{arquivo} não existe no original")
                        self.assertTrue(1 <= inicio <= fim <= total, f"{arquivo}:{inicio}-{fim} de {total}")


def secao_do_readme(titulo):
    return secao((RAIZ / "README.md").read_text(encoding="utf-8"), titulo)


def rastreado(caminho):
    return subprocess.run(["git", "ls-files", "--", caminho], cwd=RAIZ, capture_output=True, text=True, check=True).stdout


class Documentacao(unittest.TestCase):
    def test_construcao(self):
        """DOC-02 a construção da skill traz decisões, anti-patterns com motivo, agnosticismo e desafios"""
        corpo = secao_do_readme("Construção da Skill")
        for titulo in ("Decisões de design", "Anti-patterns do catálogo", "Como a skill é agnóstica de tecnologia",
                       "Desafios e soluções"):
            self.assertGreater(len(secao(corpo, titulo, 3).strip()), 200, titulo)
        catalogo = (RAIZ / PROJETOS[1] / ".claude/skills/refactor-arch/references/catalogo-antipatterns.md").read_text(encoding="utf-8")
        citados = set(re.findall(r"AP-\d\d", secao(corpo, "Anti-patterns do catálogo", 3))) - {"AP-00"}
        self.assertEqual(citados, set(re.findall(r"(?m)^### (AP-\d\d)", catalogo)))

    def test_findings_por_severidade(self):
        """DOC-03 a tabela de findings é igual aos resumos dos relatórios"""
        tabela = secao(secao_do_readme("Resultados"), "Findings por severidade", 3)
        for n, nome in PROJETOS.items():
            with self.subTest(projeto=n):
                relatorio = (RAIZ / f"reports/audit-project-{n}.md").read_text(encoding="utf-8")
                esperado = [int(x) for x in re.findall(r"(?:CRITICAL|HIGH|MEDIUM|LOW): (\d+)", relatorio)[:4]]
                linha = re.search(rf"(?m)^\| {n}: {nome} \|(.+)$", tabela).group(1)
                numeros = [int(c) for c in linha.split("|")[:5]]
                self.assertEqual(numeros, esperado + [sum(esperado)])

    def test_checklist(self):
        """DOC-03 o checklist do desafio está preenchido para os três projetos"""
        linhas = [l for l in secao(secao_do_readme("Resultados"), "Checklist de validação", 3).splitlines()
                  if re.match(r"\| [123] \|", l)]
        enunciado = (RAIZ / "README.md").read_text(encoding="utf-8").split("# Enunciado do desafio")[1]
        self.assertEqual(len(linhas), len(re.findall(r"(?m)^\s*- \[ \] ", enunciado)))
        for linha in linhas:
            self.assertEqual(linha.count("✅"), 3, linha)

    def test_estrutura_logs_e_observacoes(self):
        """DOC-03 há estrutura antes e depois e log de cada projeto, e observações por stack"""
        corpo = secao_do_readme("Resultados")
        for titulo in ("Estrutura antes e depois", "Aplicações rodando após a refatoração"):
            for n, nome in PROJETOS.items():
                with self.subTest(secao=titulo, projeto=n):
                    self.assertRegex(secao(corpo, titulo, 3), rf"\*\*Projeto {n}: {nome}\*\*\n\n```\n[^`]{{100,}}```")
        self.assertRegex(secao(corpo, "Comportamento em stacks diferentes", 3), r"(?s)Flask.*Express")

    def test_como_executar(self):
        """DOC-04 há pré-requisitos, comandos da skill e de subida por projeto, e como validar"""
        corpo = secao_do_readme("Como Executar")
        self.assertIn("Claude Code", secao(corpo, "Pré-requisitos", 3))
        for n, nome in PROJETOS.items():
            self.assertIn(f'claude "/refactor-arch ../reports/audit-project-{n}.md"', secao(corpo, "Executar a skill", 3))
            self.assertIn(f"cd {nome}", secao(corpo, "Subir os projetos refatorados", 3))
        self.assertIn("python3 -m unittest", secao(corpo, "Validar a refatoração", 3))

    def test_versionamento(self):
        """DOC-05 relatórios, testes e skills são versionados, e as ferramentas da raiz são ignoradas"""
        for n, nome in PROJETOS.items():
            self.assertTrue(rastreado(f"reports/audit-project-{n}.md"))
            self.assertTrue(rastreado(f"tests/test_projeto_{n}.py"))
            self.assertEqual(len(rastreado(f"{nome}/.claude/skills/refactor-arch").splitlines()), 6)
        for pasta in (".agents", ".claude", ".cursor", ".windsurf", ".specs", "anotacoes"):
            with self.subTest(pasta=pasta):
                self.assertFalse(rastreado(pasta))
                r = subprocess.run(["git", "check-ignore", "-q", f"{pasta}/x"], cwd=RAIZ)
                self.assertEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
