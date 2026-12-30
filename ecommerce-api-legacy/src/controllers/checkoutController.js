const { validateCheckout } = require('../validators/checkoutValidator');

class CheckoutController {
    constructor({ checkoutService }) {
        this.checkoutService = checkoutService;
    }

    create = async (req, res) => {
        const enrollmentId = await this.checkoutService.checkout(validateCheckout(req.body));
        res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
    };
}

module.exports = { CheckoutController };
