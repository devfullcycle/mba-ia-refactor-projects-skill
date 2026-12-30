# Anti-pattern catalog (Phase 2)

Each anti-pattern `AP-NN` has a transformation `T-NN` with the same number in the refactoring playbook.

## Contents

- How to use
- Severity scale
- CRITICAL: AP-01 injection · AP-02 hardcoded credentials · AP-03 sensitive data exposure · AP-04 insecure passwords · AP-05 fake or missing authentication · AP-06 God Class
- HIGH: AP-07 logic in the wrong layer · AP-08 global state and coupling · AP-09 insecure configuration
- MEDIUM: AP-10 N+1 · AP-11 validation · AP-12 error handling · AP-13 duplication · AP-14 writes without a transaction · AP-15 deprecated APIs
- LOW: AP-16 magic numbers · AP-17 poor names · AP-18 dead code · AP-19 print as logging · AP-20 verbose conditionals

## How to use

1. Go through all 20 items. Do not stop after reaching a minimum number of findings.
2. Run the searches to get candidates. **A search shows where to look; it only becomes a finding after you read the code.** No results does not prove the problem is absent either: the signs apply to any language, even when the search does not cover it.
3. Confirm the file and lines by opening the file. Never estimate.
4. Group occurrences with the same cause into a single finding, listing every location.
5. If a piece of code fits two items, record it in both only when the fixes differ.

The searches run from the project root and are case-insensitive. Some include Portuguese terms (`senha`, `relatorios`) so they also work on codebases in that language. Define this first (bash or zsh):

```bash
scan() { grep -rniE "$1" . --include='*.py' --include='*.js' --include='*.ts' --include='*.java' --include='*.go' --include='*.php' --include='*.rb' --include='*.cs' --exclude-dir={node_modules,venv,.venv,vendor,dist,build,.git,.claude}; }
```

## Severity scale

| Severity | Criterion |
|---|---|
| CRITICAL | Exposes data or allows intrusion, prevents correct operation or completely violates separation of responsibilities |
| HIGH | Strong MVC or SOLID violation that makes maintenance and testing much harder |
| MEDIUM | Lack of standardization, duplication, missing validation or moderate performance loss |
| LOW | Readability, naming and cleanup |

Use the severity given for each item. Change it only under the **Adjustment** criteria and explain why in the finding.

---

## CRITICAL

### AP-01: SQL or command injection

**Signs**
- Query built by concatenating, interpolating or formatting external values.
- Endpoint that runs SQL, code or a command received in the request.

**Search**
```bash
scan "(SELECT|INSERT|UPDATE|DELETE|WHERE|AND) .*(['\"] *\+|\\$\{|%s['\"] *%|\.format\()"
scan "(f['\"]|\`).*(SELECT|INSERT|UPDATE|DELETE) "
scan "\b(eval|exec|os\.system|child_process|shell_exec)\b"
```
Queries split across several lines escape the search: read every `execute`, `query`, `run` and `raw` call.

**Do not flag:** placeholders (`?`, `%s` with separate parameters, `:name`) or concatenation of internal constants only.

**Adjustment:** if the value already arrives converted to an integer by the framework, record it in the same finding as lower risk.

### AP-02: Hardcoded credentials

**Signs**
- Password, token, API key, signing key or connection string with a password as a literal.
- Real default value when reading the environment: `getenv("SECRET", "real-value")`.

**Search**
```bash
scan "(secret|passw|pass|pwd|token|api_?key|gateway_?key|senha)[A-Za-z_]*['\"]?\]? *[:=] *['\"][^'\"]+['\"]"
scan "(sk|pk)_(live|test)_|AKIA[0-9A-Z]{16}|BEGIN (RSA |EC )?PRIVATE KEY"
```

**Do not flag:** field names, error messages, clearly fictitious examples in `.env.example`.

### AP-03: Sensitive data exposure

**Signs**
- API response containing a password, password hash, key or internal configuration.
- Serialization of the entire record (`SELECT *`, `to_dict()` with all fields).
- Log containing a card number, password, token or personal document.

**Search**
```bash
scan "['\"](password|senha|pass|secret_key|token)['\"] *:"
scan "(print|console\.log|log[a-z]*\.[a-z]+)\(.*(card|cc|cart[aã]o|passw|senha|token|key|secret)"
```
Follow the serializers to the routes to list which endpoints expose the data.

### AP-04: Insecure password storage

**Signs**
- Password stored or compared in plain text, including in seeds.
- Fast or unsalted hash: MD5, SHA-1, plain SHA-256.
- Homemade algorithm, encoding (base64) treated as encryption, or a default password.

**Search**
```bash
scan "md5|sha1|sha256|createHash|base64|[Cc]rypt"
scan "(senha|password|pass) *= *(\?|'|\")"
```

**Do not flag:** a fast hash used for a checksum or cache key.

### AP-05: Fake or missing authentication

**Signs**
- Fixed, predictable or unsigned token.
- Login that issues a token no route verifies.
- Administrative, financial or destructive route without access control.
- Client sets its own role (`role`, `is_admin`) on sign-up or update.
- Operation on behalf of an existing user without verifying identity.

