const config = require('../config/config');

const STATUS_ERROR_LABELS = Object.freeze({
    400: 'Bad Request',
    401: 'Unauthorized',
    403: 'Forbidden',
    404: 'Not Found',
    409: 'Conflict',
    500: 'Internal Server Error'
});

/**
 * Middleware centralizado de tratamento de erros para Express.
 * Padroniza respostas JSON { error, message } e emite logs estruturados.
 */
function errorHandler(err, req, res, next) {
    const statusCode = err.status || err.statusCode || 500;
    const isProduction = config.nodeEnv === 'production';

    const logEntry = {
        level: 'error',
        timestamp: new Date().toISOString(),
        method: req.method,
        url: req.originalUrl || req.url,
        statusCode,
        errorName: err.name || 'Error',
        message: err.message || 'Erro inesperado'
    };

    if (!isProduction && err.stack) {
        logEntry.stack = err.stack;
    }

    console.error(JSON.stringify(logEntry));

    if (res.headersSent) {
        return next(err);
    }

    const errorLabel = err.error || STATUS_ERROR_LABELS[statusCode] || 'Internal Server Error';
    const responseMessage = (statusCode >= 500 && isProduction)
        ? 'Ocorreu um erro interno no processamento'
        : (err.message || 'Erro inesperado');

    res.status(statusCode).json({
        error: errorLabel,
        message: responseMessage
    });
}

module.exports = errorHandler;
