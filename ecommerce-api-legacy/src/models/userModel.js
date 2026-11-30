const db = require('./database');
const EnrollmentModel = require('./enrollmentModel');
const PaymentModel = require('./paymentModel');
const { hashPassword } = require('../utils/security');

class UserModel {
    static async findByEmail(email) {
        return db.get(
            'SELECT id, name, email FROM users WHERE email = ?',
            [email]
        );
    }

    static async findById(id) {
        return db.get(
            'SELECT id, name, email FROM users WHERE id = ?',
            [id]
        );
    }

    static async create({ name, email, password }) {
        const hashedPassword = hashPassword(password);
        const result = await db.run(
            'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            [name, email, hashedPassword]
        );
        return {
            id: result.lastID,
            name,
            email
        };
    }

    /**
     * Remove usuário e registros dependentes (payments e enrollments) de forma atômica
     * em transação, garantindo integridade referencial sem registros órfãos.
     * @param {number} id
     * @returns {Promise<boolean>}
     */
    static async deleteById(id) {
        return db.transaction(async () => {
            const enrollments = await EnrollmentModel.findByUserId(id);
            if (enrollments && enrollments.length > 0) {
                const enrollmentIds = enrollments.map(e => e.id);
                await PaymentModel.deleteByEnrollmentIds(enrollmentIds);
                await EnrollmentModel.deleteByUserId(id);
            }

            const result = await db.run('DELETE FROM users WHERE id = ?', [id]);
            return result.changes > 0;
        });
    }
}

module.exports = UserModel;
