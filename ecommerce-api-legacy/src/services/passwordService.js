const crypto = require('node:crypto');
const { promisify } = require('node:util');

const scrypt = promisify(crypto.scrypt);
const SALT_BYTES = 16;
const KEY_BYTES = 64;

async function hash(password) {
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    const key = await scrypt(password, salt, KEY_BYTES);
    return `${salt}:${key.toString('hex')}`;
}

async function verify(password, storedHash) {
    const [salt, storedKey] = storedHash.split(':');
    const key = await scrypt(password, salt, KEY_BYTES);
    return crypto.timingSafeEqual(Buffer.from(storedKey, 'hex'), key);
}

module.exports = { hash, verify };
