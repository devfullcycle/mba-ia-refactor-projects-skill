const { checkoutSchema, validate } = require('./schemas');

class CheckoutController {
  constructor(checkoutService) {
    this.checkoutService = checkoutService;
  }

  async create(body) {
    const { usr: name, eml: email, pwd: password, c_id: courseId, card } = validate(checkoutSchema, body);
    return this.checkoutService.checkout({ name, email, password, courseId, card });
  }
}

module.exports = CheckoutController;
