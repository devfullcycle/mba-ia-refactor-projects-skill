const UserModel = require('../models/userModel');

class UserController {
    static async deleteUser(req, res, next) {
        try {
            const rawId = req.params.id;
            if (!/^\d+$/.test(rawId)) {
                return res.status(400).json({
                    error: 'Bad Request',
                    message: 'ID inválido'
                });
            }

            const userId = parseInt(rawId, 10);
            const deleted = await UserModel.deleteById(userId);
            if (!deleted) {
                return res.status(404).json({
                    error: 'Not Found',
                    message: 'Usuário não encontrado'
                });
            }

            return res.status(200).json({
                message: 'Usuário e dados associados deletados com sucesso.'
            });
        } catch (error) {
            next(error);
        }
    }
}

module.exports = UserController;
