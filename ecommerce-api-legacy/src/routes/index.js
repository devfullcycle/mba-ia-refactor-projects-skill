const asyncHandler = require('../middlewares/asyncHandler');

function registerRoutes(app, { checkoutController, reportController, userController, adminAuth }) {
    app.post('/api/checkout', asyncHandler(checkoutController.create));
    app.get('/api/admin/financial-report', adminAuth, asyncHandler(reportController.financial));
    app.delete('/api/users/:id', adminAuth, asyncHandler(userController.remove));
}

module.exports = registerRoutes;
