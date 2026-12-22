// Uma linha JSON por evento. Nunca passe aqui corpo de requisição, senha ou cartão.
function write(output, level, message, context) {
    output(JSON.stringify({ time: new Date().toISOString(), level, message, ...context }));
}

const logger = {
    info: (message, context) => write(console.log, 'info', message, context),
    warn: (message, context) => write(console.warn, 'warn', message, context),
    error: (message, context) => write(console.error, 'error', message, context),
};

module.exports = logger;
