const { Enrollment } = require('../models/enrollmentModel');

class EnrollmentRepository {
  constructor(db) {
    this.db = db;
  }

  async create({ userId, courseId }) {
    const { lastID } = await this.db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
    return new Enrollment({ id: lastID, userId, courseId });
  }

  async existsForUser(userId) {
    return Boolean(await this.db.get('SELECT 1 FROM enrollments WHERE user_id = ? LIMIT 1', [userId]));
  }
}

module.exports = EnrollmentRepository;
