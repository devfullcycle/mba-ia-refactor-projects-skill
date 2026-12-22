const DEFAULT_PORT = 3000;

function loadConfig(env = process.env) {
    return {
        port: env.PORT || DEFAULT_PORT,
        databasePath: ':memory:',
    };
}

module.exports = { loadConfig };
