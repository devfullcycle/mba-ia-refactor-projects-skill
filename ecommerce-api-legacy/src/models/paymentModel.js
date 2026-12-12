const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

class Payment {
  constructor({ id, enrollmentId, amount, status }) {
    this.id = id;
    this.enrollmentId = enrollmentId;
    this.amount = amount;
    this.status = status;
  }

  isPaid() {
    return this.status === PAYMENT_STATUS.PAID;
  }
}

module.exports = { Payment, PAYMENT_STATUS };
