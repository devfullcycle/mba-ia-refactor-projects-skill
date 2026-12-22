const { Router } = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

const createFinancialReportRoutes = (controller) => Router().get('/api/admin/financial-report', asyncHandler(controller.show));

module.exports = createFinancialReportRoutes;
