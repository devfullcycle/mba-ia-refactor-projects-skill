const { AppError, NotFoundError } = require('../utils/errors');

// O Express 4 não captura rejeições de handlers async.
const asyncHandler = (handler) => (req, res, next) => Promise.resolve(handler(req, res, next)).catch(next);

const notFoundHandler = (req, res, next) => next(new NotFoundError('Rota não encontrada'));

const isClientError = (status) => status >= 400 && status < 500;

/** Deve ser registrado por último. */
function createErrorHandler(logger) {
  return (err, req, res, next) => {
    if (res.headersSent) return next(err);
    if (err instanceof AppError) {
      return res.status(err.status).json({ error: err.message, ...(err.details && { details: err.details }) });
    }
    // Erros do próprio Express, como JSON malformado
    if (isClientError(err.status)) return res.status(err.status).json({ error: 'Requisição inválida' });

    logger.error('Erro não tratado', { method: req.method, path: req.path, message: err.message, stack: err.stack });
    return res.status(500).json({ error: 'Erro interno do servidor' });
  };
}

module.exports = { asyncHandler, notFoundHandler, createErrorHandler };
