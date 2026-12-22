const { Router } = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

const createCheckoutRoutes = (controller) => Router().post('/api/checkout', asyncHandler(controller.create));

module.exports = createCheckoutRoutes;