**Search**
```bash
scan "fake|dummy|mock.*token|token.*\+ *str\("
scan "/admin|reset|/reports?|/relatorios?"
scan "[Aa]uthorization|jwt|login_required|passport|session\["
```
The last search should find the code that **verifies** access. No results, or only the code that issues the token, indicates that verification is missing.

**Note:** requiring authentication changes the API contract. List it under `Contract changes` in the report.

### AP-06: God Class / God Module

**Signs**
- One file or class accumulates 4 or more responsibilities (routing, validation, business rules, data access, serialization, configuration, integration).
- One data or logic file serves several domains without separation.

**Search:** use the responsibility map from Phase 1. Size alone is not enough: a long, cohesive file is not a God Class.

**Adjustment:** HIGH when 2 or 3 responsibilities are mixed, or when several domains share a file within a single layer.

---

## HIGH

### AP-07: Logic in the wrong layer

**Signs**
- Route or controller that runs SQL or ORM calls directly, even when a models layer exists.
- Model that knows about HTTP: reads the request, builds a response or chooses a status code.
- Route or controller with calculations, pricing policy, status transitions or approval decisions.
- Handler that does parsing, validation, business rules, persistence and response in sequence.
- Data access function that also applies a discount, tax or policy.
- Email, SMS or charge sent from inside the handler.

**Quick test:** can the rule be tested without HTTP and without a database? If not, it is a finding.

**Search**
```bash
scan "\.query\b|session\.(add|get|delete|commit|execute)|\.execute\(|db\.(run|get|all|each)\(" | grep -iE "^[^:]*(route|controller|handler|view)[^:]*:"
scan "jsonify|request\.|import.*request|res\.(json|status|send)" | grep -iE "^[^:]*(model|repositor|entit)[^:]*:"
```
The filters rely on file names. If the project does not separate layers by file, use the responsibility map from Phase 1.

**Do not flag:** a short handler that validates, calls a function and responds; a serializer such as `to_dict()` that only returns data.

**Adjustment:** MEDIUM if it is only isolated, simple data access, with no business rule involved.

### AP-08: Mutable global state and coupling

**Signs**
- Global connection, cache or counter changed during requests.
- Class that creates its own dependencies (`new Database()` in the constructor).
- Dependency imported directly, impossible to replace in tests.
- `if/elif` or `switch` on a type that selects behavior and must be edited for every new case (OCP).
- Subclass that breaks what callers expect from the base: throws "not supported", ignores a parameter or returns another type (LSP).
- Class forced to implement or receive methods it does not use (ISP).

**Search**
```bash
scan "^ *global |^(let|var) [A-Za-z_]+ *= *(\{\}|\[\]|0|null)|^[a-z_]+ *= *(None|\{\}|\[\])$"
scan "this\.[a-z]+ *= *new |check_same_thread *= *False"
```

**Do not flag:** constants, the framework instance, extensions it initializes (e.g. `db = SQLAlchemy()`); a short, stable conditional; missing interfaces or inheritance. OCP, LSP and ISP need a concrete problem in the code, not a hypothetical future one.

**Adjustment:** MEDIUM if the finding is only OCP, LSP or ISP.

### AP-09: Insecure runtime configuration

**Signs**
- Debug mode always on, especially with the server exposed on `0.0.0.0`.
- CORS open to any origin in an API with private data.
- Environment configuration (port, database, host) scattered through the code.

**Search**
```bash
scan "debug['\"]?\]? *[=:] *[Tt]rue|0\.0\.0\.0|CORS\(app\)|cors\(\)"
```

**Adjustment:** MEDIUM if it is only scattered configuration, with no exposure.

---

## MEDIUM

### AP-10: N+1 queries

**Signs**
- Database query inside a loop, either directly or through a function called in it.
- Lazy relationship accessed inside a loop or serializer.
- Several separate counts that one `GROUP BY` would solve.

**Search:** find loops (`for`, `forEach`, `map`) in handlers and data functions and check whether the body reaches a query.

Include the math in the finding. Example: "1 + N + N×M queries; 100 records with 3 items generate 401".

### AP-11: Missing or inconsistent validation

**Signs**
- Body, query string or parameter used without checking presence, type and range.
- Direct conversion (`int(x)`, `parseInt`, `float`) without handling invalid values.
- Creation validates and update does not, or they use different rules.
- Reference to another entity without checking that it exists.
- Quantity or monetary value that accepts negatives.

**Search**
```bash
scan "(int|float)\([a-z_]+\)|request\.(get_json|args|form)|req\.(body|params|query)"
```

**Adjustment:** HIGH if invalid input crashes the process or corrupts data.

### AP-12: Inadequate error handling

**Signs**
- Same `try/catch` block repeated in every handler, with no central handler.
- Internal exception message returned to the client.
- Untyped `except:`, empty `catch` or ignored `err` parameter.
- Operation that reports success even when it failed or changed nothing.
- Different error formats in the same API (text and JSON).

