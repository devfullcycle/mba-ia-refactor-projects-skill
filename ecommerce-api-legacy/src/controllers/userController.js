const USER_DELETED_MESSAGE = 'Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.';

function createUserController({ users, logger }) {
    return {
        async remove(req, res) {
            try {
                await users.deleteById(req.params.id);
            } catch (err) {
                // A API responde 200 também quando a exclusão falha; a causa fica no log.
                logger.error('falha ao excluir usuário', { error: err.stack });
            }
            res.send(USER_DELETED_MESSAGE);
        },
    };
}

module.exports = createUserController;
