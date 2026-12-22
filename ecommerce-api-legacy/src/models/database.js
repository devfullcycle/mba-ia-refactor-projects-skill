const sqlite3 = require('sqlite3');

/** Adapta a API de callbacks do driver para promises. */
class Connection {
    constructor(driver) {
        this.driver = driver;
    }

    static open(path) {
        return new Promise((resolve, reject) => {
            const driver = new sqlite3.Database(path, (err) => (err ? reject(err) : resolve(new Connection(driver))));
        });
    }

    run(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.driver.run(sql, params, function onRun(err) {
                if (err) reject(err);
                else resolve({ lastID: this.lastID, changes: this.changes });
            });
        });
    }

    get(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.driver.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
        });
    }

    all(sql, params = []) {
        return new Promise((resolve, reject) => {
            this.driver.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
        });
    }
}

/**
 * O SQLite em memória obriga a usar uma única conexão. Todas as operações passam
 * por uma fila, para que nenhuma entre no meio da transação de outra requisição.
 */
class Database {
    constructor(connection) {
        this.connection = connection;
        this.queue = Promise.resolve();
    }

    enqueue(work) {
        const execution = this.queue.then(work);
        // A falha chega a quem chamou por `execution`; a fila segue para a próxima operação.
        this.queue = execution.catch(() => {});
        return execution;
    }

    run(sql, params) {
        return this.enqueue(() => this.connection.run(sql, params));
    }

    get(sql, params) {
        return this.enqueue(() => this.connection.get(sql, params));
    }

    all(sql, params) {
        return this.enqueue(() => this.connection.all(sql, params));
    }

    /**
     * Executa `work(connection)` em uma transação, com rollback em caso de erro.
     * Dentro de `work`, use só a conexão recebida: usar este objeto bloquearia a fila.
     */
    transaction(work) {
        return this.enqueue(async () => {
            await this.connection.run('BEGIN');
            try {
                const result = await work(this.connection);
                await this.connection.run('COMMIT');
                return result;
            } catch (err) {
                await this.connection.run('ROLLBACK');
                throw err;
            }
        });
    }
}

async function openDatabase(path) {
    return new Database(await Connection.open(path));
}

module.exports = { Database, openDatabase };
