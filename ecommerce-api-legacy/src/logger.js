function write(output, level, message, context = {}) {
    const details = Object.entries(context).map(([key, value]) => ` ${key}=${value}`).join('');
    output(`${new Date().toISOString()} ${level} ${message}${details}`);
}

module.exports = {
    info: (message, context) => write(console.log, 'INFO', message, context),
    warn: (message, context) => write(console.warn, 'WARN', message, context),
    error: (message, context) => write(console.error, 'ERROR', message, context),
};
