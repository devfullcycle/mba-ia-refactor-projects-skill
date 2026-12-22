const { ValidationError } = require('../errors');

function parseCheckout({ usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber }) {
    if (!name || !email || !courseId || !cardNumber) throw new ValidationError();
    if (typeof cardNumber !== 'string') throw new ValidationError();
    // A senha é opcional, mas, quando enviada, precisa ser texto.
    if (password !== undefined && password !== null && typeof password !== 'string') throw new ValidationError();
    return { name, email, password, courseId, cardNumber };
}

function createCheckoutController({ checkoutService }) {
    return {
        async create(req, res) {
            const enrollmentId = await checkoutService.checkout(parseCheckout(req.body));
            res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
        },
    };
}

module.exports = createCheckoutController;
