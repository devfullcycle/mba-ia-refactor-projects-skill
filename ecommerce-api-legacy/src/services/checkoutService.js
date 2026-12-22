const { CourseNotFoundError, PaymentDeniedError } = require('../errors');
const { PAYMENT_STATUS } = require('../models/paymentModel');

const APPROVED_CARD_PREFIX = '4';

/** Simulação do gateway: só aprova cartões com o prefixo definido acima. */
function authorizePayment(cardNumber) {
    return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
}

class CheckoutService {
    constructor({ db, createModels, hashPassword, generateUnknownPassword, logger }) {
        this.db = db;
        this.createModels = createModels;
        this.models = createModels(db);
        this.hashPassword = hashPassword;
        this.generateUnknownPassword = generateUnknownPassword;
        this.logger = logger;
    }

    async checkout({ name, email, password, courseId, cardNumber }) {
        const course = await this.findCourse(courseId);

        // O hash é lento, então é calculado fora da transação, que bloqueia a fila do banco.
        const knownUser = await this.models.users.findByEmail(email);
        const passwordHash = knownUser ? null : await this.createPasswordHash(password);
        const status = authorizePayment(cardNumber);

        const { userId, enrollmentId } = await this.db.transaction(async (tx) => {
            const models = this.createModels(tx);
            const user = await models.users.findByEmail(email);
            const buyerId = user
                ? user.id
                : await models.users.create({
                    name,
                    email,
                    // O usuário pode ter sido excluído depois da primeira busca.
                    passwordHash: passwordHash ?? await this.createPasswordHash(password),
                });

            // Sem exceção aqui: o usuário criado permanece mesmo com o pagamento recusado.
            if (status === PAYMENT_STATUS.DENIED) return { userId: buyerId, enrollmentId: null };

            const newEnrollmentId = await models.enrollments.create({ userId: buyerId, courseId: course.id });
            await models.payments.create({ enrollmentId: newEnrollmentId, amount: course.price, status });
            await this.recordAudit(models.auditLogs, `Checkout curso ${course.id} por ${buyerId}`);
            return { userId: buyerId, enrollmentId: newEnrollmentId };
        });

        if (enrollmentId === null) {
            this.logger.info('pagamento recusado', { userId, courseId: course.id });
            throw new PaymentDeniedError();
        }
        this.logger.info('checkout concluído', { userId, courseId: course.id, enrollmentId });
        return enrollmentId;
    }

    async findCourse(courseId) {
        let course;
        try {
            course = await this.models.courses.findActiveById(courseId);
        } catch (err) {
            // A API responde 404 também quando a consulta falha; a causa fica no log.
            this.logger.error('falha ao buscar curso', { error: err.stack });
        }
        if (!course) throw new CourseNotFoundError();
        return course;
    }

    createPasswordHash(password) {
        return this.hashPassword(password || this.generateUnknownPassword());
    }

    async recordAudit(auditLogs, action) {
        try {
            await auditLogs.record(action);
        } catch (err) {
            // A falha na auditoria nunca impediu a compra; a causa fica no log.
            this.logger.error('falha ao gravar auditoria', { error: err.stack });
        }
    }
}

module.exports = { CheckoutService, authorizePayment };
