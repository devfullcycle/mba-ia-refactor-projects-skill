const { User } = require('../models/userModel');

class UserRepository {
  constructor(db) {
    this.db = db;
  }

  async findByEmail(email) {
    const row = await this.db.get('SELECT id, name, email, pass AS passwordHash FROM users WHERE email = ?', [email]);
    return row && new User(row);
  }

  async findById(id) {
    const row = await this.db.get('SELECT id, name, email, pass AS passwordHash FROM users WHERE id = ?', [id]);
    return row && new User(row);
  }

  async create({ name, email, passwordHash }) {
    const { lastID } = await this.db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
    return new User({ id: lastID, name, email, passwordHash });
  }

  async update({ id, name, email, passwordHash }) {
    await this.db.run('UPDATE users SET name = ?, email = ?, pass = ? WHERE id = ?', [name, email, passwordHash, id]);
  }

  async remove(id) {
    await this.db.run('DELETE FROM users WHERE id = ?', [id]);
  }
}

module.exports = UserRepository;
