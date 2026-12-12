require('dotenv').config();
const crypto = require('crypto');

// Único módulo que lê variáveis de ambiente. Os defaults são só para desenvolvimento.
module.exports = Object.freeze({
  host: process.env.HOST || '127.0.0.1',
  port: Number(process.env.PORT || 3000),
  dbPath: process.env.DB_PATH || ':memory:',
  logLevel: process.env.LOG_LEVEL || 'info',
  adminToken: process.env.ADMIN_TOKEN || null, // sem default: rotas administrativas ficam bloqueadas
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  seedUserPassword: process.env.SEED_USER_PASSWORD || crypto.randomBytes(16).toString('hex'),
});
