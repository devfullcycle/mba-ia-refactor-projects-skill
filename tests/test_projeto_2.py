"""Contrato do LMS (Node.js/Express): original x refatorado."""
import re
import unittest
from concurrent.futures import ThreadPoolExecutor

from tests.apoio import Aplicacao, fontes, rodar_casos

INVALIDO = b'{"usr": '
CARTAO, RECUSADO = "4111222233334444", "5111222233334444"
SENSIVEL = r"4111222233334444|5111222233334444|pk_live|senhaforte|segredo-joao|senha_super_secreta|scrypt|\$2b\$|argon2"


def compra(**campos):
    corpo = {"usr": "Guilherme", "eml": "gui@fullcycle.com.br", "pwd": "senhaforte", "c_id": 2, "card": CARTAO, **campos}
    return {k: v for k, v in corpo.items() if v is not None}


RELATORIO = "/api/admin/financial-report"
CASOS = [
    ("rota inexistente", "GET", "/nada"),
    ("relatório inicial", "GET", RELATORIO),
    ("compra", "POST", "/api/checkout", compra()),
    ("compra recusada", "POST", "/api/checkout", compra(usr="João", eml="joao@teste.com", pwd="segredo-joao", c_id=1, card=RECUSADO)),
    ("compra do usuário recusado antes", "POST", "/api/checkout", compra(usr="João", eml="joao@teste.com", pwd="segredo-joao", c_id=1)),
    ("compra de usuário existente", "POST", "/api/checkout", compra(usr="Leonan", eml="leonan@fullcycle.com.br", c_id=2)),
    ("compra sem senha", "POST", "/api/checkout", compra(eml="semsenha@teste.com", pwd=None)),
    ("compra com senha vazia", "POST", "/api/checkout", compra(eml="vazia@teste.com", pwd="")),
    ("compra com curso em texto", "POST", "/api/checkout", compra(eml="texto@teste.com", c_id="1")),
    ("compra sem nome", "POST", "/api/checkout", compra(usr=None)),
    ("compra sem email", "POST", "/api/checkout", compra(eml=None)),
    ("compra sem curso", "POST", "/api/checkout", compra(c_id=None)),
    ("compra sem cartão", "POST", "/api/checkout", compra(card=None)),
    ("compra com corpo vazio", "POST", "/api/checkout", {}),
    ("compra sem corpo", "POST", "/api/checkout"),
    ("compra de curso inexistente", "POST", "/api/checkout", compra(c_id=999)),
    ("compra com SQL no curso", "POST", "/api/checkout", compra(c_id="1 OR 1=1")),
    ("compra com JSON inválido", "POST", "/api/checkout", INVALIDO),
    ("relatório após compras", "GET", RELATORIO),
    ("exclui usuário", "DELETE", "/api/users/1"),
    ("exclui inexistente", "DELETE", "/api/users/999"),
    ("exclui id não numérico", "DELETE", "/api/users/abc"),
    ("relatório após exclusão", "GET", RELATORIO),
]


def ordenar(relatorio):
    """A ordem do original depende dos callbacks (PRJ-14)."""
    return sorted(({**c, "students": sorted(c["students"], key=str)} for c in relatorio), key=lambda c: c["course"])


