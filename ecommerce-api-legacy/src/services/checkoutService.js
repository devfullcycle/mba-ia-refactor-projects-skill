const { PAYMENT_STATUS } = require('../models/paymentModel');
const { NotFoundError, PaymentDeniedError, UnauthorizedError, ValidationError } = require('../errors');

class CheckoutService {
    constructor({
        db,
        userModel,
        courseModel,
        enrollmentModel,
        paymentModel,
        auditLogModel,
        paymentService,
        passwordService,
        logger,
    }) {
        this.db = db;
        this.userModel = userModel;
        this.courseModel = courseModel;
        this.enrollmentModel = enrollmentModel;
        this.paymentModel = paymentModel;
        this.auditLogModel = auditLogModel;
        this.paymentService = paymentService;
        this.passwordService = passwordService;
        this.logger = logger;
    }

    async checkout({ name, email, password, courseId, cardNumber }) {
        const course = await this.courseModel.findActiveById(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const user = await this.userModel.findByEmail(email);
        if (user) await this.authenticate(user, password);
        else if (!password) throw new ValidationError();

        const status = await this.paymentService.charge({ cardNumber, amount: course.price });
        this.logger.info('Pagamento processado', { courseId: course.id, status });
        if (status === PAYMENT_STATUS.DENIED) throw new PaymentDeniedError();

        const passwordHash = user ? null : await this.passwordService.hash(password);

        return this.db.transaction(async (tx) => {
            const userId = user
                ? user.id
                : await this.findOrCreateUser({ name, email, password, passwordHash }, tx);
            const enrollmentId = await this.enrollmentModel.create({ userId, courseId: course.id }, tx);
            await this.paymentModel.create({ enrollmentId, amount: course.price, status }, tx);
            await this.auditLogModel.create(`Checkout curso ${course.id} por ${userId}`, tx);
            return enrollmentId;
        });
    }

    async authenticate(user, password) {
        if (!password || !(await this.passwordService.verify(password, user.passwordHash))) {
            throw new UnauthorizedError();
        }
    }

    // Outra requisição pode ter criado o mesmo email depois da primeira consulta.
    async findOrCreateUser({ name, email, password, passwordHash }, tx) {
        const existing = await this.userModel.findByEmail(email, tx);
        if (!existing) return this.userModel.create({ name, email, passwordHash }, tx);
        await this.authenticate(existing, password);
        return existing.id;
    }
}

module.exports = { CheckoutService };
