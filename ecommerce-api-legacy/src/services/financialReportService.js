const { PAYMENT_STATUS } = require('../models/paymentModel');

const UNKNOWN_STUDENT = 'Unknown';

/** Agrupa por curso as linhas de CourseModel.listWithEnrollments. */
function buildFinancialReport(rows) {
    const reportByCourse = new Map();

    for (const row of rows) {
        if (!reportByCourse.has(row.courseId)) {
            reportByCourse.set(row.courseId, { course: row.courseTitle, revenue: 0, students: [] });
        }
        if (row.enrollmentId === null) continue;

        const courseReport = reportByCourse.get(row.courseId);
        if (row.paymentStatus === PAYMENT_STATUS.PAID) courseReport.revenue += row.amount;
        courseReport.students.push({
            student: row.userId === null ? UNKNOWN_STUDENT : row.studentName,
            paid: row.amount ?? 0,
        });
    }

    return [...reportByCourse.values()];
}

class FinancialReportService {
    constructor({ courses }) {
        this.courses = courses;
    }

    async generate() {
        return buildFinancialReport(await this.courses.listWithEnrollments());
    }
}

module.exports = { FinancialReportService, buildFinancialReport };
