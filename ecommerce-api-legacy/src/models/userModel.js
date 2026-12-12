const REMOVED_USER_NAME = 'Usuário removido';

class User {
  constructor({ id, name, email, passwordHash }) {
    this.id = id;
    this.name = name;
    this.email = email;
    this.passwordHash = passwordHash;
  }

  /**
   * Substitui um usuário excluído que tem histórico. O email é único e sem domínio válido, então o checkout
   * nunca o aceita, e nenhuma senha confere com o hash vazio.
   */
  static anonymized(id) {
    return new User({ id, name: REMOVED_USER_NAME, email: `removido-${id}@invalid`, passwordHash: '' });
  }
}

module.exports = { User };
