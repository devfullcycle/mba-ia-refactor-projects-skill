# MVC architecture guidelines (Phase 3)

Defines the target architecture and how to validate the result.

## Contents

- Layers and responsibilities
- Dependency rule
- SOLID principles
- Where each thing goes
- Directory structure
- Adapting to the starting point
- Preserving the contract
- Execution order
- Validation
- Completion criteria

## Layers and responsibilities

| Layer | Does | Does not |
|---|---|---|
| **Config** | Read and validate environment variables in one place | Contain secrets or business rules |
| **Models** | Data access, entities and each entity's own rules | Know about HTTP, build responses, send notifications |
| **Controllers** | Coordinate the flow: validate input, call models or services and choose the outcome | Contain SQL, ORM calls or business calculations |
| **Views/Routes** | Bind method and path to a controller; define the response format | Contain validation, business rules or data access |
| **Middlewares** | Error handling, authentication, request logging | Contain rules of a specific domain |
| **Services** (optional) | Rules spanning several entities, transactions and external integrations | Know about HTTP |
| **Entry point** | Assemble the application: create dependencies, register routes and middlewares, start | Contain logic |

In a JSON API, the View is the representation of the response: routes plus serializers.

**When to create a service:** the flow writes to more than one entity, calls an external system or has a rule worth testing in isolation. Simple CRUD goes from controller to model. Do not create services that only forward calls.

## Dependency rule

```
routes → controllers → services (if any) → models → database
```

- Each layer only knows the ones to its right. A model never imports a controller.
- Routes and controllers never access the database directly. Services may open a transaction, but the queries stay in models.
- Request and response objects do not go past the controller.
- External dependencies (connection, gateway, email) arrive by parameter or constructor and are created in the entry point.
- Config is read in the entry point and passed on.

## SOLID principles

| Principle | In this architecture | Typical violation | Catalog |
|---|---|---|---|
| **SRP** (single responsibility) | Each class or module has one reason to change: one layer, one domain | Handler that validates, calculates, saves and responds | AP-06, AP-07 |
| **OCP** (open/closed) | A new case is added without editing the existing flow | `if/elif` by type that grows with every new case | AP-08 |
| **LSP** (Liskov substitution) | An implementation can replace another without the caller noticing | Subclass that throws "not supported" | AP-08 |
| **ISP** (interface segregation) | A consumer receives only what it uses | Service that receives the whole application to send an email | AP-08 |
| **DIP** (dependency inversion) | Services and controllers receive their dependencies | `new Database()` in the constructor, global connection | AP-08 |

SRP and DIP guide every refactoring here. Apply OCP, LSP and ISP only to fix a reported finding: do not create interfaces, base classes or factories for a single implementation.

## Where each thing goes

| Code found | Destination |
|---|---|
| SQL or ORM call | `models/` |
| Check for required field, type or range | Validator called by the controller |
| "Is it overdue?", "can it be canceled?" | Model method |
| Order total, discount, stock deduction | `services/` |
| Record-to-response conversion | Serializer (`views/` or a model method without sensitive fields) |
| Email, SMS, payment | `services/`, behind an injected interface |
| `CREATE TABLE` and connection | Database module |
| Initial data | Separate seed script; keep the automatic run if the application relied on it |
| Domain constants | Next to the model that uses them |

## Directory structure

Reference structure. Create only the directories that will have content.

```
<root>/
├── <original entry point>      # same start command
├── .env.example                # variable names, no real values
└── src/
    ├── config/
    ├── models/
    ├── services/               # optional
    ├── controllers/
    ├── views/ or routes/
    ├── middlewares/
    └── app.<ext>               # assembles the application
```

- One file per domain in each layer, following the language's convention: `book_model.py`, `book.model.js`, `BookController.java`.
- If the framework has its own structure (Rails, Django, Laravel, Spring, NestJS), follow it and apply only the responsibilities in the table above.
- Keep the language and naming style already used in the project.

## Adapting to the starting point

| Phase 1 classification | Strategy |
|---|---|
| Monolithic | Create the full structure and move the code by domain |
| Partially layered | Keep existing directories and names, create only the missing layers and move only what is in the wrong place |
| MVC | Do not restructure; fix individual findings |

In a partially layered project, do not move code to `src/` just to match the reference tree. If a correct but unused function already exists, start using it instead of creating another.

## Preserving the contract

For valid requests, these must stay the same: method, path, field names, HTTP status and response structure.

**Changes allowed without extra approval**
- Invalid input that caused a 500 now returns a 4xx.
- An internal error message becomes generic.

