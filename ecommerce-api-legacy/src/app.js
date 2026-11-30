const express = require('express');
const config = require('./config/config');
const database = require('./models/database');
const apiRoutes = require('./routes');
const errorHandler = require('./middlewares/errorHandler');

const app = express();

// Middlewares globais
app.use(express.json());

// Registro de rotas desacopladas
app.use('/api', apiRoutes);

// Fallback 404 padronizado em JSON
app.use((req, res) => {
    res.status(404).json({
        error: 'Not Found',
        message: `Rota não encontrada: ${req.method} ${req.originalUrl}`
    });
});

// Middleware centralizado de tratamento de erros
app.use(errorHandler);

async function startServer() {
    try {
        await database.initDb();
        const server = app.listen(config.port, () => {
            console.log(`LMS API refatorada (MVC) rodando na porta ${config.port}...`);
        });
        return { app, server };
    } catch (error) {
        console.error('Falha fatal na inicialização do servidor:', error);
        process.exit(1);
    }
}

if (require.main === module) {
    startServer();
}

module.exports = { app, startServer };
