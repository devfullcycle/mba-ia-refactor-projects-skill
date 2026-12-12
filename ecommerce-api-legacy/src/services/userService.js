const { User } = require('../models/userModel');
const { NotFoundError } = require('../utils/errors');

class UserService {
  constructor({ users, enrollments, withTransaction }) {
    this.users = users;
    this.enrollments = enrollments;
    this.withTransaction = withTransaction;
  }

  /** Apaga o usuário. Se ele tiver matrículas, apaga só os dados pessoais, para preservar o histórico de pagamentos. */
  async remove(id) {
    await this.withTransaction(async () => {
      const user = await this.users.findById(id);
      const anonymized = User.anonymized(id);
      if (!user || user.email === anonymized.email) throw new NotFoundError('Usuário não encontrado');

      if (await this.enrollments.existsForUser(id)) await this.users.update(anonymized);
      else await this.users.remove(id);
    });
  }
}

module.exports = UserService;
