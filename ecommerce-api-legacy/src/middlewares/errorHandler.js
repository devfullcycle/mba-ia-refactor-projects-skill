const { STATUS_CODES } = require('node:http');
const { AppError } = require('../errors');

function createErrorHandler(logger) {
    // O Express reconhece o middleware de erro pelos quatro parâmetros.
    return (err, req, res, next) => {
        if (res.headersSent) return next(err);

        if (err instanceof AppError) return res.status(err.status).send(err.message);

        // Erros do próprio Express, como JSON malformado ou corpo grande demais.
        if (err.status >= 400 && err.status < 500) {
            return res.status(err.status).send(STATUS_CODES[err.status] ?? 'Bad Request');
        }

        logger.error('Erro não tratado', { method: req.method, path: req.path, error: err.stack });
        res.status(500).send('Erro interno');
    };
}

module.exports = createErrorHandler;
