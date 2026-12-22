const { STATUS_CODES } = require('node:http');
const { CourseNotFoundError, BusinessError } = require('../errors');

const DATABASE_ERROR_MESSAGE = 'Erro DB';

function businessErrorStatus(err) {
    return err instanceof CourseNotFoundError ? 404 : 400;
}

function createErrorHandler({ logger }) {
    // O Express reconhece o middleware de erro pelos quatro parâmetros.
    return (err, req, res, next) => {
        if (res.headersSent) return next(err);

        if (err instanceof BusinessError) {
            return res.status(businessErrorStatus(err)).send(err.message);
        }

        // Erros do framework (JSON inválido, corpo grande demais). A mensagem original
        // pode conter trechos do corpo, então nem o log nem a resposta a usam.
        const status = err.status ?? err.statusCode;
        if (status >= 400 && status < 500) {
            logger.warn('requisição rejeitada', { method: req.method, status, type: err.type });
            return res.status(status).send(STATUS_CODES[status] ?? STATUS_CODES[400]);
        }

        logger.error('erro inesperado', { method: req.method, path: req.path, error: err.stack });
        return res.status(500).send(DATABASE_ERROR_MESSAGE);
    };
}

module.exports = createErrorHandler;
