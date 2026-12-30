// O Express 4 não encaminha promises rejeitadas para o middleware de erro.
const asyncHandler = (handler) => async (req, res, next) => {
    try {
        await handler(req, res, next);
    } catch (err) {
        next(err);
    }
};

module.exports = asyncHandler;
