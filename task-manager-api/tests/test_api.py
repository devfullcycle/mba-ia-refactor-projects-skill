"""Script de validação automatizada de integridade e segurança dos endpoints da API refatorada."""
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from sqlalchemy import event, text

base_dir = str(Path(__file__).resolve().parent.parent)
if base_dir not in sys.path:
    sys.path.insert(0, base_dir)

from app import create_app
from config.settings import Config
from database import db
from models.task import Task
from models.user import User
from seed import seed_data


class TestTaskManagerAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._tmpdir = tempfile.TemporaryDirectory()
        db_path = Path(cls._tmpdir.name) / 'test_tasks.db'

        class TestConfig(Config):
            TESTING = True
            DEBUG = False
            FLASK_ENV = 'testing'
            SECRET_KEY = 'test-secret-key-with-sufficient-entropy'
            _RAW_SECRET_KEY = 'test-secret-key-with-sufficient-entropy'
            SQLALCHEMY_DATABASE_URI = f'sqlite:///{db_path.as_posix()}'

        cls.app = create_app(TestConfig)
        cls.client = cls.app.test_client()
        cls.seed_passwords = seed_data(cls.app)

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.session.remove()
            db.engine.dispose()
        cls._tmpdir.cleanup()

    def test_01_root_and_health(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn('Task Manager API', res.get_json()['message'])

        res = self.client.get('/health')
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body['status'], 'ok')
        self.assertEqual(body['database'], 'connected')

        # Verbo HTTP não permitido rejeitado explicitamente
        res_post = self.client.post('/health')
        self.assertEqual(res_post.status_code, 405)

    def test_02_get_tasks_with_joined_names_and_no_n_plus_1(self):
        queries = []

        def _count_queries(_conn, _cursor, statement, _params, _context, _executemany):
            if statement.strip().upper().startswith('SELECT'):
                queries.append(statement)

        with self.app.app_context():
            event.listen(db.engine, 'before_cursor_execute', _count_queries)
            try:
                res = self.client.get('/tasks')
            finally:
                event.remove(db.engine, 'before_cursor_execute', _count_queries)

        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)
        self.assertEqual(len(queries), 1, f"Esperada 1 query SQL em GET /tasks, executadas {len(queries)}")
        first_task = data[0]
        self.assertIn('title', first_task)
        self.assertIn('user_name', first_task)
        self.assertIn('category_name', first_task)
        self.assertIn('overdue', first_task)

    def test_03_get_task_by_id(self):
        res = self.client.get('/tasks/1')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data['id'], 1)
        self.assertIn('overdue', data)

        res_404 = self.client.get('/tasks/99999')
        self.assertEqual(res_404.status_code, 404)

    def test_04_create_and_update_task(self):
        new_task = {
            'title': 'Nova tarefa de teste',
            'description': 'Descrição teste unitário',
            'status': 'pending',
            'priority': 2,
            'user_id': 1,
            'category_id': 1,
            'due_date': '2026-12-31',
            'tags': ['refactor', 'test']
        }
        res = self.client.post('/tasks', json=new_task)
        self.assertEqual(res.status_code, 201)
        created = res.get_json()
        self.assertEqual(created['title'], 'Nova tarefa de teste')
        task_id = created['id']

        res_put = self.client.put(f'/tasks/{task_id}', json={'status': 'done', 'priority': 1})
        self.assertEqual(res_put.status_code, 200)
        updated = res_put.get_json()
        self.assertEqual(updated['status'], 'done')
        self.assertEqual(updated['priority'], 1)

        res_del = self.client.delete(f'/tasks/{task_id}')
        self.assertEqual(res_del.status_code, 200)

    def test_05_task_search_and_stats(self):
        res = self.client.get('/tasks/search?q=autenticacao&priority=abc')
        self.assertEqual(res.status_code, 200)
        self.assertIsInstance(res.get_json(), list)

        res_stats = self.client.get('/tasks/stats')
        self.assertEqual(res_stats.status_code, 200)
        stats = res_stats.get_json()
        self.assertIn('total', stats)
        self.assertIn('completion_rate', stats)

    def test_06_users_and_security(self):
        res = self.client.get('/users')
        self.assertEqual(res.status_code, 200)
        users = res.get_json()
        self.assertGreater(len(users), 0)

        for u in users:
            self.assertNotIn('password', u, "Vulnerabilidade: senha exposta no DTO de usuário!")
            self.assertIn('task_count', u)

    def test_07_user_detail_and_tasks(self):
        res = self.client.get('/users/1')
        self.assertEqual(res.status_code, 200)
        user = res.get_json()
        self.assertNotIn('password', user)
        self.assertIn('tasks', user)

        res_tasks = self.client.get('/users/1/tasks')
        self.assertEqual(res_tasks.status_code, 200)
        self.assertIsInstance(res_tasks.get_json(), list)

    def test_08_login_and_password_hashing(self):
        admin_pwd = self.seed_passwords['joao@email.com']
        res = self.client.post('/login', json={'email': 'joao@email.com', 'password': admin_pwd})
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertIn('token', body)
        self.assertNotIn('password', body['user'])

        res_bad = self.client.post('/login', json={'email': 'joao@email.com', 'password': 'wrong'})
        self.assertEqual(res_bad.status_code, 401)

        # Garantir que hashes MD5 legados não são aceitos
        with self.app.app_context():
            u = User(name='Legacy', email='legacy@test.com')
            u.password = '81dc9bdb52d04dc20036dbd8313ed055'  # md5('1234')
            self.assertFalse(u.check_password('1234'))
            with self.assertRaises(ValueError):
                u.set_password('')

    def test_09_categories_crud_and_safe_disassociation(self):
        res = self.client.get('/categories')
        self.assertEqual(res.status_code, 200)
        cats = res.get_json()
        self.assertGreater(len(cats), 0)
        self.assertIn('task_count', cats[0])

        res_post = self.client.post('/categories', json={'name': 'QA & Testes', 'color': '#1abc9c'})
        self.assertEqual(res_post.status_code, 201)
        cat_id = res_post.get_json()['id']

        res_put = self.client.put(f'/categories/{cat_id}', json={'name': 'QA Automatizado'})
        self.assertEqual(res_put.status_code, 200)
        self.assertEqual(res_put.get_json()['name'], 'QA Automatizado')

        res_task = self.client.post('/tasks', json={
            'title': 'Tarefa com categoria temporária',
            'category_id': cat_id,
            'user_id': 1
        })
        self.assertEqual(res_task.status_code, 201)
        temp_task_id = res_task.get_json()['id']

        res_del = self.client.delete(f'/categories/{cat_id}')
        self.assertEqual(res_del.status_code, 200)

        res_cat_check = self.client.get('/categories')
        cat_ids = [c['id'] for c in res_cat_check.get_json()]
        self.assertNotIn(cat_id, cat_ids)

        res_task_check = self.client.get(f'/tasks/{temp_task_id}')
        self.assertEqual(res_task_check.status_code, 200)
        self.assertIsNone(res_task_check.get_json()['category_id'])

    def test_10_reports(self):
        res = self.client.get('/reports/summary')
        self.assertEqual(res.status_code, 200)
        rep = res.get_json()
        self.assertIn('overview', rep)
        self.assertIn('tasks_by_status', rep)
        self.assertIn('user_productivity', rep)

        res_user = self.client.get('/reports/user/1')
        self.assertEqual(res_user.status_code, 200)
        user_rep = res_user.get_json()
        self.assertIn('statistics', user_rep)

    def test_11_user_deletion_cascade_orm_and_native_sqlite(self):
        # 1) Via HTTP / ORM cascade
        res_u1 = self.client.post('/users', json={
            'name': 'Temp Cascade ORM',
            'email': 'cascade_orm@test.com',
            'password': 'StrongPassword123!'
        })
        self.assertEqual(res_u1.status_code, 201)
        u1_id = res_u1.get_json()['id']
        self.assertNotIn('password', res_u1.get_json())

        res_t1 = self.client.post('/tasks', json={'title': 'Task ORM Cascade', 'user_id': u1_id})
        self.assertEqual(res_t1.status_code, 201)

        res_del = self.client.delete(f'/users/{u1_id}')
        self.assertEqual(res_del.status_code, 200)

        with self.app.app_context():
            orphans_orm = Task.query.filter_by(user_id=u1_id).count()
            self.assertEqual(orphans_orm, 0)

        # 2) Via SQL direto (validando PRAGMA foreign_keys=ON e ON DELETE CASCADE nativo)
        res_u2 = self.client.post('/users', json={
            'name': 'Temp Cascade SQL',
            'email': 'cascade_sql@test.com',
            'password': 'StrongPassword123!'
        })
        self.assertEqual(res_u2.status_code, 201)
        u2_id = res_u2.get_json()['id']
        res_t2 = self.client.post('/tasks', json={'title': 'Task SQL Cascade', 'user_id': u2_id})
        self.assertEqual(res_t2.status_code, 201)

        with self.app.app_context():
            fk_status = db.session.execute(text('PRAGMA foreign_keys')).scalar()
            self.assertEqual(fk_status, 1)
            db.session.execute(text('DELETE FROM users WHERE id = :uid'), {'uid': u2_id})
            db.session.commit()
            orphans_sql = Task.query.filter_by(user_id=u2_id).count()
            self.assertEqual(orphans_sql, 0)

    def test_12_config_validation_and_zero_deprecation_warnings(self):
        class InvalidProdConfig(Config):
            FLASK_ENV = 'production'
            SECRET_KEY = ''
            _RAW_SECRET_KEY = ''

        with self.assertRaises(ValueError):
            InvalidProdConfig.validate()

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always', DeprecationWarning)
            self.client.get('/health')
            self.client.get('/tasks')
            self.client.get('/reports/summary')
        dep_warnings = [w for w in caught if issubclass(w.category, DeprecationWarning)]
        self.assertEqual(len(dep_warnings), 0, f"DeprecationWarnings encontrados: {dep_warnings}")


if __name__ == '__main__':
    unittest.main()
