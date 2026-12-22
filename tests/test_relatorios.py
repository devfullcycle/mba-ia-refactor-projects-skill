"""Confere os relatórios salvos em reports/ contra o código original."""
import re
import subprocess
import unittest

from tests.original import COMMIT_ORIGINAL, PROJETOS, RAIZ, linhas_no_original
from tests.test_execucao import carregar, relatorio_de, texto_auditoria
from tests.test_readme import analise_manual

ORDEM = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
ENTREGUES = [n for n in PROJETOS if (RAIZ / "reports" / f"audit-project-{n}.md").exists()]


def ler(n):
    return (RAIZ / "reports" / f"audit-project-{n}.md").read_text(encoding="utf-8")


def findings(n):
    partes = re.split(r"(?m)^### \[(\w+)\] (AP-\d+): (.+)$", ler(n).split("## Findings")[1])
    saida = []
    for sev, ap, titulo, corpo in zip(partes[1::4], partes[2::4], partes[3::4], partes[4::4]):
        campos = dict(re.findall(r"(?m)^(File|Description|Impact|Recommendation|Contract): (.+)$", corpo))
        locais = [(a, int(i), int(f or i)) for a, i, f in re.findall(r"([\w./-]+):(\d+)(?:-(\d+))?", campos.get("File", ""))]
        saida.append({"severidade": sev, "ap": ap, "titulo": titulo, "campos": campos, "locais": locais})
    return saida


def usos_deprecated(n):
    """{arquivo: linhas} com datetime.utcnow ou Query.get no código original."""
    saida = subprocess.run(["git", "grep", "-nE", r"utcnow|\.query\.get\(", COMMIT_ORIGINAL, "--", f"{PROJETOS[n]}/*.py"],
                           cwd=RAIZ, capture_output=True, text=True, check=True).stdout
    usos = {}
    for linha in saida.splitlines():
        _, caminho, numero, _ = linha.split(":", 3)
        usos.setdefault(caminho.removeprefix(PROJETOS[n] + "/"), []).append(int(numero))
    return usos


class Relatorios(unittest.TestCase):
    def test_evidencia(self):
        """AUD-03 cada finding tem severidade, linhas existentes, descrição, impacto e recomendação"""
        self.assertTrue(ENTREGUES)
        for n in ENTREGUES:
            for f in findings(n):
                with self.subTest(projeto=n, finding=f["titulo"]):
                    self.assertIn(f["severidade"], ORDEM)
                    for campo in ("Description", "Impact", "Recommendation"):
                        self.assertGreater(len(f["campos"].get(campo, "")), 20, campo)
                    self.assertTrue(f["locais"])
                    self.assertEqual(len(f["locais"]), len(f["campos"]["File"].split(",")), "local sem linha")
                    for arquivo, inicio, fim in f["locais"]:
                        total = linhas_no_original(n, arquivo)
                        self.assertIsNotNone(total, arquivo)
                        self.assertTrue(1 <= inicio <= fim <= total, f"{arquivo}:{inicio}-{fim} de {total}")

    def test_ordem(self):
        """AUD-04 os findings vão de CRITICAL a LOW"""
        for n in ENTREGUES:
            with self.subTest(projeto=n):
                posicoes = [ORDEM.index(f["severidade"]) for f in findings(n)]
                self.assertEqual(posicoes, sorted(posicoes))

    def test_igual_ao_apresentado(self):
        """AUD-02 o relatório salvo é o que a skill apresentou antes da confirmação"""
        for n in ENTREGUES:
            with self.subTest(projeto=n):
                self.assertEqual(ler(n).strip().strip("`").strip(), relatorio_de(texto_auditoria(carregar(f"projeto-{n}"))))

    def test_minimos(self):
        """AUD-05 cada projeto tem 5 ou mais findings, 1 ou mais CRITICAL ou HIGH, e os usos de API deprecated"""
        self.assertEqual(ENTREGUES, list(PROJETOS))
        for n in PROJETOS:
            with self.subTest(projeto=n):
                achados = findings(n)
                self.assertGreaterEqual(len(achados), 5)
                self.assertTrue([f for f in achados if f["severidade"] in ("CRITICAL", "HIGH")])
        deprecated = next(f for f in findings(3) if f["ap"] == "AP-16")
        for arquivo, linhas in usos_deprecated(3).items():
            for linha in linhas:
                with self.subTest(uso=f"{arquivo}:{linha}"):
                    self.assertTrue(any(a == arquivo and i <= linha <= j for a, i, j in deprecated["locais"]))

    def test_relatorio_financeiro_aberto(self):
        """AUD-09 o relatório do projeto 2 aponta o relatório financeiro sem autenticação"""
        f = next(f for f in findings(2) if f["ap"] == "AP-11")
        self.assertTrue(any(a == "src/AppManager.js" and i <= 80 <= j for a, i, j in f["locais"]), f["locais"])
        self.assertIn("financial-report", f["campos"]["Description"])

    def test_cobre_analise_manual(self):
        """AUD-08 o relatório do projeto 1 contém 5 ou mais problemas da análise manual"""
        achados = findings(1)

        def coberto(p):
            ap = p["problema"].split(":")[0]
            return any(f["ap"] == ap and any(a == b and i <= fim and ini <= j
                                             for a, i, j in p["locais"] for b, ini, fim in f["locais"])
                       for f in achados)

        cobertos = [p["problema"] for p in analise_manual(1) if coberto(p)]
        self.assertGreaterEqual(len(cobertos), 5, cobertos)


if __name__ == "__main__":
    unittest.main()
