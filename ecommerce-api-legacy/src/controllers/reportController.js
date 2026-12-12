const { paginationSchema, validate } = require('./schemas');

class ReportController {
  constructor(reportService) {
    this.reportService = reportService;
  }

  async financial(query) {
    return this.reportService.financialReport(validate(paginationSchema, query));
  }
}

module.exports = ReportController;
