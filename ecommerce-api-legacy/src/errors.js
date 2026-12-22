/** Falha prevista pelo negócio: a mensagem pode ser enviada ao cliente. */
class BusinessError extends Error {}

class ValidationError extends BusinessError {
    constructor() { super('Bad Request'); }
}

class CourseNotFoundError extends BusinessError {
    constructor() { super('Curso não encontrado'); }
}

class PaymentDeniedError extends BusinessError {
    constructor() { super('Pagamento recusado'); }
}

module.exports = { BusinessError, ValidationError, CourseNotFoundError, PaymentDeniedError };
