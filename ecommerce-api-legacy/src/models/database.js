const crypto = require('crypto');
const sqlite3 = require('sqlite3').verbose();
const config = require('../config/config');
const { hashPassword } = require('../utils/security');

class Database {
    constructor() {
        this.db = null;
        this._txQueue = Promise.resolve();
    }

    connect(dbPath = ':memory:') {
        if (!this.db) {
            this.db = new sqlite3.Database(dbPath);
        }
        return this.db;
    }

    getDb() {
        if (!this.db) {
            return this.connect();
        }
        return this.db;
    }

    run(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.getDb().run(sql, params, function (err) {
                if (err) {
                    return reject(err);
                }
                resolve({ lastID: this.lastID, changes: this.changes });
            });
        });
    }

    get(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.getDb().get(sql, params, (err, row) => {
                if (err) {
                    return reject(err);
                }
                resolve(row);
            });
        });
    }

    all(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.getDb().all(sql, params, (err, rows) => {
                if (err) {
                    return reject(err);
                }
                resolve(rows);
            });
        });
    }

    /**
     * Executa um bloco assíncrono dentro de uma transação SQLite atômica
     * com fila sequencial para evitar sobreposição de BEGIN TRANSACTION.
     * @param {Function} fn
     * @returns {Promise<*>}
     */
    transaction(fn) {
        const execute = async () => {
            await this.run('BEGIN TRANSACTION');
            try {
                const result = await fn();
                await this.run('COMMIT');
                return result;
            } catch (error) {
                try {
                    await this.run('ROLLBACK');
                } catch (rollbackError) {
                    console.error('[DB] Erro ao executar ROLLBACK:', rollbackError);
                }
                throw error;
            }
        };

        const resultPromise = this._txQueue.then(execute, execute);
        this._txQueue = resultPromise.catch(() => {});
        return resultPromise;
    }

    async initDb() {
        this.getDb();

        await this.run('PRAGMA foreign_keys = ON;');

        await this.run(`
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                pass TEXT NOT NULL
            )
        `);

        await this.run(`
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                price REAL NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            )
        `);

        await this.run(`
            CREATE TABLE IF NOT EXISTS enrollments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                course_id INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
            )
        `);

        await this.run(`
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                enrollment_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (enrollment_id) REFERENCES enrollments(id) ON DELETE CASCADE
            )
        `);

        await this.run(`
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                created_at DATETIME NOT NULL
            )
        `);

        // Seeds sem senha literal trivial: lê de SEED_USER_PASSWORD ou gera aleatoriamente no boot local
        const existingUser = await this.get('SELECT id FROM users WHERE email = ?', ['leonan@fullcycle.com.br']);
        if (!existingUser) {
            const seedPassword = config.seedUserPassword || crypto.randomBytes(16).toString('hex');
            if (!config.seedUserPassword && config.nodeEnv === 'development') {
                console.log(`[SEED] Senha aleatória gerada para usuário seed (leonan@fullcycle.com.br): ${seedPassword}`);
            }
            const seedPassHash = hashPassword(seedPassword);

            const userInsert = await this.run(
                'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
                ['Leonan', 'leonan@fullcycle.com.br', seedPassHash]
            );
            const firstCourseInsert = await this.run(
                'INSERT INTO courses (title, price, active) VALUES (?, ?, ?)',
                ['Clean Architecture', 997.00, 1]
            );
            await this.run(
                'INSERT INTO courses (title, price, active) VALUES (?, ?, ?)',
                ['Docker', 497.00, 1]
            );
            const enrollmentInsert = await this.run(
                'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
                [userInsert.lastID, firstCourseInsert.lastID]
            );
            await this.run(
                'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
                [enrollmentInsert.lastID, 997.00, 'PAID']
            );
        }
    }

    close() {
        return new Promise((resolve, reject) => {
            if (this.db) {
                this.db.close((err) => {
                    if (err) return reject(err);
                    this.db = null;
                    resolve();
                });
            } else {
                resolve();
            }
        });
    }
}

const databaseInstance = new Database();
databaseInstance.Database = Database;
module.exports = databaseInstance;
