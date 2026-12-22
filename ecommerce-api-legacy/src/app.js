const express = require('express');
const { loadConfig } = require('./config');
const logger = require('./config/logger');
const { openDatabase } = require('./models/database');
const { initializeDatabase } = require('./models/schema');
const { createModels } = require('./models');
const { hashPassword, generateUnknownPassword } = require('./services/passwordHasher');
const { CheckoutService } = require('./services/checkoutService');
const { FinancialReportService } = require('./services/financialReportService');
const createCheckoutController = require('./controllers/checkoutController');
const createFinancialReportController = require('./controllers/financialReportController');
const createUserController = require('./controllers/userController');
const createCheckoutRoutes = require('./routes/checkoutRoutes');
const createFinancialReportRoutes = require('./routes/financialReportRoutes');
const createUserRoutes = require('./routes/userRoutes');
const createErrorHandler = require('./middlewares/errorHandler');

function createApp({ db }) {
    const models = createModels(db);
    const checkoutService = new CheckoutService({ db, createModels, hashPassword, generateUnknownPassword, logger });
    const financialReportService = new FinancialReportService({ courses: models.courses });

    const app = express();
    app.use(express.json());
    app.use(createCheckoutRoutes(createCheckoutController({ checkoutService })));
    app.use(createFinancialReportRoutes(createFinancialReportController({ financialReportService })));
    app.use(createUserRoutes(createUserController({ users: models.users, logger })));
    app.use(createErrorHandler({ logger }));
    return app;
}

async function start() {
    const config = loadConfig();
    const db = await openDatabase(config.databasePath);
    await initializeDatabase(db, { hashPassword });

    createApp({ db }).listen(config.port, () => {
        logger.info('LMS em execução', { port: config.port });
    });
}

if (require.main === module) {
    start().catch((err) => {
        logger.error('falha ao iniciar a aplicação', { error: err.stack });
        process.exitCode = 1;
    });
}

module.exports = { createApp };
