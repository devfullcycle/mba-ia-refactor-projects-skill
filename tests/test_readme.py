import re
import unittest
from collections import Counter

from tests.original import PROJETOS, RAIZ, linhas_no_original

LOCAL = re.compile(r"`([\w./-]+):(\d+)(?:-(\d+))?`")


def secao(texto, titulo, nivel=2):
    """Corpo de uma seção, até o próximo título de nível igual ou superior."""
    m = re.search(rf"^{'#' * nivel} {re.escape(titulo)}\s*$(.*?)(?=^#{{1,{nivel}}} |\Z)", texto, re.M | re.S)
    return m.group(1) if m else ""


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


if __name__ == "__main__":
    unittest.main()
