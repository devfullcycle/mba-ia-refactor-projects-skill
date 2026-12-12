const { ConflictError, NotFoundError } = require('../utils/errors');

class UserService {
  constructor({ users, withTransaction }) {
    this.users = users;
    this.withTransaction = withTransaction;
  }

  async remove(id) {
    const removed = await this.withTransaction(() => this.users.remove(id)).catch((err) => {
      if (err.code === 'SQLITE_CONSTRAINT') throw new ConflictError('Usuário possui matrículas ou pagamentos vinculados');
      throw err;
    });
    if (!removed) throw new NotFoundError('Usuário não encontrado');
  }
}

module.exports = UserService;
