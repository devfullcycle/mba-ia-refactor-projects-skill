const { PAYMENT_STATUS } = require('../models/paymentModel');
const { AuditLog } = require('../models/auditLogModel');
const { NotFoundError, PaymentDeniedError, UnauthorizedError } = require('../utils/errors');

class CheckoutService {
  constructor({ users, courses, enrollments, payments, auditLogs, authService, paymentService, withTransaction, logger }) {
    this.users = users;
    this.courses = courses;
    this.enrollments = enrollments;
    this.payments = payments;
    this.auditLogs = auditLogs;
    this.authService = authService;
    this.paymentService = paymentService;
    this.withTransaction = withTransaction;
    this.logger = logger;
  }

  async checkout({ name, email, password, courseId, card }) {
    const course = await this.courses.findById(courseId);
    if (!course?.active) throw new NotFoundError('Curso não encontrado');

    const knownUser = await this.users.findByEmail(email);
    if (knownUser) await this.assertPassword(password, knownUser);

    const status = await this.paymentService.authorize({ card, amount: course.price });
    if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeniedError('Pagamento recusado');

    // O hash é lento: calculado antes, para não segurar a fila de transações.
    const passwordHash = knownUser?.passwordHash ?? (await this.authService.hashPassword(password));

    const enrollment = await this.withTransaction(async () => {
      const user = await this.findOrCreateUser({ name, email, password, passwordHash, knownUser });
      const created = await this.enrollments.create({ userId: user.id, courseId: course.id });
      await this.payments.create({ enrollmentId: created.id, amount: course.price, status });
      await this.auditLogs.create(AuditLog.checkout({ courseId: course.id, userId: user.id }));
      return created;
    });

    this.logger.info('Checkout concluído', { enrollmentId: enrollment.id, courseId: course.id });
    return enrollment;
  }

  async findOrCreateUser({ name, email, password, passwordHash, knownUser }) {
    const user = await this.users.findByEmail(email);
    if (!user) return this.users.create({ name, email, passwordHash });
    // Outra requisição cadastrou este email depois da primeira consulta.
    if (user.id !== knownUser?.id) await this.assertPassword(password, user);
    return user;
  }

  async assertPassword(password, user) {
    const matches = await this.authService.verifyPassword(password, user.passwordHash);
    if (!matches) throw new UnauthorizedError('Credenciais inválidas');
  }
}

module.exports = CheckoutService;
