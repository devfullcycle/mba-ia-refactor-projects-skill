"""Contrato do e-commerce (Python/Flask): original x refatorado."""
import re
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from tests.apoio import Aplicacao, campos, fontes, normalizar, rodar_casos

TOKEN = "token-de-teste-9f3a"
ADMIN = {"X-Admin-Token": TOKEN}
SENSIVEIS = {"senha", "secret_key"}
SENHAS_SEED = {"admin@loja.com": "admin123", "joao@email.com": "123456", "maria@email.com": "senha123"}
INVALIDO = b'{"nome": '

PRODUTO = {"nome": "Livro Azul", "descricao": "Capa dura", "preco": 50.5, "estoque": 7, "categoria": "livros"}


def sem(campo):
    return {k: v for k, v in PRODUTO.items() if k != campo}


def item(produto, quantidade):
    return {"produto_id": produto, "quantidade": quantidade}


CASOS = [
    ("índice", "GET", "/"),
    ("health", "GET", "/health"),
    ("rota inexistente", "GET", "/nada"),
    ("método não permitido", "DELETE", "/produtos"),
    # produtos
    ("produtos", "GET", "/produtos"),
    ("produto", "GET", "/produtos/1"),
    ("produto inexistente", "GET", "/produtos/999"),
    ("busca sem filtro", "GET", "/produtos/busca"),
    ("busca por termo", "GET", "/produtos/busca?q=Gamer"),
    ("busca por categoria e preço", "GET", "/produtos/busca?categoria=informatica&preco_min=100&preco_max=500"),
    ("busca sem resultado", "GET", "/produtos/busca?q=zzz"),
    ("busca com preço inválido", "GET", "/produtos/busca?preco_min=abc"),
    ("busca com preço zero", "GET", "/produtos/busca?preco_min=0&preco_max=0"),
    ("cria produto", "POST", "/produtos", PRODUTO),
    ("cria produto mínimo", "POST", "/produtos", {"nome": "Bloco", "preco": 0, "estoque": 0}),
    ("cria sem nome", "POST", "/produtos", sem("nome")),
    ("cria sem preço", "POST", "/produtos", sem("preco")),
    ("cria sem estoque", "POST", "/produtos", sem("estoque")),
    ("cria com corpo vazio", "POST", "/produtos", {}),
    ("cria sem corpo", "POST", "/produtos"),
    ("cria com JSON inválido", "POST", "/produtos", INVALIDO),
    ("cria com preço negativo", "POST", "/produtos", {**PRODUTO, "preco": -1}),
    ("cria com estoque negativo", "POST", "/produtos", {**PRODUTO, "estoque": -1}),
    ("cria com nome curto", "POST", "/produtos", {**PRODUTO, "nome": "a"}),
    ("cria com nome longo", "POST", "/produtos", {**PRODUTO, "nome": "a" * 201}),
    ("cria com categoria inválida", "POST", "/produtos", {**PRODUTO, "categoria": "x"}),
    ("cria com preço texto", "POST", "/produtos", {**PRODUTO, "preco": "caro"}),
    ("atualiza produto", "PUT", "/produtos/11", {**PRODUTO, "preco": 60}),
    ("atualiza sem opcionais", "PUT", "/produtos/12", {"nome": "Bloco B", "preco": 1, "estoque": 2}),
    ("atualiza com nome curto e categoria livre", "PUT", "/produtos/12", {**PRODUTO, "nome": "a", "categoria": "x"}),
    ("atualiza inexistente", "PUT", "/produtos/999", PRODUTO),
    ("atualiza inexistente com corpo vazio", "PUT", "/produtos/999", {}),
    ("atualiza com corpo vazio", "PUT", "/produtos/11", {}),
    ("atualiza sem nome", "PUT", "/produtos/11", sem("nome")),
    ("atualiza sem preço", "PUT", "/produtos/11", sem("preco")),
    ("atualiza sem estoque", "PUT", "/produtos/11", sem("estoque")),
    ("atualiza com preço negativo", "PUT", "/produtos/11", {**PRODUTO, "preco": -1}),
    ("atualiza com estoque negativo", "PUT", "/produtos/11", {**PRODUTO, "estoque": -1}),
    ("atualiza com JSON inválido", "PUT", "/produtos/11", INVALIDO),
    ("produtos após escrita", "GET", "/produtos"),
    # usuários e login
    ("usuários", "GET", "/usuarios"),
    ("usuário", "GET", "/usuarios/2"),
    ("usuário inexistente", "GET", "/usuarios/999"),
    ("cria usuário", "POST", "/usuarios", {"nome": "Ana", "email": "ana@email.com", "senha": "segredo-ana"}),
    ("cria usuário com email repetido", "POST", "/usuarios", {"nome": "Ana 2", "email": "ana@email.com", "senha": "outra-ana"}),
    ("cria usuário ignora tipo", "POST", "/usuarios", {"nome": "Bia", "email": "bia@email.com", "senha": "segredo-bia", "tipo": "admin"}),
    ("cria usuário sem senha", "POST", "/usuarios", {"nome": "Ana", "email": "a@a.com"}),
    ("cria usuário com corpo vazio", "POST", "/usuarios", {}),
    ("cria usuário com JSON inválido", "POST", "/usuarios", INVALIDO),
    ("usuários após escrita", "GET", "/usuarios"),
    *[(f"login de seed {email}", "POST", "/login", {"email": email, "senha": senha}) for email, senha in SENHAS_SEED.items()],
    ("login do primeiro com email repetido", "POST", "/login", {"email": "ana@email.com", "senha": "segredo-ana"}),
    ("login do segundo com email repetido", "POST", "/login", {"email": "ana@email.com", "senha": "outra-ana"}),
    ("login com senha errada", "POST", "/login", {"email": "joao@email.com", "senha": "x"}),
    ("login com email inexistente", "POST", "/login", {"email": "x@x.com", "senha": "x"}),
    ("login sem senha", "POST", "/login", {"email": "joao@email.com"}),
    ("login com corpo vazio", "POST", "/login", {}),
    ("login com JSON inválido", "POST", "/login", INVALIDO),
    # pedidos e relatório: o faturamento passa por todas as faixas de desconto
    ("relatório sem pedidos", "GET", "/relatorios/vendas"),
    ("pedido com um item", "POST", "/pedidos", {"usuario_id": 2, "itens": [item(8, 1)]}),
    ("relatório sem desconto", "GET", "/relatorios/vendas"),
    ("pedido com vários itens", "POST", "/pedidos", {"usuario_id": 3, "itens": [item(4, 1), item(2, 2)]}),
    ("relatório com desconto de 2%", "GET", "/relatorios/vendas"),
    ("pedido maior", "POST", "/pedidos", {"usuario_id": 2, "itens": [item(1, 1)]}),
    ("relatório com desconto de 5%", "GET", "/relatorios/vendas"),
    ("pedido de usuário inexistente", "POST", "/pedidos", {"usuario_id": 999, "itens": [item(1, 1)]}),
    ("relatório com desconto de 10%", "GET", "/relatorios/vendas"),
    ("pedido sem usuário", "POST", "/pedidos", {"itens": [item(1, 1)]}),
    ("pedido sem itens", "POST", "/pedidos", {"usuario_id": 2, "itens": []}),
    ("pedido com corpo vazio", "POST", "/pedidos", {}),
    ("pedido com JSON inválido", "POST", "/pedidos", INVALIDO),
    ("pedido com produto inexistente", "POST", "/pedidos", {"usuario_id": 2, "itens": [item(999, 1)]}),
    ("pedido sem estoque", "POST", "/pedidos", {"usuario_id": 2, "itens": [item(6, 1), item(1, 999)]}),
    ("pedido com item incompleto", "POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 1}]}),
    *[(f"status {s}", "PUT", "/pedidos/1/status", {"status": s}) for s in ("aprovado", "enviado", "entregue", "cancelado", "pendente")],
    ("status aprovado no pedido 2", "PUT", "/pedidos/2/status", {"status": "aprovado"}),
    ("status cancelado no pedido 3", "PUT", "/pedidos/3/status", {"status": "cancelado"}),
    ("status inválido", "PUT", "/pedidos/1/status", {"status": "x"}),
    ("status com corpo vazio", "PUT", "/pedidos/1/status", {}),
    ("status com JSON inválido", "PUT", "/pedidos/1/status", INVALIDO),
    ("status de pedido inexistente", "PUT", "/pedidos/999/status", {"status": "aprovado"}),
    ("exclui produto vendido", "DELETE", "/produtos/2"),
    ("exclui inexistente", "DELETE", "/produtos/999"),
    ("pedidos", "GET", "/pedidos"),
    ("pedidos do usuário", "GET", "/pedidos/usuario/2"),
    ("pedidos de usuário sem pedido", "GET", "/pedidos/usuario/1"),
    ("produtos após pedidos", "GET", "/produtos"),
    ("relatório final", "GET", "/relatorios/vendas"),
    ("health final", "GET", "/health"),
]
CASOS_ADMIN = [
    ("query select", "POST", "/admin/query", {"sql": "SELECT id, nome FROM produtos ORDER BY id"}, ADMIN),
    ("query com usuários", "POST", "/admin/query", {"sql": "select * from usuarios"}, ADMIN),
    ("query de escrita", "POST", "/admin/query", {"sql": "UPDATE produtos SET estoque = 99 WHERE id = 3"}, ADMIN),
    ("produto após query", "GET", "/produtos/3"),
    ("query sem sql", "POST", "/admin/query", {"x": 1}, ADMIN),
    ("query com SQL inválido", "POST", "/admin/query", {"sql": "SELECT * FROM nada"}, ADMIN),
    ("query com JSON inválido", "POST", "/admin/query", INVALIDO, ADMIN),
    ("reset", "POST", "/admin/reset-db", None, ADMIN),
    ("produtos após reset", "GET", "/produtos"),
    ("usuários após reset", "GET", "/usuarios"),
    ("pedidos após reset", "GET", "/pedidos"),
]


class Contrato(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        casos = CASOS + CASOS_ADMIN
        cls.original, _ = rodar_casos(1, "original", casos)
        cls.atual, cls.log = rodar_casos(1, "atual", casos, {"ADMIN_TOKEN": TOKEN})

    def comparar(self, nome):
        antes, depois = self.original[nome], self.atual[nome]
        self.assertEqual(depois.status, antes.status, depois)
        if antes.json is None:  # página de erro em HTML do framework
            self.assertGreaterEqual(antes.status, 400)
            return
        esperado, obtido = normalizar(antes.json, SENSIVEIS), normalizar(depois.json, SENSIVEIS)
        if antes.status == 500:  # PRJ-10: o texto muda, o formato não
            self.assertEqual(set(obtido), set(esperado))
            return
        if "debug" in esperado:  # PRJ-11: tem teste próprio
            esperado.pop("debug"), obtido.pop("debug")
        self.assertEqual(obtido, esperado)

    def test_rotas(self):
        """PRJ-02 projeto 1: toda rota original devolve o mesmo status e corpo"""
        for nome, *_ in CASOS:
            with self.subTest(caso=nome):
                self.comparar(nome)

    def test_admin_com_token(self):
        """PRJ-04 com o token, /admin/query e /admin/reset-db respondem como a original, sem a coluna senha"""
        for nome, *_ in CASOS_ADMIN:
            with self.subTest(caso=nome):
                self.comparar(nome)
        self.assertNotIn("senha", campos(self.atual["query com usuários"].json))
        self.assertEqual(len(self.atual["query com usuários"].json["dados"]), 6)

    def test_sem_dado_sensivel(self):
        """PRJ-03 projeto 1: nenhuma resposta contém senha, hash ou chave secreta"""
        for nome, r in self.atual.items():
            with self.subTest(caso=nome):
                self.assertFalse(campos(r.json) & SENSIVEIS)
                self.assertNotRegex(r.texto, r"scrypt|pbkdf2|\$2b\$|argon2|admin123|senha123|segredo-|outra-ana|minha-chave")

    def test_log(self):
        """PRJ-07 projeto 1: o log não contém senha, hash nem chave"""
        self.assertNotRegex(self.log, r"scrypt:|pbkdf2:|\$2b\$|argon2|admin123|senha123|segredo-|outra-ana|minha-chave")
        self.assertNotIn(TOKEN, self.log)

    def test_erro_generico(self):
        """PRJ-10 projeto 1: erro inesperado devolve mensagem genérica e registra a exceção no log"""
        erros = [n for n, r in self.original.items() if r.status == 500]
        self.assertGreaterEqual(len(erros), 5)
        for nome in erros:
            with self.subTest(caso=nome):
                mensagem = self.atual[nome].json["erro"]
                self.assertTrue(mensagem)
                self.assertNotEqual(mensagem, self.original[nome].json["erro"])
                self.assertNotRegex(mensagem, r"(?i)no such|sql|syntax|not supported|convert|\bstr\b|KeyError|decode|media type|bad request|quantidade'")
        self.assertRegex(self.log, r"no such table: nada")


class Seguranca(unittest.TestCase):
    def test_sobe_sem_configuracao(self):
        """PRJ-01 projeto 1: sobe na porta 5000 com o comando do README e sem variáveis de ambiente"""
        with Aplicacao(1) as app:
            self.assertEqual(app.chamar("GET", "/").status, 200)

    def test_debug(self):
        """PRJ-11 /health mostra debug false por padrão"""
        with Aplicacao(1) as app:
            self.assertIs(app.chamar("GET", "/health").json["debug"], False)

    def test_admin_recusado(self):
        """PRJ-05 REF-05 sem token válido, as rotas perigosas respondem 403 e nada é executado"""
        apagar = {"sql": "DELETE FROM produtos"}
        for env, tokens in (({}, (None, "", "x")), ({"ADMIN_TOKEN": ""}, (None, "")), ({"ADMIN_TOKEN": TOKEN}, (None, "", "x", TOKEN + "x", "é"))):
            with Aplicacao(1, env=env) as app:
                for token in tokens:
                    cab = {} if token is None else {"X-Admin-Token": token}
                    with self.subTest(env=env, token=token):
                        self.assertEqual(app.chamar("POST", "/admin/query", apagar, cab).status, 403)
                        self.assertEqual(app.chamar("POST", "/admin/query", INVALIDO, cab).status, 403)
                        self.assertEqual(app.chamar("POST", "/admin/reset-db", None, cab).status, 403)
                self.assertEqual(len(app.chamar("GET", "/produtos").json["dados"]), 10)

    def test_sem_segredo_no_codigo(self):
        """PRJ-06 projeto 1: chaves e tokens vêm do ambiente, sem valor secreto no código"""
        codigo = fontes(1)
        self.assertNotIn("minha-chave-super-secreta", "\n".join(codigo.values()))
        for nome, texto in codigo.items():
            with self.subTest(arquivo=nome):
                self.assertNotRegex(texto, r"(?i)(secret_key|admin_token|api_key)[\"'\]]*\s*[=:]\s*[\"'][^\"']+[\"']")
        self.assertRegex("\n".join(codigo.values()), r"environ|getenv")

    def test_senhas_com_hash(self):
        """PRJ-08 projeto 1: senhas gravadas com hash e salt, e logins de seed mantidos"""
        with Aplicacao(1) as app:
            app.chamar("POST", "/usuarios", {"nome": "A", "email": "a@a.com", "senha": "123456"})
            senhas = ler_senhas(app)
            self.assertEqual(len(senhas), 4)
            for senha in senhas.values():
                self.assertRegex(senha, r"^(scrypt:|pbkdf2:|\$2[aby]\$|\$argon2)")
            self.assertNotEqual(senhas["joao@email.com"], senhas["a@a.com"], "mesma senha com o mesmo hash: sem salt")
            for email, senha in SENHAS_SEED.items():
                self.assertEqual(app.chamar("POST", "/login", {"email": email, "senha": senha}).status, 200)

    def test_injecao(self):
        """PRJ-09 sintaxe SQL é tratada como dado em todas as rotas"""
        aspas = "D'Água'); DROP TABLE produtos; --"
        with Aplicacao(1) as app:
            for corpo in ({"email": "' OR 1=1 --", "senha": "x"}, {"email": "admin@loja.com' --", "senha": "x"},
                          {"email": "admin@loja.com", "senha": "' OR '1'='1"}):
                self.assertEqual(app.chamar("POST", "/login", corpo).status, 401)
            r = app.chamar("POST", "/produtos", {**PRODUTO, "nome": aspas, "descricao": aspas})
            self.assertEqual(r.status, 201)
            novo = r.json["dados"]["id"]
            self.assertEqual(app.chamar("GET", f"/produtos/{novo}").json["dados"]["nome"], aspas)
            self.assertEqual(app.chamar("PUT", f"/produtos/{novo}", {**PRODUTO, "nome": aspas, "categoria": aspas}).status, 200)
            self.assertEqual(app.chamar("GET", f"/produtos/{novo}").json["dados"]["categoria"], aspas)
            r = app.chamar("POST", "/usuarios", {"nome": aspas, "email": aspas, "senha": aspas})
            self.assertEqual(r.status, 201)
            self.assertEqual(app.chamar("GET", f"/usuarios/{r.json['dados']['id']}").json["dados"]["email"], aspas)
            self.assertEqual(app.chamar("POST", "/login", {"email": aspas, "senha": aspas}).status, 200)
            for busca in ("q=%27%20OR%201%3D1%20--", "categoria=%27%20OR%20%271%27%3D%271"):
                r = app.chamar("GET", f"/produtos/busca?{busca}")
                self.assertEqual((r.status, r.json["total"]), (200, 0))
            # Q14: id com SQL responde como qualquer id não numérico, e nada é gravado.
            for pedido in ({"usuario_id": 2, "itens": [item("1 OR 1=1", 1)]}, {"usuario_id": 2, "itens": [item("abc", 1)]},
                           {"usuario_id": "2, 'x', 0) --", "itens": [item(1, 1)]}):
                self.assertEqual(app.chamar("POST", "/pedidos", pedido).status, 500)
            self.assertEqual(app.chamar("GET", "/pedidos").json["dados"], [])
            self.assertEqual(app.chamar("GET", "/produtos/1").json["dados"]["estoque"], 10)
            self.assertEqual(len(app.chamar("GET", "/produtos").json["dados"]), 11)

    def test_banco_antigo(self):
        """PRJ-15 um loja.db da versão original tem as senhas convertidas uma única vez e mantém os logins"""
        with Aplicacao(1, "original") as app:
            app.chamar("POST", "/usuarios", {"nome": "Antigo", "email": "antigo@email.com", "senha": "senha-antiga"})
            app.chamar("POST", "/pedidos", {"usuario_id": 4, "itens": [item(8, 1)]})
            app.parar()
            banco = (app.pasta / "loja.db").read_bytes()
        logins = {**SENHAS_SEED, "antigo@email.com": "senha-antiga"}
        with Aplicacao(1, arquivos={"loja.db": banco}) as app:
            for email, senha in logins.items():
                self.assertEqual(app.chamar("POST", "/login", {"email": email, "senha": senha}).status, 200, email)
            self.assertEqual(len(app.chamar("GET", "/pedidos/usuario/4").json["dados"]), 1)
            convertidas = ler_senhas(app)
            self.assertFalse(set(convertidas.values()) & set(logins.values()))
            app.parar()
            app.iniciar()
            self.assertEqual(ler_senhas(app), convertidas, "converteu de novo")
            self.assertEqual(app.chamar("POST", "/login", {"email": "antigo@email.com", "senha": "senha-antiga"}).status, 200)

    def test_total_do_pedido(self):
        """PRJ-02 projeto 1: o total de um pedido com vários itens é o mesmo valor do original"""
        def totais(versao):
            with Aplicacao(1, versao) as app:
                criados = [app.chamar("POST", "/pedidos", {"usuario_id": 2, "itens": [
                    {"produto_id": p, "quantidade": q} for p in produtos]}).json["dados"]["total"]
                    for produtos, q in (((2, 3, 5), 1), ((2, 8, 10), 3))]
                return criados, [p["total"] for p in app.chamar("GET", "/pedidos").json["dados"]]

        self.assertEqual(totais("atual"), totais("original"))

    def test_admin_nao_copia_senha(self):
        """PRJ-03 /admin/query não copia a senha para outra coluna, e as demais escritas funcionam"""
        def sql(app, comando):
            return app.chamar("POST", "/admin/query", {"sql": comando}, ADMIN)

        with Aplicacao(1, env={"ADMIN_TOKEN": TOKEN}) as app:
            for comando in ("UPDATE produtos SET descricao = (SELECT senha FROM usuarios WHERE id = 1) WHERE id = 1",
                            "CREATE TABLE copia AS SELECT senha s FROM usuarios",
                            "INSERT INTO produtos (nome, descricao) SELECT nome, senha FROM usuarios"):
                with self.subTest(sql=comando):
                    self.assertEqual(sql(app, comando).status, 500)
            self.assertNotRegex(app.chamar("GET", "/produtos").texto, "scrypt:|pbkdf2:")
            for comando in ("UPDATE usuarios SET nome = 'Novo' WHERE id = 1", "ALTER TABLE usuarios ADD COLUMN extra TEXT",
                            "DELETE FROM usuarios WHERE id = 3",
                            "INSERT INTO usuarios (nome, email, senha) VALUES ('a', 'a@a.com', 'x')"):
                with self.subTest(sql=comando):
                    self.assertEqual(sql(app, comando).status, 200)
            r = app.chamar("POST", "/login", {"email": "admin@loja.com", "senha": "admin123"})
            self.assertEqual(r.status, 200, "o hash gravado foi alterado")

    def test_produto_repetido(self):
        """PRJ-17 pedido que repete o produto além do estoque é recusado sem gravar nada"""
        with Aplicacao(1) as app:
            r = app.chamar("POST", "/pedidos", {"usuario_id": 2, "itens": [item(2, 1), item(6, 5), item(6, 5)]})
            self.assertEqual((r.status, r.json), (400, {"erro": "Estoque insuficiente para Cadeira Gamer", "sucesso": False}))
            self.assertEqual(app.chamar("GET", "/pedidos").json["dados"], [])
            self.assertEqual([app.chamar("GET", f"/produtos/{n}").json["dados"]["estoque"] for n in (2, 6)], [50, 8])
            r = app.chamar("POST", "/pedidos", {"usuario_id": 2, "itens": [item(6, 5), item(6, 3)]})
            self.assertEqual(r.status, 201)

    def test_pedidos_simultaneos(self):
        """PRJ-02 projeto 1: pedidos simultâneos respeitam o estoque e não perdem escrita"""
        with Aplicacao(1) as app:
            with ThreadPoolExecutor(20) as grupo:
                respostas = list(grupo.map(
                    lambda _: app.chamar("POST", "/pedidos", {"usuario_id": 2, "itens": [item(6, 1)]}).status, range(20)))
            self.assertEqual((respostas.count(201), respostas.count(400)), (8, 12))
            self.assertEqual(app.chamar("GET", "/produtos/6").json["dados"]["estoque"], 0)
            self.assertEqual(len(app.chamar("GET", "/pedidos").json["dados"]), 8)


class Estrutura(unittest.TestCase):
    def test_mvc(self):
        """REF-02 projeto 1: models, controllers, rotas, configuração e erros em módulos separados"""
        codigo = fontes(1)
        for camada in (r"models/", r"controllers/", r"(views|routes)/", r"config", r"(middlewares?|errors?|handlers?)"):
            achados = [a for a in codigo if re.search(rf"(^|/){camada}", a) and not a.endswith("__init__.py")]
            self.assertTrue(achados, camada)
        sql = re.compile(r"\b(SELECT .+ FROM|INSERT INTO|DELETE FROM|UPDATE \w+ SET)\b")
        for a, texto in codigo.items():
            if re.search(r"(controllers|views|routes)/", a) or a == "app.py":
                self.assertNotRegex(texto, sql, a)
        self.assertFalse(re.search(r"\.route\(|add_url_rule", codigo["app.py"]))


def ler_senhas(app):
    """{email: senha gravada} no banco da aplicação."""
    arquivo = next(app.pasta.rglob("*.db"))
    with closing(sqlite3.connect(f"file:{arquivo}?mode=ro", uri=True)) as con:
        return dict(con.execute("SELECT email, senha FROM usuarios"))


if __name__ == "__main__":
    unittest.main()
