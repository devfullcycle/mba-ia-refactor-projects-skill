/** O Express 4 não captura a rejeição de handlers assíncronos. */
const asyncHandler = (handler) => async (req, res, next) => {
    try {
        await handler(req, res, next);
    } catch (err) {
        next(err);
    }
};

module.exports = asyncHandler;
