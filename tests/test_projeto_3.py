"""Contrato do task manager (Python/Flask em camadas parciais): original x refatorado."""
import re
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from tests.apoio import Aplicacao, campos, fontes, normalizar, rodar_casos

INVALIDO = b'{"title": '
SENHAS_SEED = {"joao@email.com": "1234", "maria@email.com": "abcd", "pedro@email.com": "pass"}
HASH = r"scrypt:|pbkdf2:|\$2[aby]\$|\$argon2|\b[0-9a-f]{32}\b"
ANA = {"name": "Ana", "email": "ana@email.com", "password": "segredo-ana", "role": "manager"}


def tarefa(**c):
    return {"title": "Nova tarefa", "description": "d", "status": "pending", "priority": 2, "user_id": 1,
            "category_id": 1, "due_date": "2030-01-31", "tags": ["a", "b"], **c}


CASOS = [
    ("índice", "GET", "/"),
    ("health", "GET", "/health"),
    ("rota inexistente", "GET", "/nada"),
    # tarefas
    ("tarefas", "GET", "/tasks"),
    ("tarefa atrasada", "GET", "/tasks/1"),
    ("tarefa sem prazo", "GET", "/tasks/3"),
    ("tarefa inexistente", "GET", "/tasks/999"),
    ("cria tarefa", "POST", "/tasks", tarefa()),
    ("cria tarefa mínima", "POST", "/tasks", {"title": "abc"}),
    ("cria tarefa com tags em texto", "POST", "/tasks", tarefa(tags="x,y", user_id=None, category_id=None, due_date=None)),
    ("cria tarefa vencida", "POST", "/tasks", tarefa(due_date="2020-01-01")),
    ("cria tarefa vencida e concluída", "POST", "/tasks", tarefa(due_date="2020-01-01", status="done")),
    ("cria com corpo vazio", "POST", "/tasks", {}),
    ("cria sem corpo", "POST", "/tasks"),
    ("cria com JSON inválido", "POST", "/tasks", INVALIDO),
    ("cria sem título", "POST", "/tasks", {"description": "x"}),
    ("cria com título curto", "POST", "/tasks", tarefa(title="ab")),
    ("cria com título longo", "POST", "/tasks", tarefa(title="a" * 201)),
    ("cria com título no limite", "POST", "/tasks", tarefa(title="a" * 200)),
    ("cria com título numérico", "POST", "/tasks", tarefa(title=12345)),
    ("cria com status inválido", "POST", "/tasks", tarefa(status="x")),
    ("cria com prioridade 0", "POST", "/tasks", tarefa(priority=0)),
    ("cria com prioridade 6", "POST", "/tasks", tarefa(priority=6)),
    ("cria com prioridade em texto", "POST", "/tasks", tarefa(priority="alta")),
    ("cria com usuário inexistente", "POST", "/tasks", tarefa(user_id=999)),
    ("cria com categoria inexistente", "POST", "/tasks", tarefa(category_id=999)),
    ("cria com data inválida", "POST", "/tasks", tarefa(due_date="31/01/2030")),
    ("atualiza tarefa", "PUT", "/tasks/2", {"title": "Outro título", "status": "done", "priority": 5, "tags": ["z"], "due_date": "2031-02-01", "user_id": 3, "category_id": 2, "description": None}),
    ("atualiza limpando campos", "PUT", "/tasks/4", {"due_date": None, "user_id": None, "category_id": None, "tags": ""}),
    ("atualiza inexistente", "PUT", "/tasks/999", {"title": "abc"}),
    ("atualiza com corpo vazio", "PUT", "/tasks/2", {}),
    ("atualiza com JSON inválido", "PUT", "/tasks/2", INVALIDO),
    ("atualiza com título curto", "PUT", "/tasks/2", {"title": "ab"}),
    ("atualiza com título longo", "PUT", "/tasks/2", {"title": "a" * 201}),
    ("atualiza com status inválido", "PUT", "/tasks/2", {"title": "não grava", "status": "x"}),
    ("atualiza com prioridade inválida", "PUT", "/tasks/2", {"priority": 9}),
    ("atualiza com usuário inexistente", "PUT", "/tasks/2", {"user_id": 999}),
    ("atualiza com categoria inexistente", "PUT", "/tasks/2", {"category_id": 999}),
    ("atualiza com data inválida", "PUT", "/tasks/2", {"due_date": "x"}),
    ("tarefa após atualizações", "GET", "/tasks/2"),
    ("busca sem filtro", "GET", "/tasks/search"),
    ("busca por termo", "GET", "/tasks/search?q=bug"),
    ("busca combinada", "GET", "/tasks/search?status=pending&priority=1&user_id=1"),
    ("busca sem resultado", "GET", "/tasks/search?q=zzz"),
    ("busca com prioridade inválida", "GET", "/tasks/search?priority=abc"),
    ("estatísticas", "GET", "/tasks/stats"),
    ("exclui tarefa", "DELETE", "/tasks/5"),
    ("exclui tarefa inexistente", "DELETE", "/tasks/999"),
    # usuários
    ("usuários", "GET", "/users"),
    ("usuário", "GET", "/users/1"),
    ("usuário inexistente", "GET", "/users/999"),
    ("tarefas do usuário", "GET", "/users/1/tasks"),
    ("tarefas de usuário inexistente", "GET", "/users/999/tasks"),
    ("cria usuário", "POST", "/users", ANA),
    ("cria usuário com papel padrão", "POST", "/users", {"name": "Bia", "email": "bia@email.com", "password": "segredo-bia"}),
    ("cria usuário com corpo vazio", "POST", "/users", {}),
    ("cria usuário com JSON inválido", "POST", "/users", INVALIDO),
    ("cria usuário sem nome", "POST", "/users", {**ANA, "name": ""}),
    ("cria usuário sem email", "POST", "/users", {**ANA, "email": None}),
    ("cria usuário sem senha", "POST", "/users", {**ANA, "password": None}),
    ("cria usuário com email inválido", "POST", "/users", {**ANA, "email": "ana"}),
    ("cria usuário com senha curta", "POST", "/users", {**ANA, "email": "c@c.com", "password": "abc"}),
    ("cria usuário com email repetido", "POST", "/users", ANA),
    ("cria usuário com papel inválido", "POST", "/users", {**ANA, "email": "c@c.com", "role": "x"}),
    ("cria usuário com nome em objeto", "POST", "/users", {**ANA, "email": "obj@c.com", "name": {"a": 1}}),
    ("atualiza usuário", "PUT", "/users/2", {"name": "Maria S.", "email": "maria2@email.com", "role": "admin"}),
    ("atualiza senha", "PUT", "/users/2", {"password": "segredo-maria"}),
    ("atualiza usuário inexistente", "PUT", "/users/999", {"name": "x"}),
    ("atualiza usuário com corpo vazio", "PUT", "/users/2", {}),
    ("atualiza usuário com email inválido", "PUT", "/users/2", {"email": "x"}),
    ("atualiza usuário com email de outro", "PUT", "/users/2", {"email": "joao@email.com"}),
    ("atualiza usuário com senha curta", "PUT", "/users/2", {"password": "abc"}),
    ("atualiza usuário com papel inválido", "PUT", "/users/2", {"role": "x"}),
    ("login de seed", "POST", "/login", {"email": "joao@email.com", "password": "1234"}),
    ("login com senha trocada", "POST", "/login", {"email": "maria2@email.com", "password": "segredo-maria"}),
    ("login com senha antiga", "POST", "/login", {"email": "maria2@email.com", "password": "abcd"}),
    ("login de usuário novo", "POST", "/login", {"email": "ana@email.com", "password": "segredo-ana"}),
    ("login com senha errada", "POST", "/login", {"email": "joao@email.com", "password": "x"}),
    ("login com email inexistente", "POST", "/login", {"email": "x@x.com", "password": "x"}),
    ("login sem senha", "POST", "/login", {"email": "joao@email.com"}),
    ("login com corpo vazio", "POST", "/login", {}),
    ("login com JSON inválido", "POST", "/login", INVALIDO),
    ("desativa usuário", "PUT", "/users/3", {"active": False}),
    ("login de inativo", "POST", "/login", {"email": "pedro@email.com", "password": "pass"}),
    # relatórios e categorias
    ("resumo", "GET", "/reports/summary"),
    ("relatório do usuário", "GET", "/reports/user/1"),
    ("relatório de usuário sem tarefa", "GET", "/reports/user/4"),
    ("relatório de usuário inexistente", "GET", "/reports/user/999"),
    ("categorias", "GET", "/categories"),
    ("cria categoria", "POST", "/categories", {"name": "Docs", "description": "x", "color": "#ffffff"}),
    ("cria categoria mínima", "POST", "/categories", {"name": "QA"}),
    ("cria categoria sem nome", "POST", "/categories", {"color": "#ffffff"}),
    ("cria categoria com corpo vazio", "POST", "/categories", {}),
    ("cria categoria com JSON inválido", "POST", "/categories", INVALIDO),
    ("atualiza categoria", "PUT", "/categories/1", {"name": "Back", "description": "y", "color": "vermelho"}),
    ("atualiza categoria com corpo vazio", "PUT", "/categories/1", {}),
    ("atualiza categoria com nome nulo", "PUT", "/categories/1", {"name": None}),
    ("atualiza categoria com corpo null", "PUT", "/categories/1", b"null"),
    ("atualiza categoria com JSON inválido", "PUT", "/categories/1", INVALIDO),
    ("atualiza categoria inexistente", "PUT", "/categories/999", {"name": "x"}),
    ("exclui categoria em uso", "DELETE", "/categories/1"),
    ("exclui categoria inexistente", "DELETE", "/categories/999"),
    ("exclui usuário com tarefas", "DELETE", "/users/1"),
    ("exclui usuário inexistente", "DELETE", "/users/999"),
    ("tarefas no fim", "GET", "/tasks"),
    ("usuários no fim", "GET", "/users"),
    ("categorias no fim", "GET", "/categories"),
    ("estatísticas no fim", "GET", "/tasks/stats"),
    ("resumo no fim", "GET", "/reports/summary"),
]


