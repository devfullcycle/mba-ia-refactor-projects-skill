class AuditLog {
  constructor({ action }) {
    this.action = action;
  }

  static checkout({ courseId, userId }) {
    return new AuditLog({ action: `Checkout curso ${courseId} por ${userId}` });
  }
}

module.exports = { AuditLog };
