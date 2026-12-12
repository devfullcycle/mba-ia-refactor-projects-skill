const express = require('express');
const helmet = require('helmet');

const settings = require('./config/settings');
const { createDatabase, createTransactionRunner } = require('./config/database');
const { seedDatabase } = require('./config/seed');

const UserRepository = require('./repositories/userRepository');
const CourseRepository = require('./repositories/courseRepository');
const EnrollmentRepository = require('./repositories/enrollmentRepository');
const PaymentRepository = require('./repositories/paymentRepository');
const AuditLogRepository = require('./repositories/auditLogRepository');
const ReportRepository = require('./repositories/reportRepository');

const AuthService = require('./services/authService');
const PaymentService = require('./services/paymentService');
const CheckoutService = require('./services/checkoutService');
const ReportService = require('./services/reportService');
const UserService = require('./services/userService');

const CheckoutController = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');

const buildRoutes = require('./views/routes');
const { createAdminRequired } = require('./middlewares/auth');
const { createErrorHandler, notFoundHandler } = require('./middlewares/errorHandler');
const { createLogger } = require('./utils/logger');

/** Monta a aplicação, injetando as dependências em cadeia. */
function createApp({ db, authService, logger, adminToken, paymentGatewayKey }) {
  const withTransaction = createTransactionRunner(db);
  const users = new UserRepository(db);
  const enrollments = new EnrollmentRepository(db);

  const checkoutService = new CheckoutService({
    users,
    courses: new CourseRepository(db),
    enrollments,
    payments: new PaymentRepository(db),
    auditLogs: new AuditLogRepository(db),
    authService,
    paymentService: new PaymentService({ gatewayKey: paymentGatewayKey }),
    withTransaction,
    logger,
  });
  const reportService = new ReportService({ reports: new ReportRepository(db) });
  const userService = new UserService({ users, enrollments, withTransaction });

  const app = express();
  app.use(helmet()); // também remove o X-Powered-By
  app.use(express.json());
  app.use(
    buildRoutes({
      checkout: new CheckoutController(checkoutService),
      reports: new ReportController(reportService),
      users: new UserController(userService),
      adminRequired: createAdminRequired(adminToken),
    }),
  );
  app.use(notFoundHandler);
  app.use(createErrorHandler(logger));
  return app;
}

async function start(logger) {
  const { host, port, dbPath, adminToken, paymentGatewayKey, seedUserPassword } = settings;
  const authService = new AuthService();

  const db = await createDatabase(dbPath);
  await seedDatabase(db, { userPasswordHash: await authService.hashPassword(seedUserPassword) });

  if (!adminToken) logger.warn('ADMIN_TOKEN não definido: as rotas administrativas vão responder 401');

  const server = createApp({ db, authService, logger, adminToken, paymentGatewayKey }).listen(port, host);
  await new Promise((resolve, reject) => {
    server.once('listening', resolve);
    server.once('error', reject);
  });
  logger.info('Servidor iniciado', { host, port });
}

if (require.main === module) {
  const logger = createLogger(settings.logLevel);
  start(logger).catch((err) => {
    logger.error('Falha ao iniciar o servidor', { message: err.message });
    process.exit(1);
  });
}

module.exports = { createApp };
