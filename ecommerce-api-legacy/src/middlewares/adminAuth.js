const crypto = require('node:crypto');
const { UnauthorizedError } = require('../errors');

const BEARER_PATTERN = /^Bearer (.+)$/i;

// timingSafeEqual exige tamanhos iguais; o digest iguala os tamanhos sem revelar o do token.
const digest = (value) => crypto.createHash('sha256').update(value).digest();

// Sem ADMIN_TOKEN configurado, todas as requisições são recusadas.
function createAdminAuth(adminToken) {
    return (req, res, next) => {
        const [, token] = BEARER_PATTERN.exec(req.get('Authorization') ?? '') ?? [];
        const authorized =
            adminToken && token && crypto.timingSafeEqual(digest(token), digest(adminToken));
        next(authorized ? undefined : new UnauthorizedError());
    };
}

module.exports = createAdminAuth;
