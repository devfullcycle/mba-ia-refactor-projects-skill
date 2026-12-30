const { PAYMENT_STATUS } = require('../models/paymentModel');

const APPROVED_CARD_PREFIX = '4';

// Pagamento simulado: aprova os cartões que começam com o prefixo acima.
class PaymentService {
    constructor({ gatewayKey }) {
        // Reservada para a integração real com o gateway.
        this.gatewayKey = gatewayKey;
    }

    async charge({ cardNumber }) {
        return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    }
}

module.exports = { PaymentService };
