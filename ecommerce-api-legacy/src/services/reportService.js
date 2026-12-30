const { PAYMENT_STATUS } = require('../models/paymentModel');
const { UNKNOWN_USER_NAME } = require('../models/userModel');

function buildFinancialReport(rows) {
    const courses = new Map();

    for (const row of rows) {
        if (!courses.has(row.courseId)) {
            courses.set(row.courseId, { course: row.courseTitle, revenue: 0, students: [] });
        }
        if (row.enrollmentId === null) continue;

        const entry = courses.get(row.courseId);
        if (row.paymentStatus === PAYMENT_STATUS.PAID) entry.revenue += row.paymentAmount;
        entry.students.push({
            student: row.studentName ?? UNKNOWN_USER_NAME,
            paid: row.paymentAmount ?? 0,
        });
    }

    return [...courses.values()];
}

class ReportService {
    constructor({ courseModel }) {
        this.courseModel = courseModel;
    }

    async financialReport() {
        return buildFinancialReport(await this.courseModel.findAllWithEnrollments());
    }
}

module.exports = { ReportService, buildFinancialReport };
