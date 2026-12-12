const crypto = require('crypto');
const { UnauthorizedError } = require('../utils/errors');

// Iguala o tamanho dos valores para o timingSafeEqual. Não usar para senhas.
const sha256 = (value) => crypto.createHash('sha256').update(value).digest();

/** Exige `Authorization: Bearer <adminToken>`. Sem token configurado, bloqueia sempre. */
function createAdminRequired(adminToken) {
  return (req, res, next) => {
    const [, received = ''] = /^Bearer\s+(.+)$/i.exec(req.get('Authorization') ?? '') ?? [];
    const authorized = Boolean(adminToken) && crypto.timingSafeEqual(sha256(received), sha256(adminToken));
    return next(authorized ? undefined : new UnauthorizedError('Token de administrador ausente ou inválido'));
  };
}

module.exports = { createAdminRequired };
