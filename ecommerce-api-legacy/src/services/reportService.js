const DEFAULT_PAGE_SIZE = 20;

class ReportService {
  constructor({ reports }) {
    this.reports = reports;
  }

  /** Receita e alunos por curso. Sem `page` e `limit`, devolve todos os cursos. */
  async financialReport({ page, limit } = {}) {
    const rows = await this.reports.listEnrollmentsByCourse(this.toRange({ page, limit }));

    const courses = new Map();
    for (const { courseId, courseTitle, enrollmentId, studentName, payment } of rows) {
      const course = courses.get(courseId) ?? { title: courseTitle, revenue: 0, students: [] };
      courses.set(courseId, course);
      if (enrollmentId === null) continue;

      course.students.push({ name: studentName, paid: payment?.amount ?? 0 });
      if (payment?.isPaid()) course.revenue += payment.amount;
    }
    return [...courses.values()];
  }

  toRange({ page, limit }) {
    if (page === undefined && limit === undefined) return {};
    const pageSize = limit ?? DEFAULT_PAGE_SIZE;
    return { limit: pageSize, offset: ((page ?? 1) - 1) * pageSize };
  }
}

module.exports = ReportService;
