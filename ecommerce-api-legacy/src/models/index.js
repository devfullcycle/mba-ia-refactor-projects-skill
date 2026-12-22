const UserModel = require('./userModel');
const CourseModel = require('./courseModel');
const EnrollmentModel = require('./enrollmentModel');
const { PaymentModel } = require('./paymentModel');
const AuditLogModel = require('./auditLogModel');

/** Cria os models sobre o banco ou sobre a conexão de uma transação em andamento. */
function createModels(db) {
    return {
        users: new UserModel(db),
        courses: new CourseModel(db),
        enrollments: new EnrollmentModel(db),
        payments: new PaymentModel(db),
        auditLogs: new AuditLogModel(db),
    };
}

module.exports = { createModels };
