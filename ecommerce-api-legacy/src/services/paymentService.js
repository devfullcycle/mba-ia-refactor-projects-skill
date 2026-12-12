const { PAYMENT_STATUS } = require('../models/paymentModel');

const APPROVED_CARD_PREFIX = '4';

/** Gateway simulado: aprova só cartões com o prefixo acima. Nunca registre cartão ou chave em log. */
class PaymentService {
  constructor({ gatewayKey }) {
    this.gatewayKey = gatewayKey; // credencial para a integração real
  }

  async authorize({ card }) {
    return card.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
  }
}

module.exports = PaymentService;
