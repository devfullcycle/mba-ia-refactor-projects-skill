const UNKNOWN_USER_NAME = 'Unknown';

// Em todos os models, `executor` permite participar de uma transação aberta pelo service.
class UserModel {
    constructor(db) {
        this.db = db;
    }

    findByEmail(email, executor = this.db) {
        return executor.get('SELECT id, pass AS passwordHash FROM users WHERE email = ?', [email]);
    }

    async create({ name, email, passwordHash }, executor = this.db) {
        const { lastID } = await executor.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [
            name,
            email,
            passwordHash,
        ]);
        return lastID;
    }

    // Remove os dados pessoais e mantém a linha, para preservar matrículas e pagamentos.
    // Retorna false se o usuário não existe ou já foi excluído.
    async anonymize(id) {
        const { changes } = await this.db.run(
            `UPDATE users SET name = ?, email = NULL, pass = NULL, deleted_at = datetime('now')
             WHERE id = ? AND deleted_at IS NULL`,
            [UNKNOWN_USER_NAME, id],
        );
        return changes > 0;
    }
}

module.exports = { UserModel, UNKNOWN_USER_NAME };
