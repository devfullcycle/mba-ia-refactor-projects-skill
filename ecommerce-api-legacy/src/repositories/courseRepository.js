const { Course } = require('../models/courseModel');

class CourseRepository {
  constructor(db) {
    this.db = db;
  }

  async findById(id) {
    const row = await this.db.get('SELECT id, title, price, active FROM courses WHERE id = ?', [id]);
    return row && new Course(row);
  }
}

module.exports = CourseRepository;
