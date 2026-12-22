import re
import unittest

from tests.original import PROJETOS, RAIZ

SEVERIDADES = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}
AREAS = {
    "análise": "analise-projeto.md",
    "catálogo": "catalogo-antipatterns.md",
    "relatório": "template-relatorio.md",
    "guidelines": "guidelines-mvc.md",
    "playbook": "playbook-refatoracao.md",
}
# Nomes que só existem nos projetos do desafio.
ESPECIFICOS = [
    "code-smells", "ecommerce-api-legacy", "task-manager", "AppManager", "loja.db", "tasks.db",
    "itens_pedido", "enrollments", "audit_logs", "badCrypto", "globalCache", "logAndCache",
    "notification_service", "NotificationService", "report_routes", "task_routes", "user_routes",
    "/admin/query", "/admin/reset-db", "financial-report", "/api/checkout", "/relatorios/vendas",
    "process_task_data", "is_overdue", "paymentGatewayKey", "minha-chave-super-secreta",
]


def pasta(n):
    return RAIZ / PROJETOS[n] / ".claude" / "skills" / "refactor-arch"


def ler(nome, n=1):
    return (pasta(n) / nome).read_text(encoding="utf-8")


def conteudo(n):
    base = pasta(n)
    return {str(p.relative_to(base)): p.read_bytes() for p in base.rglob("*") if p.is_file()}


def blocos(texto, prefixo):
    """Seções `### PREFIXO-NN: nome`, por código."""
    partes = re.split(rf"^### ({prefixo}-\d+): ", texto, flags=re.M)
    return {cod: re.split(r"^## ", corpo, flags=re.M)[0] for cod, corpo in zip(partes[1::2], partes[2::2])}


class Skill(unittest.TestCase):
    def test_estrutura(self):
        """SKL-01 SKILL.md existe nos 3 projetos com o nome e as 3 fases em ordem"""
        for n in PROJETOS:
            with self.subTest(projeto=n):
                texto = ler("SKILL.md", n)
                frontmatter = texto.split("---")[1]
                self.assertRegex(frontmatter, r"(?m)^name: refactor-arch$")
                self.assertRegex(frontmatter, r"(?m)^description: \S")
                self.assertEqual(re.findall(r"(?m)^## Fase (\d)", texto), ["1", "2", "3"])

    def test_copias_identicas(self):
        """SKL-02 as 3 cópias são idênticas arquivo a arquivo"""
        self.assertGreaterEqual(len(conteudo(1)), 6)
        self.assertEqual(conteudo(1), conteudo(2))
        self.assertEqual(conteudo(1), conteudo(3))

    def test_referencias(self):
        """SKL-03 as 5 áreas têm referência em Markdown citada no SKILL.md"""
        skill = ler("SKILL.md")
        for area, arquivo in AREAS.items():
            with self.subTest(area=area):
                self.assertGreater(len(ler(f"references/{arquivo}")), 500)
                self.assertIn(f"references/{arquivo}", skill)

    def test_catalogo(self):
        """SKL-04 catálogo com 8 ou mais anti-patterns, com sinais e as 4 severidades"""
        aps = blocos(ler("references/catalogo-antipatterns.md"), "AP")
        self.assertGreaterEqual(len(aps), 8)
        vistas = set()
        for cod, corpo in aps.items():
            with self.subTest(ap=cod):
                sev = re.search(r"\*\*Severidade:\*\* (\w+)", corpo)
                self.assertIsNotNone(sev)
                vistas.add(sev.group(1))
                sinais = corpo.split("**Sinais de detecção:**")[1]
                self.assertGreaterEqual(len(re.findall(r"(?m)^- ", sinais)), 2)
        self.assertEqual(vistas, SEVERIDADES)

    def test_deprecated(self):
        """SKL-05 catálogo detecta APIs deprecated e indica o equivalente moderno"""
        aps = blocos(ler("references/catalogo-antipatterns.md"), "AP")
        corpo = next(c for c in aps.values() if c.lower().startswith("api deprecated"))
        linhas = [[c.strip() for c in l.strip("|").split("|")] for l in corpo.splitlines() if l.startswith("| `")]
        self.assertGreaterEqual(len(linhas), 8)
        for ecossistema in ("Python", "Node.js"):
            self.assertTrue(any(ecossistema in l[1] for l in linhas), ecossistema)
        for linha in linhas:
            self.assertEqual(len(linha), 3)
            self.assertTrue(linha[2], linha[0])

    def test_playbook(self):
        """SKL-06 playbook com 8 ou mais transformações antes e depois, uma para cada anti-pattern"""
        aps = blocos(ler("references/catalogo-antipatterns.md"), "AP")
        ts = blocos(ler("references/playbook-refatoracao.md"), "T")
        self.assertGreaterEqual(len(ts), 8)
        self.assertEqual({c[3:] for c in aps}, {c[2:] for c in ts})
        for cod, corpo in ts.items():
            with self.subTest(transformacao=cod):
                self.assertRegex(corpo, r"(?s)\*\*Antes\*\*\s*```\w+\n.+?```.*\*\*Depois\*\*\s*```\w+\n.+?```")

    def test_agnostica(self):
        """SKL-07 a skill não cita nomes específicos dos 3 projetos"""
        for arquivo, dados in conteudo(1).items():
            texto = dados.decode("utf-8").lower()
            for nome in ESPECIFICOS:
                self.assertNotIn(nome.lower(), texto, arquivo)

    def test_idioma(self):
        """SKL-08 skill em português, com os títulos do template em inglês"""
        template = ler("references/template-relatorio.md")
        for titulo in ("ARCHITECTURE AUDIT REPORT", "## Summary", "## Findings", "Description:", "Impact:", "Recommendation:"):
            self.assertIn(titulo, template)
        for arquivo, dados in conteudo(1).items():
            # Só a prosa: palavras-chave de código e SQL são inglês em qualquer idioma.
            texto = re.sub(r"(?s)```.*?```|`[^`\n]+`", " ", dados.decode("utf-8")).lower()
            pt = len(re.findall(r"\b(não|uma?|para|com|que|dos?|das?)\b", texto))
            en = len(re.findall(r"\b(the|with|that|should|this|and)\b", texto))
            self.assertGreater(pt, 5 * en, arquivo)


if __name__ == "__main__":
    unittest.main()
