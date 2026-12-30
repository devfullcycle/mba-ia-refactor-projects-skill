const { NotFoundError } = require('../errors');
const { validateUserId } = require('../validators/userValidator');

class UserController {
    constructor({ userModel }) {
        this.userModel = userModel;
    }

    remove = async (req, res) => {
        const removed = await this.userModel.anonymize(validateUserId(req.params.id));
        if (!removed) throw new NotFoundError('Usuário não encontrado');
        res.send('Usuário deletado');
    };
}

module.exports = { UserController };
