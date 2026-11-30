const db = require('./database');
const EnrollmentModel = require('./enrollmentModel');

class PaymentModel {
    static async createPayment(enrollmentId, amount, status) {
        const result = await db.run(
            'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [enrollmentId, amount, status]
        );
        return result.lastID;
    }

    static async deleteByEnrollmentIds(enrollmentIds) {
        if (!Array.isArray(enrollmentIds) || enrollmentIds.length === 0) {
            return 0;
        }
        const placeholders = enrollmentIds.map(() => '?').join(',');
        const result = await db.run(
            `DELETE FROM payments WHERE enrollment_id IN (${placeholders})`,
            enrollmentIds
        );
        return result.changes;
    }

    static async createAuditLog(action) {
        const result = await db.run(
            "INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))",
            [action]
        );
        return result.lastID;
    }

    /**
     * Registra matrícula, pagamento e log de auditoria em uma transação atômica.
     */
    static async recordCheckoutTransaction(userId, courseId, amount, status) {
        return db.transaction(async () => {
            const enrollmentId = await EnrollmentModel.create(userId, courseId);
            await PaymentModel.createPayment(enrollmentId, amount, status);
            await PaymentModel.createAuditLog(`Checkout curso ${courseId} por ${userId}`);
            return enrollmentId;
        });
    }

    /**
     * Gera relatório financeiro consolidado eliminando completamente o anti-pattern N+1.
     * Executa 1 única consulta via LEFT JOIN em vez de loops de queries aninhadas.
     * @returns {Promise<Array<{course: string, revenue: number, students: Array<{student: string, paid: number}>}>>}
     */
    static async getFinancialReport() {
        const query = `
            SELECT
                c.id AS course_id,
                c.title AS course_title,
                e.id AS enrollment_id,
                u.name AS student_name,
                p.amount AS payment_amount,
                p.status AS payment_status
            FROM courses c
            LEFT JOIN enrollments e ON c.id = e.course_id
            LEFT JOIN users u ON e.user_id = u.id
            LEFT JOIN payments p ON e.id = p.enrollment_id
            ORDER BY c.id ASC, e.id ASC
        `;

        const rows = await db.all(query);
        const reportMap = new Map();

        for (const row of rows) {
            if (!reportMap.has(row.course_id)) {
                reportMap.set(row.course_id, {
                    course: row.course_title,
                    revenue: 0,
                    students: []
                });
            }

            const courseEntry = reportMap.get(row.course_id);

            if (row.enrollment_id) {
                if (row.payment_status === 'PAID' && typeof row.payment_amount === 'number') {
                    courseEntry.revenue += row.payment_amount;
                }

                courseEntry.students.push({
                    student: row.student_name || 'Unknown',
                    paid: row.payment_amount !== null && row.payment_amount !== undefined ? row.payment_amount : 0
                });
            }
        }

        return Array.from(reportMap.values());
    }
}

module.exports = PaymentModel;
