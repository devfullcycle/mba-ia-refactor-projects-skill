const config = require('../config/config');
const { maskCardNumber } = require('../utils/security');

const PAYMENT_STATUS = Object.freeze({
    PAID: 'PAID',
    DENIED: 'DENIED'
});

const APPROVED_CARD_PREFIX = '4';

class PaymentGatewayService {
    /**
     * Simula o processamento de pagamento isolando regras de aprovação do gateway
     * e garantindo mascaramento PCI-DSS sem expor a chave do gateway em logs.
     * @param {string} cardNumber
     * @returns {{ status: string, maskedCard: string }}
     */
    static processPayment(cardNumber) {
        if (!cardNumber || typeof cardNumber !== 'string') {
            return {
                status: PAYMENT_STATUS.DENIED,
                maskedCard: '****'
            };
        }

        const normalizedCard = cardNumber.replace(/\s+/g, '');
        const maskedCard = maskCardNumber(normalizedCard);
        const gatewayConfigured = Boolean(config.paymentGatewayKey);

        console.log(`[PAYMENT] Processando cartão ${maskedCard} (gateway configurado: ${gatewayConfigured})`);

        const status = normalizedCard.startsWith(APPROVED_CARD_PREFIX)
            ? PAYMENT_STATUS.PAID
            : PAYMENT_STATUS.DENIED;

        return { status, maskedCard };
    }
}

module.exports = {
    PaymentGatewayService,
    PAYMENT_STATUS,
    APPROVED_CARD_PREFIX
};
