const { User } = require('../models/userModel');

class UserRepository {
  constructor(db) {
    this.db = db;
  }

  async findByEmail(email) {
    const row = await this.db.get('SELECT id, name, email, pass AS passwordHash FROM users WHERE email = ?', [email]);
    return row && new User(row);
  }

  async create({ name, email, passwordHash }) {
    const { lastID } = await this.db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
    return new User({ id: lastID, name, email, passwordHash });
  }

  /** Devolve true se algum usuário foi apagado. */
  async remove(id) {
    const { changes } = await this.db.run('DELETE FROM users WHERE id = ?', [id]);
    return changes > 0;
  }
}

module.exports = UserRepository;
