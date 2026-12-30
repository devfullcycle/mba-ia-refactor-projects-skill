const { ValidationError } = require('../errors');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+$/;
const INTEGER_PATTERN = /^-?\d+$/;

function requireText(value) {
    if (typeof value !== 'string' || value === '') throw new ValidationError();
    return value;
}

function requireEmail(value) {
    if (!EMAIL_PATTERN.test(requireText(value))) throw new ValidationError();
    return value;
}

// Aceita também número em texto ("2"), que a API sempre aceitou.
function requireCourseId(value) {
    const isIntegerText = typeof value === 'string' && INTEGER_PATTERN.test(value);
    if (!value || !(Number.isInteger(value) || isIntegerText)) throw new ValidationError();
    return Number(value);
}

// A obrigatoriedade da senha depende de o email já existir e é decidida no service.
function optionalPassword(value) {
    if (value === undefined || value === null) return null;
    if (typeof value !== 'string') throw new ValidationError();
    return value;
}

function validateCheckout(body) {
    const { usr, eml, pwd, c_id: courseId, card } = body ?? {};
    return {
        name: requireText(usr),
        email: requireEmail(eml),
        password: optionalPassword(pwd),
        courseId: requireCourseId(courseId),
        cardNumber: requireText(card),
    };
}

module.exports = { validateCheckout };