class Contrato(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original, _ = rodar_casos(2, "original", CASOS)
        cls.atual, cls.log = rodar_casos(2, "atual", CASOS)

    def test_rotas(self):
        """PRJ-02 projeto 2: toda rota original devolve o mesmo status e corpo"""
        for nome, *_ in CASOS:
            with self.subTest(caso=nome):
                antes, depois = self.original[nome], self.atual[nome]
                self.assertEqual(depois.status, antes.status, depois)
                if nome.startswith("relatório"):
                    self.assertEqual(ordenar(depois.json), ordenar(antes.json))
                elif not antes.texto.startswith("<!DOCTYPE"):  # página de erro do framework
                    self.assertEqual(depois.texto, antes.texto)

    def test_ordem_do_relatorio(self):
        """PRJ-14 o relatório ordena cursos por id e alunos por matrícula"""
        relatorio = self.atual["relatório após compras"].json
        self.assertEqual([c["course"] for c in relatorio], ["Clean Architecture", "Docker"])
        self.assertEqual([a["student"] for a in relatorio[0]["students"]], ["Leonan", "João", "Guilherme"])
        self.assertEqual([a["student"] for a in relatorio[1]["students"]], ["Guilherme", "Leonan", "Guilherme", "Guilherme"])

    def test_json_invalido(self):
        """PRJ-12 projeto 2: JSON inválido mantém o 400, sem stack trace, caminho ou texto do parser"""
        r = self.atual["compra com JSON inválido"]
        self.assertEqual(r.status, 400)
        self.assertTrue(r.texto.strip())
        self.assertNotRegex(r.texto, r"(?i)SyntaxError|node_modules|\.js|unexpected|position|/tmp|    at ")

    def test_sem_dado_sensivel(self):
        """PRJ-03 projeto 2: nenhuma resposta contém senha, hash, chave ou cartão"""
        for nome, r in self.atual.items():
            with self.subTest(caso=nome):
                self.assertNotRegex(r.texto, SENSIVEL)

    def test_log(self):
        """PRJ-07 projeto 2: o log não contém cartão, senha nem chave"""
        self.assertNotRegex(self.log, SENSIVEL)


class Seguranca(unittest.TestCase):
    def test_sobe_sem_configuracao(self):
        """PRJ-01 projeto 2: sobe na porta 3000 com npm start e sem variáveis de ambiente"""
        with Aplicacao(2) as app:
            self.assertEqual(app.chamar("GET", RELATORIO).status, 200)

    def test_tipos_invalidos(self):
        """PRJ-13 card ou pwd que não é texto recebe 400 Bad Request, e o servidor continua atendendo"""
        with Aplicacao(2) as app:
            for i, campos in enumerate(({"card": 4111}, {"card": ["4"]}, {"card": {"n": 4}}, {"card": True}, {"pwd": 123}, {"pwd": {"a": 1}},
                                       {"pwd": ["a"]}, {"pwd": False}, {"pwd": 0}, {"card": 4111, "c_id": 999},
                                       {"pwd": 123, "eml": "leonan@fullcycle.com.br"})):
                with self.subTest(campos=campos):
                    r = app.chamar("POST", "/api/checkout", compra(**{"eml": f"novo{i}@teste.com", **campos}))
                    self.assertEqual((r.status, r.texto), (400, "Bad Request"))
                    self.assertEqual(app.chamar("GET", RELATORIO).status, 200)
            alunos = [a for c in app.chamar("GET", RELATORIO).json for a in c["students"]]
            self.assertEqual(len(alunos), 1, "gravou matrícula de compra inválida")

    def test_compras_simultaneas(self):
        """PRJ-02 projeto 2: compras simultâneas não se misturam nem se perdem"""
        with Aplicacao(2) as app:
            with ThreadPoolExecutor(20) as grupo:
                rs = list(grupo.map(lambda i: app.chamar("POST", "/api/checkout", compra(
                    usr=f"Aluno {i}", eml=f"a{i}@teste.com", card=CARTAO if i % 2 else RECUSADO)), range(20)))
            self.assertEqual(sorted(r.status for r in rs), [200] * 10 + [400] * 10)
            self.assertEqual(len({r.json["enrollment_id"] for r in rs if r.status == 200}), 10)
            docker = next(c for c in app.chamar("GET", RELATORIO).json if c["course"] == "Docker")
            self.assertEqual(docker["revenue"], 4970)
            self.assertEqual({a["student"] for a in docker["students"]}, {f"Aluno {i}" for i in range(1, 20, 2)})

    def test_sem_segredo_no_codigo(self):
        """PRJ-06 projeto 2: credenciais e chaves vêm do ambiente, sem valor secreto no código"""
        codigo = "\n".join(fontes(2).values())
        self.assertNotRegex(codigo, r"senha_super_secreta|pk_live|admin_master")
        self.assertNotRegex(codigo, r"(?i)(dbPass|password|secret|gatewayKey|token)\w*\s*[=:]\s*['\"][^'\"]+['\"]")

    def test_senhas_com_hash(self):
        """PRJ-08 projeto 2: senhas gravadas com hash e salt, sem o algoritmo caseiro"""
        codigo = "\n".join(fontes(2).values())
        self.assertRegex(codigo, r"scrypt|bcrypt|argon2|pbkdf2")
        self.assertNotRegex(codigo, r"toString\(['\"]base64['\"]\)\.substring|badCrypto|createHash\(['\"](md5|sha1)")


class Estrutura(unittest.TestCase):
    def test_mvc(self):
        """REF-02 projeto 2: models, controllers, rotas, configuração e erros em módulos separados"""
        codigo = fontes(2)
        for camada in (r"models/", r"controllers/", r"(views|routes)/", r"config", r"(middlewares?|errors?|handlers?)"):
            self.assertTrue([a for a in codigo if re.search(rf"(^|/){camada}", a)], camada)
        sql = re.compile(r"\b(SELECT .+ FROM|INSERT INTO|DELETE FROM|UPDATE \w+ SET)\b")
        for a, texto in codigo.items():
            if re.search(r"(controllers|views|routes)/", a) or a == "src/app.js":
                self.assertNotRegex(texto, sql, a)
        self.assertNotRegex(codigo["src/app.js"], r"\.(get|post|put|delete)\(['\"]/")
        self.assertNotIn("src/AppManager.js", codigo)


if __name__ == "__main__":
    unittest.main()
