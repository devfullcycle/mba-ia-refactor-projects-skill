class ReportController {
    constructor({ reportService }) {
        this.reportService = reportService;
    }

    financial = async (req, res) => {
        res.json(await this.reportService.financialReport());
    };
}

module.exports = { ReportController };
