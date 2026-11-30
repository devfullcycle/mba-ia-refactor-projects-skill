const crypto = require('crypto');

const MIN_PASSWORD_LENGTH = 8;
const SALT_BYTES = 16;
const HASH_KEY_LENGTH = 64;
const PBKDF2_ITERATIONS = 100000;
const PBKDF2_DIGEST = 'sha512';

/**
 * Cria hash criptograficamente seguro para senhas utilizando PBKDF2 com Salt aleatório.
 * Rejeita entradas vazias ou inválidas sem gerar senha silenciosamente.
 * @param {string} password
 * @returns {string} salt:hash
 */
function hashPassword(password) {
    if (typeof password !== 'string' || password.trim().length === 0) {
        throw new Error('password é obrigatório para geração de hash');
    }
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    const hash = crypto
        .pbkdf2Sync(password, salt, PBKDF2_ITERATIONS, HASH_KEY_LENGTH, PBKDF2_DIGEST)
        .toString('hex');
    return `${salt}:${hash}`;
}

/**
 * Verifica se a senha fornecida corresponde ao hash armazenado em tempo constante.
 * @param {string} password
 * @param {string} storedHash
 * @returns {boolean}
 */
function verifyPassword(password, storedHash) {
    if (typeof password !== 'string' || typeof storedHash !== 'string' || !storedHash.includes(':')) {
        return false;
    }
    const [salt, originalHash] = storedHash.split(':');
    if (!salt || !originalHash) {
        return false;
    }
    const derivedHash = crypto
        .pbkdf2Sync(password, salt, PBKDF2_ITERATIONS, HASH_KEY_LENGTH, PBKDF2_DIGEST)
        .toString('hex');
    const derivedBuf = Buffer.from(derivedHash, 'utf8');
    const originalBuf = Buffer.from(originalHash, 'utf8');
    if (derivedBuf.length !== originalBuf.length) {
        return false;
    }
    return crypto.timingSafeEqual(derivedBuf, originalBuf);
}

/**
 * Mascara o número do cartão de crédito preservando apenas os últimos 4 dígitos
 * para conformidade com PCI-DSS e proteção de dados sensíveis em logs.
 * @param {string} cardNumber
 * @returns {string}
 */
function maskCardNumber(cardNumber) {
    if (!cardNumber || typeof cardNumber !== 'string') {
        return '****';
    }
    const clean = cardNumber.replace(/\s+/g, '');
    if (clean.length <= 4) {
        return '****';
    }
    const last4 = clean.slice(-4);
    return `**** **** **** ${last4}`;
}

module.exports = {
    MIN_PASSWORD_LENGTH,
    hashPassword,
    verifyPassword,
    maskCardNumber
};
