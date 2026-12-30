// Sem verbose(): ele inclui os parâmetros das queries (email, hash de senha) nos erros, que vão para o log.
const sqlite3 = require('sqlite3');

function openDriver(filename) {
    return new Promise((resolve, reject) => {
        const driver = new sqlite3.Database(filename, (err) => (err ? reject(err) : resolve(driver)));
    });
}

function createExecutor(driver) {
    const query = (method) => (sql, params = []) =>
        new Promise((resolve, reject) => {
            driver[method](sql, params, (err, result) => (err ? reject(err) : resolve(result)));
        });

    return {
        get: query('get'),
        all: query('all'),
        run: (sql, params = []) =>
            new Promise((resolve, reject) => {
                // O driver entrega lastID e changes em `this`, por isso não é uma arrow function.
                driver.run(sql, params, function (err) {
                    if (err) return reject(err);
                    resolve({ lastID: this.lastID, changes: this.changes });
                });
            }),
    };
}

// Há uma única conexão (exigência do banco :memory:). A fila impede que comandos
// de outras requisições entrem no meio de uma transação aberta.
class Database {
    constructor(driver) {
        this.executor = createExecutor(driver);
        this.queue = Promise.resolve();
    }

    static async open(filename) {
        const db = new Database(await openDriver(filename));
        await db.run('PRAGMA foreign_keys = ON');
        return db;
    }

    run(sql, params) {
        return this.enqueue(() => this.executor.run(sql, params));
    }

    get(sql, params) {
        return this.enqueue(() => this.executor.get(sql, params));
    }

    all(sql, params) {
        return this.enqueue(() => this.executor.all(sql, params));
    }

    // Dentro de `work`, use somente o executor recebido: chamar o próprio Database
    // esperaria pela fila que a transação está ocupando.
    transaction(work) {
        return this.enqueue(async () => {
            await this.executor.run('BEGIN');
            try {
                const result = await work(this.executor);
                await this.executor.run('COMMIT');
                return result;
            } catch (err) {
                // O SQLite pode já ter desfeito a transação; o erro original é o que importa.
                await this.executor.run('ROLLBACK').catch(() => {});
                throw err;
            }
        });
    }

    enqueue(operation) {
        const result = this.queue.then(operation);
        this.queue = result.catch(() => {});
        return result;
    }
}

module.exports = Database;
