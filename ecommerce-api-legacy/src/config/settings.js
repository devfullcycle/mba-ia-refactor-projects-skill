const fs = require('node:fs');
const path = require('node:path');

const ENV_FILE = path.join(__dirname, '..', '..', '.env');
const DEFAULT_PORT = 3000;
const DEFAULT_DATABASE_PATH = ':memory:';
const MAX_PORT = 65535;

// Variáveis já definidas no ambiente têm prioridade sobre o arquivo.
function loadEnvFile() {
    if (fs.existsSync(ENV_FILE)) process.loadEnvFile(ENV_FILE);
}

function parsePort(value) {
    if (!value) return DEFAULT_PORT;
    const port = Number(value);
    if (!Number.isInteger(port) || port < 0 || port > MAX_PORT) {
        throw new Error('PORT deve ser um número inteiro entre 0 e 65535');
    }
    return port;
}

function loadSettings(env = process.env) {
    return {
        port: parsePort(env.PORT),
        databasePath: env.DATABASE_PATH || DEFAULT_DATABASE_PATH,
        adminToken: env.ADMIN_TOKEN || null,
        paymentGatewayKey: env.PAYMENT_GATEWAY_KEY || null,
    };
}

module.exports = { loadEnvFile, loadSettings };
