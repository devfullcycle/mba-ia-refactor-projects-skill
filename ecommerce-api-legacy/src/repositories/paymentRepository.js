const { Payment } = require('../models/paymentModel');

class PaymentRepository {
  constructor(db) {
    this.db = db;
  }

  async create({ enrollmentId, amount, status }) {
    const { lastID } = await this.db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [
      enrollmentId,
      amount,
      status,
    ]);
    return new Payment({ id: lastID, enrollmentId, amount, status });
  }
}

module.exports = PaymentRepository;
