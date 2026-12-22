const { randomBytes, scrypt } = require('node:crypto');
const { promisify } = require('node:util');

const scryptAsync = promisify(scrypt);
const SALT_BYTES = 16;
const KEY_BYTES = 64;

async function hashPassword(password) {
    const salt = randomBytes(SALT_BYTES);
    const key = await scryptAsync(password, salt, KEY_BYTES);
    return `scrypt$${salt.toString('hex')}$${key.toString('hex')}`;
}

/** Para contas criadas sem senha: ninguém conhece o valor, então ele não serve para login. */
function generateUnknownPassword() {
    return randomBytes(KEY_BYTES).toString('hex');
}

module.exports = { hashPassword, generateUnknownPassword };
