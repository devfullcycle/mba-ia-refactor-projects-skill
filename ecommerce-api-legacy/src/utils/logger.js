const LEVELS = Object.freeze({ debug: 10, info: 20, warn: 30, error: 40 });

/** Logger JSON, uma linha por evento. Nunca registre senha, cartão, token ou chave. */
function createLogger(level) {
  const minimum = LEVELS[level] ?? LEVELS.info;

  const write = (name, message, extra) => {
    if (LEVELS[name] < minimum) return;
    const stream = name === 'error' ? process.stderr : process.stdout;
    stream.write(`${JSON.stringify({ time: new Date().toISOString(), level: name, message, ...extra })}\n`);
  };

  return Object.fromEntries(Object.keys(LEVELS).map((name) => [name, (message, extra) => write(name, message, extra)]));
}

module.exports = { createLogger };
