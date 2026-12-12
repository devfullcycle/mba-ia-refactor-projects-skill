class AuditLogRepository {
  constructor(db) {
    this.db = db;
  }

  async create(auditLog) {
    await this.db.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [auditLog.action]);
  }
}

module.exports = AuditLogRepository;
