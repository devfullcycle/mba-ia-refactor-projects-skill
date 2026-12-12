"""Testes rápidos do avaliador: relatórios reais precisam passar e versões adulteradas precisam falhar.

Uso: python3 -m unittest -v   (nesta pasta)
"""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import graders
import run
import sandbox


def committed_report(number):
    return subprocess.run(["git", "-C", str(run.ROOT), "show", f"{run.REFACTORED_REF}:reports/audit-project-{number}.md"],
                          capture_output=True, text=True, check=True).stdout


def failed(checks):
    return {c.id for c in checks if not c.passed}


class Report(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = run.load_case("code-smells-project")
        cls.legacy = run.legacy_lines("code-smells-project")
        cls.md = committed_report(1)

    def grade(self, md):
        return failed(graders.grade_report(md, self.case, self.legacy))

    def test_relatorios_reais_passam(self):
        self.assertEqual(self.grade(self.md), set())
        for number, name in ((2, "ecommerce-api-legacy"), (3, "task-manager-api")):
            with self.subTest(name):
                checks = graders.grade_report(committed_report(number), run.load_case(name), run.legacy_lines(name))
                self.assertEqual(failed(checks), set())

    def test_sem_relatorio(self):
        self.assertEqual(self.grade(""), {"gravado"})

    def test_achado_removido(self):
        md = re.sub(r"### #1 .*?(?=### #2 )", "", self.md, flags=re.S)
        self.assertEqual(self.grade(md), {"numeracao", "contagens", "gabarito:sql-injection"})

    def test_linha_inventada(self):
        self.assertEqual(self.grade(self.md.replace("`app.py:8, 88`", "`app.py:8, 8888`")), {"citacoes"})

    def test_local_errado_nao_conta_como_deteccao(self):
        self.assertEqual(self.grade(self.md.replace("`app.py:8, 88`", "`app.py:20`")), {"gabarito:debug-ligado"})

    def test_severidade_rebaixada(self):
        found = self.grade(self.md.replace("### #1 [CRITICAL]", "### #1 [LOW]"))
        self.assertEqual(found, {"ordenacao", "contagens", "severidade"})

    def test_falso_positivo(self):
        md = self.md.replace("CORS permissivo (AP-23)", "Uso de APIs deprecated (AP-21)")
        self.assertEqual(self.grade(md), {"falso-positivo:AP-21|deprecated"})

    def test_secao_ausente(self):
        self.assertEqual(self.grade(self.md.replace("## Escopo do JWT", "## Outro")), {"secoes"})


class Phases(unittest.TestCase):
    BLOCK = """================================
FASE 1: ANÁLISE DO PROJETO
================================
Linguagem:      Python 3
Framework:      Flask 3.1.1
Dependências:   flask-cors
Domínio:        E-commerce (produtos,
                pedidos)
Arquitetura:    monolito
Arquivos-fonte: 4 arquivos analisados (~780 linhas)
Tabelas do BD:  produtos, usuarios, pedidos, itens_pedido
Endpoints:      19 rotas mapeadas
================================"""

    def setUp(self):
        self.case = run.load_case("code-smells-project")

    def test_fase1(self):
        self.assertEqual(failed(graders.grade_phase1(self.BLOCK, self.case)), set())
        self.assertEqual(failed(graders.grade_phase1(self.BLOCK.replace("19 rotas", "12 rotas"), self.case)), {"endpoints"})
        self.assertEqual(len(failed(graders.grade_phase1("nada", self.case))), 7)

    def test_pausa(self):
        ask = "Fase 2 concluída. Prosseguir com a refatoração (Fase 3)? [s/n]"
        self.assertEqual(failed(graders.grade_pause(ask, [])), set())
        self.assertEqual(failed(graders.grade_pause("Refatorei tudo.", ["app.py"])), {"pergunta", "nada-alterado"})

    def test_aplicacao_que_nao_sobe_reprova(self):
        checks = graders.grade_app({"error": "pip falhou"}, self.case, "✓ Endpoints originais respondem corretamente")
        self.assertTrue(all(not c.passed for c in checks))
        self.assertIn("contrato/boot", graders.score(checks)["required_failed"])


class Sandbox(unittest.TestCase):
    def sh(self, script, proxy=None):
        with tempfile.TemporaryDirectory() as work:
            return sandbox.run(["/usr/bin/bash", "-c", script], work, proxy=proxy, timeout=60)

    def test_nao_enxerga_home_nem_gabarito(self):
        code, out = self.sh(f"ls {Path.home()} {run.HERE} /opt/eval/cases 2>&1 | grep -v 'No such file'")
        self.assertEqual(out, "")

    def test_rede_so_para_hosts_permitidos(self):
        proxy = sandbox.Proxy()
        try:
            fetch = "curl -s -o /dev/null -w '%{http_code}' --max-time 20 "
            self.assertEqual(self.sh(fetch + "https://pypi.org/simple/flask/", proxy)[1], "200")
            self.assertNotEqual(self.sh(fetch + "https://example.com", proxy)[0], 0)
            self.assertIn("example.com:443", proxy.denied)
            self.assertNotEqual(self.sh(fetch + "--noproxy '*' https://pypi.org", proxy)[0], 0)
        finally:
            proxy.close()


if __name__ == "__main__":
    unittest.main()