class Contrato(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original, _ = rodar_casos(3, "original", CASOS)
        cls.atual, cls.log = rodar_casos(3, "atual", CASOS)

    def test_rotas(self):
        """PRJ-02 projeto 3: toda rota original devolve o mesmo status e corpo"""
        for nome, *_ in CASOS:
            with self.subTest(caso=nome):
                antes, depois = self.original[nome], self.atual[nome]
                self.assertEqual(depois.status, antes.status, depois)
                if antes.json is None:  # página HTML de erro do framework ou do debugger
                    self.assertGreaterEqual(antes.status, 400)
                elif antes.status == 500:
                    self.assertEqual(set(depois.json), set(antes.json))
                else:
                    self.assertEqual(normalizar(depois.json, {"password"}), normalizar(antes.json, {"password"}))

    def test_sem_dado_sensivel(self):
        """PRJ-03 projeto 3: nenhuma resposta contém senha ou hash"""
        for nome, r in self.atual.items():
            with self.subTest(caso=nome):
                self.assertNotIn("password", campos(r.json))
                self.assertNotRegex(r.texto, HASH + "|segredo-")

    def test_log(self):
        """PRJ-07 projeto 3: o log não contém senha nem hash, mesmo quando o banco falha"""
        self.assertEqual(self.original["cria usuário com nome em objeto"].status, 500)
        self.assertNotRegex(self.log, HASH + "|segredo-|super-secret-key")

    def test_erro_generico(self):
        """PRJ-10 projeto 3: erro inesperado devolve JSON genérico e registra a exceção no log"""
        erros = [n for n, r in self.original.items() if r.status == 500]
        self.assertGreaterEqual(len(erros), 5)
        for nome in erros:
            with self.subTest(caso=nome):
                self.assertTrue(self.atual[nome].json["error"])
                self.assertNotRegex(self.atual[nome].texto, r"(?i)traceback|TypeError|ValueError|IntegrityError|sqlite|\.py|NOT NULL")
        self.assertRegex(self.log, r"TypeError|ValueError")
        self.assertRegex(self.log, r"IntegrityError|NOT NULL")

    def test_json_invalido(self):
        """PRJ-12 projeto 3: JSON inválido mantém o 400, sem stack trace, caminho ou texto do parser"""
        casos = [n for n in self.atual if "JSON inválido" in n]
        self.assertEqual(len(casos), 6)
        for nome in casos:
            with self.subTest(caso=nome):
                r = self.atual[nome]
                self.assertEqual(r.status, 400)
                self.assertNotRegex(r.texto, r"(?i)failed to decode|expecting|line 1|char \d|\.py|traceback")


class Seguranca(unittest.TestCase):
    def test_sobe_sem_configuracao(self):
        """PRJ-01 projeto 3: seed e boot na porta 5000 com os comandos do README e sem variáveis de ambiente"""
        with Aplicacao(3) as app:
            self.assertEqual(app.chamar("GET", "/health").json["status"], "ok")
            self.assertEqual(len(app.chamar("GET", "/tasks").json), 10)

    def test_senhas_com_hash(self):
        """PRJ-08 projeto 3: senhas gravadas com hash e salt, e logins de seed mantidos"""
        with Aplicacao(3) as app:
            self.assertEqual(app.chamar("POST", "/users", {**ANA, "password": "1234"}).status, 201)
            senhas = ler_senhas(app)
            self.assertEqual(len(senhas), 4)
            for senha in senhas.values():
                self.assertRegex(senha, r"^(scrypt:|pbkdf2:|\$2[aby]\$|\$argon2)")
            self.assertNotEqual(senhas["joao@email.com"], senhas["ana@email.com"], "mesma senha com o mesmo hash: sem salt")
            for email, senha in SENHAS_SEED.items():
                self.assertEqual(app.chamar("POST", "/login", {"email": email, "password": senha}).status, 200)

    def test_md5_antigo(self):
        """PRJ-16 senha em MD5 de um banco existente é aceita e trocada pelo novo hash no login válido"""
        with Aplicacao(3, "original") as app:
            app.parar()
            banco = next(app.pasta.rglob("*.db"))
            arquivos = {str(banco.relative_to(app.pasta)): banco.read_bytes()}
        with Aplicacao(3, arquivos=arquivos) as app:
            antes = ler_senhas(app)
            self.assertRegex(antes["joao@email.com"], r"^[0-9a-f]{32}$")
            self.assertEqual(app.chamar("POST", "/login", {"email": "joao@email.com", "password": "errada"}).status, 401)
            self.assertEqual(app.chamar("POST", "/login", {"email": "joao@email.com", "password": antes["joao@email.com"]}).status, 401)
            self.assertEqual(ler_senhas(app), antes, "login inválido alterou o hash")
            self.assertEqual(app.chamar("POST", "/login", {"email": "joao@email.com", "password": "1234"}).status, 200)
            depois = ler_senhas(app)
            self.assertRegex(depois["joao@email.com"], r"^(scrypt:|pbkdf2:|\$2[aby]\$|\$argon2)")
            self.assertEqual(depois["maria@email.com"], antes["maria@email.com"])
            self.assertEqual(app.chamar("POST", "/login", {"email": "joao@email.com", "password": "1234"}).status, 200)

    def test_criacao_simultanea(self):
        """PRJ-02 projeto 3: criações simultâneas não se perdem"""
        with Aplicacao(3) as app:
            with ThreadPoolExecutor(20) as grupo:
                rs = list(grupo.map(lambda i: app.chamar("POST", "/tasks", tarefa(title=f"Tarefa {i}")), range(20)))
            self.assertEqual({r.status for r in rs}, {201})
            self.assertEqual(len({r.json["id"] for r in rs}), 20)
            self.assertEqual(len(app.chamar("GET", "/tasks").json), 30)

    def test_sem_segredo_no_codigo(self):
        """PRJ-06 projeto 3: credenciais e chaves vêm do ambiente, sem valor secreto no código"""
        codigo = fontes(3)
        self.assertNotRegex("\n".join(codigo.values()), r"super-secret-key|senha123")
        for nome, texto in codigo.items():
            with self.subTest(arquivo=nome):
                self.assertNotRegex(texto, r"(?i)(secret_key|email_password|smtp_password|api_key)[\"'\]]*\s*[=:]\s*[\"'][^\"']+[\"']")
        self.assertRegex("\n".join(codigo.values()), r"environ|getenv")


class Estrutura(unittest.TestCase):
    def test_mvc(self):
        """REF-02 projeto 3: models, controllers, rotas, configuração e erros em módulos separados"""
        codigo = fontes(3)
        for camada in (r"models/", r"controllers/", r"routes/", r"config", r"(middlewares?|errors?|handlers?)"):
            achados = [a for a in codigo if re.search(rf"(^|/){camada}", a) and not a.endswith("__init__.py")]
            self.assertTrue(achados, camada)
        for a, texto in codigo.items():
            if a.startswith("routes/"):
                self.assertNotRegex(texto, r"\.query\b|db\.session|db\.select", a)
        self.assertNotRegex(codigo["app.py"], r"\.route\(")

    def test_camadas_aproveitadas(self):
        """REF-03 as camadas existentes são mantidas, sem outra com a mesma responsabilidade"""
        pastas = {a.split("/")[0] for a in fontes(3) if "/" in a}
        self.assertLessEqual({"models", "routes"}, pastas)
        self.assertFalse(pastas & {"views", "src", "app", "repositories", "entities", "blueprints", "handlers"})
        atraso = [a for a, t in fontes(3).items() if re.search(r"due_date\s*<|<\s*\w*\.?due_date", t)]
        self.assertLessEqual(len(atraso), 1, "regra de atraso em mais de um lugar")


def ler_senhas(app):
    """{email: senha gravada} no banco da aplicação."""
    arquivo = next(app.pasta.rglob("*.db"))
    with closing(sqlite3.connect(f"file:{arquivo}?mode=ro", uri=True)) as con:
        return dict(con.execute("SELECT email, password FROM users"))


if __name__ == "__main__":
    unittest.main()