**Search**
```bash
scan "except *:|except Exception|catch *(\([a-z]*\))? *\{ *\}|str\(e\)|err\.(message|stack)"
scan "errorhandler|app\.use\(\(err|ControllerAdvice"
```
The second search should find the central handler. No results indicates that it is missing.

### AP-13: Duplicated code

**Signs**
- Nearly identical blocks in two or more functions.
- Same rule rewritten when a function for it already exists.
- Repeated record → response mapping.
- Validation copied between creation and update.

Compare functions with similar names (`list_x` and `list_x_by_y`, `create` and `update`). Report every location and point out copies that have already diverged.

### AP-14: Writes without a transaction or integrity

**Signs**
- Two or more dependent writes without a transaction or without rollback on error.
- Deletion that leaves orphaned records.
- Read followed by a write to a balance or stock without a condition in the write itself.

**Search**
```bash
scan "BEGIN|transaction|rollback|commit\(|FOREIGN KEY|REFERENCES|ForeignKey"
```

### AP-15: Deprecated APIs

**Procedure**
1. Take the versions of the language, framework and dependencies from Phase 1.
2. Consult Context7 for the deprecated APIs of each one, as described in the documentation lookup reference, and search the code for them.
3. Run the searches below. The table lists common cases and is only a starting point: confirm in Context7 that each one found is deprecated in the project's version.
4. When possible, run with warnings enabled: `python -W default`, `node --trace-deprecation`.

Do not call something deprecated without a source: the documentation or a runtime warning.

| Stack | Deprecated | Modern replacement |
|---|---|---|
| Python | `datetime.utcnow()`, `utcfromtimestamp()` | `datetime.now(timezone.utc)` |
| SQLAlchemy | `Model.query.get(id)` | `db.session.get(Model, id)` |
| SQLAlchemy | `sqlalchemy.ext.declarative.declarative_base` | `sqlalchemy.orm.DeclarativeBase` |
| Flask | `@app.before_first_request`, `FLASK_ENV` | Initialization in the app factory, `FLASK_DEBUG` |
| Node.js | `new Buffer(x)` | `Buffer.from(x)` |
| Node.js | `crypto.createCipher()` | `crypto.createCipheriv()` |
| Node.js | `url.parse()` | `new URL()` |
| JavaScript | `str.substr()` | `str.slice()` |
| Express | `req.param()`, `app.del()`, `res.send(status, body)` | `req.params`, `app.delete()`, `res.status(s).send(body)` |
| Express | `body-parser` package for JSON | `express.json()` |
| Spring | `WebSecurityConfigurerAdapter` | `SecurityFilterChain` bean |
| Go | `io/ioutil` | `io` and `os` |
| PHP | `mysql_*` | PDO |

**Search**
```bash
scan "utcnow|utcfromtimestamp|\.query\.get\(|ext\.declarative|before_first_request|FLASK_ENV"
scan "new Buffer\(|createCipher\(|url\.parse\(|\.substr\(|req\.param\(|app\.del\(|body-parser"
scan "WebSecurityConfigurerAdapter|io/ioutil|mysql_(query|connect)"
```

**Adjustment:** HIGH if the API has already been removed in the version in use. If nothing is found, record "No deprecated APIs identified." in the report.

---

## LOW

### AP-16: Magic numbers and strings

**Signs:** limit, percentage, status or role written directly in the logic, especially if repeated.

**Search**
```bash
scan "[<>]=? *[0-9]{2,}|\* *0\.[0-9]+|(not )?in \[['\"]"
```

**Do not flag:** `0`, `1`, `100` in percentages, HTTP status codes and message texts used once.

### AP-17: Poor names

**Signs:** single-letter variable outside short loops, non-obvious abbreviations, numeric suffixes (`cursor2`), name that shadows a built-in (`id`, `list`, `type`), name that does not match what the function does.

**Search**
```bash
scan "(let|const|var) [a-z]{1,2} *=|^ *[a-z]{1,2} = |[a-z]+[0-9] *= |def [a-z_]+\((id|list|type)[,)]"
```

**Note:** JSON field names are part of the contract. Rename only internal variables.

### AP-18: Dead code and unused dependencies

**Signs:** import, function, constant, module or manifest dependency that nothing uses; variable written and never read.

**Search:** for each import, exported function and dependency, look for uses outside its declaration. Linters help, if already installed: `ruff check --select F401`, `eslint` with `no-unused-vars`.

**Adjustment:** before proposing removal, check whether the code is the correct version of something rewritten elsewhere. If so, recommend using it instead.

### AP-19: Print instead of logging

**Signs:** `print`, `console.log`, `System.out.println` or `fmt.Println` in application code, with no level or context.

**Search**
```bash
scan "\bprint\(|console\.log\(|System\.out\.print|fmt\.Print"
```

**Do not flag:** command-line scripts and seeds.

**Adjustment:** if it prints sensitive data, also record it under AP-03.

### AP-20: Verbose conditionals

**Signs:** `if/else` that only returns `true` or `false`, 3 or more levels of nesting, comparison with a boolean literal.

**Search**
```bash
scan "return ([Tt]rue|[Ff]alse)|== *([Tt]rue|[Ff]alse)"
```
