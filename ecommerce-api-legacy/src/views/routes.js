const { Router } = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');
const serializers = require('./serializers');

function buildRoutes({ checkout, reports, users, adminRequired }) {
  const router = Router();

  router.post('/api/checkout', asyncHandler(async (req, res) => {
    res.status(201).json(serializers.checkoutResult(await checkout.create(req.body)));
  }));

  router.get('/api/admin/financial-report', adminRequired, asyncHandler(async (req, res) => {
    res.json(serializers.financialReport(await reports.financial(req.query)));
  }));

  router.delete('/api/users/:id', adminRequired, asyncHandler(async (req, res) => {
    await users.remove(req.params);
    res.json(serializers.userRemoved());
  }));

  return router;
}

module.exports = buildRoutes;