**Changes that must be listed under `Contract changes` in the approved report**
- Removing a password, hash or secret from responses.
- Rejecting with a 4xx incorrect input that used to be accepted.
- Requiring authentication on a previously open route.
- Removing an endpoint that runs arbitrary SQL or code.
- Changing the error or date format.

If a contract change comes up that is not in the approved report, ask before applying it.

**Existing data:** do not delete or recreate the user's database. If a format changes (e.g. password hash), accept the old one and convert gradually.

**Dependencies:** prefer what is already installed or the standard library. If a new package is needed, add it to the manifest and tell the user.

## Execution order

Work in small steps, with the application running at the end of each one:

1. Check that Git is clean. If there are uncommitted changes, tell the user before continuing.
2. Record the current behavior (see Validation).
3. Config and entry point.
4. Database and models, one domain at a time.
5. Services and controllers.
6. Routes and serializers.
7. Error handling, authentication and logging.
8. Cleanup: names, constants, dead code. Delete old files only when nothing imports them anymore.
9. Final validation, done by a subagent.

Do not commit unless the user asks.

## Validation

### Before refactoring: record the baseline

The main agent does this step. Create a working directory **outside the project** with:

- **A copy of the original project**, with its own database, running on a free port.
- **A replay script** that receives the base URL and the output file and calls **all** endpoints in the Phase 1 inventory, in a fixed order, with at least one success case and one error case each.
- **The baseline file** written by the script: method, path, request body, status and response body of each call.

Send the output to files and read only a summary (calls made, status codes). Check that no endpoint in the inventory is missing. Keep the script and the baseline until the end of Phase 3.

### After refactoring: validate with a subagent

If routes now require authentication, first extend the script: keep the original calls and add the same calls with a valid token. Do not change it in any other way.

Start a general-purpose subagent with this prompt. It does not see the conversation, so fill in every field:

```
Validate a refactoring by comparing the application's behavior with a recorded baseline.

Refactored project: <absolute path>
Start command: <command>
Port and environment variables: <values or how to set them>
Initial database state: <how to recreate it, e.g. seed command>
Replay script: <absolute path and usage>
Baseline file: <absolute path>
Approved contract changes: <list from the report, or "None">
Test command: <command, or "None">

1. Copy the refactored project to a new temporary directory and work only there. Do not edit the project, the script or the baseline, and do not fix anything you find.
2. Start the application with the start command, on a free port, with the database in the initial state.
3. Run the replay script and compare the result with the baseline: status, field names, structure and stable values. Ignore generated ids, dates and tokens. Compare calls made with a token to the original call without one.
4. In your copy, test the .env file: start the application once with a .env that sets a different port, without exporting any variable, and check that it uses that port. Then start it without a .env file and note what happens.
5. Run the tests, if there is a command.
6. Stop only the processes you started and remove your temporary copy.

Report only:
- Boot: ok or failed, with the relevant error lines and new warnings
- Boot with .env: whether the values in the file were used
- Boot without .env: result
- Endpoints: <same>/<total>
- Differences: method, path, expected, received, and whether it matches an approved contract change
- Tests: result
- Not validated: what could not be run and why
Do not include full logs or full responses.
```

If subagents are not available, follow the same prompt yourself.

### Handling the result

| Result | Action |
|---|---|
| Same | Continue |
| Different and listed under `Contract changes` | Continue and record it |
| Different and not listed | Regression: fix it and start a new validation |

Also required:

- The application starts with the original command, with no new errors or warnings.
- The application loads `.env` by itself with the original start command, if the project has a `.env.example`.
- Startup works without `.env`: either there is a safe development default, or the message says which variable is missing.
- Existing tests pass, if any.
- The catalog searches no longer find the fixed findings. Run these yourself.

When everything is done, stop only the processes you started and remove the working directory.

If running is not possible (unavailable dependency or external service), say what was not validated. Never mark `✓` on something that was not run.

## Completion criteria

- [ ] Configuration is centralized, with no secrets in the code, and `.env` is loaded at startup
- [ ] Models concentrate data access and know nothing about HTTP
- [ ] Controllers have no SQL, ORM calls or business calculations
- [ ] Routes only bind paths to controllers
- [ ] Controllers and services receive their dependencies instead of creating them
- [ ] Error handling is centralized
- [ ] Entry point is clear and the start command is preserved
- [ ] Application starts without errors
- [ ] All endpoints in the inventory were compared
- [ ] Each finding in the report is fixed or listed as pending, with the reason

Print at the end:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<directory tree>

## Validation
  <✓ or ✗> Application boots without errors
  <✓ or ✗> Endpoints: <n>/<total> respond as before
  <✓ or ✗> Findings resolved: <n>/<total>

## Contract changes applied
<list or "None.">

## Pending
<unresolved findings and reason, or "None.">
================================
```
