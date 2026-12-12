const sqlite3 = require('sqlite3');

const SCHEMA = `
  PRAGMA foreign_keys = ON;

  CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    pass TEXT NOT NULL
  );
  CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    price REAL NOT NULL,
    active INTEGER NOT NULL
  );
  CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE RESTRICT
  );
  CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY,
    enrollment_id INTEGER NOT NULL UNIQUE REFERENCES enrollments(id) ON DELETE RESTRICT,
    amount REAL NOT NULL,
    status TEXT NOT NULL
  );
  CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY,
    action TEXT NOT NULL,
    created_at DATETIME NOT NULL
  );
  CREATE INDEX IF NOT EXISTS idx_enrollments_course ON enrollments(course_id);
  CREATE INDEX IF NOT EXISTS idx_enrollments_user ON enrollments(user_id);
`;

/** Expõe o driver sqlite3 (baseado em callbacks) como Promises. */
class Database {
  constructor(connection) {
    this.connection = connection;
  }

  static open(path) {
    return new Promise((resolve, reject) => {
      const connection = new sqlite3.Database(path, (err) => (err ? reject(err) : resolve(new Database(connection))));
    });
  }

  run(sql, params = []) {
    return new Promise((resolve, reject) => {
      // function: o driver devolve lastID e changes em `this`
      this.connection.run(sql, params, function onRun(err) {
        if (err) reject(err);
        else resolve({ lastID: this.lastID, changes: this.changes });
      });
    });
  }

  get(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.connection.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
  }

  all(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.connection.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });
  }

  exec(sql) {
    return new Promise((resolve, reject) => {
      this.connection.exec(sql, (err) => (err ? reject(err) : resolve()));
    });
  }
}

async function createDatabase(path) {
  const db = await Database.open(path);
  await db.exec(SCHEMA);
  return db;
}

/**
 * Devolve `withTransaction(work)`. Como a conexão é única, as transações passam
 * por uma fila, para que duas requisições não intercalem BEGIN e COMMIT.
 */
function createTransactionRunner(db) {
  let queue = Promise.resolve();

  return function withTransaction(work) {
    const execution = queue.then(async () => {
      await db.run('BEGIN');
      try {
        const result = await work();
        await db.run('COMMIT');
        return result;
      } catch (err) {
        await db.run('ROLLBACK');
        throw err;
      }
    });
    queue = execution.catch(() => {}); // a fila continua; quem chamou recebe o erro por `execution`
    return execution;
  };
}

module.exports = { createDatabase, createTransactionRunner };
