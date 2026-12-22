const { Router } = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

const createUserRoutes = (controller) => Router().delete('/api/users/:id', asyncHandler(controller.remove));

module.exports = createUserRoutes;
