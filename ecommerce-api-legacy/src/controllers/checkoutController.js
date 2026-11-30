const UserModel = require('../models/userModel');
const CourseModel = require('../models/courseModel');
const PaymentModel = require('../models/paymentModel');
const { PaymentGatewayService, PAYMENT_STATUS } = require('../services/paymentGatewayService');
const { MIN_PASSWORD_LENGTH } = require('../utils/security');

class CheckoutController {
    static async processCheckout(req, res, next) {
        try {
            const body = req.body || {};
            const username = body.username ?? body.usr;
            const email = body.email ?? body.eml;
            const password = body.password ?? body.pwd;
            const courseId = body.courseId ?? body.c_id;
            const cardNumber = body.cardNumber ?? body.card;

            // Validação obrigatória na fronteira (sem fallback de senha padrão)
            if (!username || !email || !password || !courseId || !cardNumber) {
                return res.status(400).json({
                    error: 'Bad Request',
                    message: 'Campos obrigatórios: username, email, password, courseId, cardNumber'
                });
            }

            if (typeof password !== 'string' || password.length < MIN_PASSWORD_LENGTH) {
                return res.status(400).json({
                    error: 'Bad Request',
                    message: `A senha deve ter no mínimo ${MIN_PASSWORD_LENGTH} caracteres`
                });
            }

            if (typeof cardNumber !== 'string' || cardNumber.replace(/\s+/g, '').length < 4) {
                return res.status(400).json({
                    error: 'Bad Request',
                    message: 'Número de cartão inválido'
                });
            }

            // Busca curso ativo
            const course = await CourseModel.findActiveById(courseId);
            if (!course) {
                return res.status(404).json({
                    error: 'Not Found',
                    message: 'Curso não encontrado'
                });
            }

            // Processa pagamento no serviço dedicado (com mascaramento PCI-DSS)
            const paymentResult = PaymentGatewayService.processPayment(cardNumber);
            if (paymentResult.status === PAYMENT_STATUS.DENIED) {
                return res.status(400).json({
                    error: 'Payment Denied',
                    message: 'Pagamento recusado'
                });
            }

            // Localiza ou cria usuário (com senha validada e sem fallback hardcoded)
            let user = await UserModel.findByEmail(email);
            if (!user) {
                user = await UserModel.create({
                    name: username,
                    email,
                    password
                });
            }

            // Registra matrícula, pagamento e auditoria em transação atômica
            const enrollmentId = await PaymentModel.recordCheckoutTransaction(
                user.id,
                course.id,
                course.price,
                paymentResult.status
            );

            return res.status(200).json({
                msg: 'Sucesso',
                enrollment_id: enrollmentId
            });
        } catch (error) {
            next(error);
        }
    }
}

module.exports = CheckoutController;
