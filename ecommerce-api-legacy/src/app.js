const express = require('express');

const { loadEnvFile, loadSettings } = require('./config/settings');
const Database = require('./database/connection');
const { createSchema } = require('./database/schema');
const { seedDatabase } = require('./database/seed');
const logger = require('./logger');
const { UserModel } = require('./models/userModel');
const { CourseModel } = require('./models/courseModel');
const { EnrollmentModel } = require('./models/enrollmentModel');
const { PaymentModel } = require('./models/paymentModel');
const { AuditLogModel } = require('./models/auditLogModel');
const passwordService = require('./services/passwordService');
const { PaymentService } = require('./services/paymentService');
const { CheckoutService } = require('./services/checkoutService');
const { ReportService } = require('./services/reportService');
const { CheckoutController } = require('./controllers/checkoutController');
const { ReportController } = require('./controllers/reportController');
const { UserController } = require('./controllers/userController');
const createAdminAuth = require('./middlewares/adminAuth');
const createErrorHandler = require('./middlewares/errorHandler');
const registerRoutes = require('./routes');

function buildApp({ db, models, settings }) {
    const paymentService = new PaymentService({ gatewayKey: settings.paymentGatewayKey });
    const checkoutService = new CheckoutService({ db, ...models, paymentService, passwordService, logger });
    const reportService = new ReportService(models);

    const app = express();
    app.use(express.json());
    registerRoutes(app, {
        checkoutController: new CheckoutController({ checkoutService }),
        reportController: new ReportController({ reportService }),
        userController: new UserController(models),
        adminAuth: createAdminAuth(settings.adminToken),
    });
    app.use(createErrorHandler(logger));
    return app;
}

async function start() {
    loadEnvFile();
    const settings = loadSettings();
    if (!settings.adminToken) {
        logger.warn('ADMIN_TOKEN não configurado: as rotas administrativas recusarão todas as requisições');
    }

    const db = await Database.open(settings.databasePath);
    const models = {
        userModel: new UserModel(db),
        courseModel: new CourseModel(db),
        enrollmentModel: new EnrollmentModel(db),
        paymentModel: new PaymentModel(db),
        auditLogModel: new AuditLogModel(db),
    };
    await createSchema(db);
    await seedDatabase({ db, ...models, passwordService });

    const server = buildApp({ db, models, settings }).listen(settings.port, () => {
        logger.info(`Frankenstein LMS rodando na porta ${server.address().port}...`);
    });
}

start().catch((err) => {
    logger.error('Falha ao iniciar a aplicação', { error: err.stack });
    process.exitCode = 1;
});
