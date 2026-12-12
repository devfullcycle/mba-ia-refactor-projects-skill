const { Payment } = require('../models/paymentModel');

const NO_LIMIT = -1; // no SQLite, LIMIT negativo devolve todas as linhas

const ENROLLMENTS_BY_COURSE_SQL = `
  SELECT c.id AS courseId, c.title AS courseTitle, e.id AS enrollmentId,
         u.name AS studentName, p.id AS paymentId, p.amount, p.status
  FROM (SELECT id, title FROM courses ORDER BY id LIMIT ? OFFSET ?) c
  LEFT JOIN enrollments e ON e.course_id = c.id
  LEFT JOIN users u ON u.id = e.user_id
  LEFT JOIN payments p ON p.enrollment_id = e.id
  ORDER BY c.id, e.id`;

class ReportRepository {
  constructor(db) {
    this.db = db;
  }

  /** Uma linha por matrícula; cursos sem matrícula vêm com `enrollmentId` nulo. */
  async listEnrollmentsByCourse({ limit = NO_LIMIT, offset = 0 } = {}) {
    const rows = await this.db.all(ENROLLMENTS_BY_COURSE_SQL, [limit, offset]);
    return rows.map(({ paymentId, amount, status, ...row }) => ({
      ...row,
      payment: paymentId === null ? null : new Payment({ id: paymentId, enrollmentId: row.enrollmentId, amount, status }),
    }));
  }
}

module.exports = ReportRepository;
