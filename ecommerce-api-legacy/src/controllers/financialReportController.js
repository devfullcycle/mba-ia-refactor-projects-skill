function createFinancialReportController({ financialReportService }) {
    return {
        async show(req, res) {
            res.json(await financialReportService.generate());
        },
    };
}

module.exports = createFinancialReportController;
