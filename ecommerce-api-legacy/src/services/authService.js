const bcrypt = require('bcryptjs');

const BCRYPT_ROUNDS = 12;

class AuthService {
  hashPassword(password) {
    return bcrypt.hash(password, BCRYPT_ROUNDS);
  }

  verifyPassword(password, passwordHash) {
    return bcrypt.compare(password, passwordHash);
  }
}

module.exports = AuthService;
