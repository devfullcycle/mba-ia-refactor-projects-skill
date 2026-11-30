const db = require('./database');

class EnrollmentModel {
    static async create(userId, courseId) {
        const result = await db.run(
            'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
            [userId, courseId]
        );
        return result.lastID;
    }

    static async findByUserId(userId) {
        return db.all(
            'SELECT id, user_id, course_id FROM enrollments WHERE user_id = ?',
            [userId]
        );
    }

    static async deleteByUserId(userId) {
        const result = await db.run(
            'DELETE FROM enrollments WHERE user_id = ?',
            [userId]
        );
        return result.changes;
    }
}

module.exports = EnrollmentModel;
