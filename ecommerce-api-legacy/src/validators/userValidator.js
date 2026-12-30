const { ValidationError } = require('../errors');

const ID_PATTERN = /^\d+$/;

function validateUserId(value) {
    if (!ID_PATTERN.test(value)) throw new ValidationError();
    return Number(value);
}

module.exports = { validateUserId };
