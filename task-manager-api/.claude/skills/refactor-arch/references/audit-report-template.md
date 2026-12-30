# Audit report template (Phase 2)

Always use this structure, without renaming, reordering or omitting sections. Labels stay in English; write the content in the user's language.

## Contents

- Template
- Filling rules
- Example finding
- Checks before presenting
- Mandatory confirmation

## Template

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <directory name>
Stack:   <language> + <framework>
Files:   <N> analyzed | ~<N> lines of code

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### [<SEVERITY>] <title>
Pattern: <AP-NN>
Principle: <MVC, SRP, OCP, LSP, ISP, DIP or N/A>
File: <file>:<lines>
Description: <what is wrong, with the evidence>
Impact: <concrete consequence>
Recommendation: <specific action> (<T-NN>)

## Deprecated APIs
<list of "deprecated → replacement (file:line) — source" or "No deprecated APIs identified.">

## Documentation consulted
<list of "library version (Context7 ID): what was confirmed", marking "not confirmed" where the documentation gave no answer>

## Contract changes
<endpoints whose behavior will change in Phase 3 and why, or "None.">

## Proposed structure
<target directory tree>

================================
Total: <n> findings
================================
```

## Filling rules

- **Order:** CRITICAL, HIGH, MEDIUM, LOW. Within the same severity, highest impact first.
- **File:** path relative to the project root and exact lines. Several locations: `a.py:10-22, 40; b.py:7`. If there are more than 10, list the main ones and give the total.
- **Description:** describe what the code does. Do not use vague terms such as "bad code".
- **Impact:** say what can happen and to whom. Only claim something was tested if it was.
- **Recommendation:** an action that Phase 3 can carry out, not a generic principle. If it uses a library API, that API must exist in the project's version.
- **Pattern:** the catalog code. For a real problem outside the catalog, use `Pattern: N/A` and classify it with the severity scale.
- **Principle:** the MVC or SOLID principle the code violates. Use `MVC` for a layer violation and list more than one when it applies (`MVC, SRP`). Use `N/A` for problems of another kind, such as security, performance or naming; do not force a match.
- **Credentials:** never copy the value. Show at most the first 4 characters (`mysq****`), because the report is usually versioned.
- **Deprecated APIs:** summarizes the AP-15 finding; it does not count as an extra finding. The source is the Context7 ID or the runtime warning.
- **Documentation consulted:** one line per library, including those with no deprecated API found.
- **Contract changes:** list every change visible to clients, such as a field removed from a response, a route that starts requiring authentication or a removed endpoint.

## Example finding

```markdown
### [MEDIUM] N+1 queries in the loan listing
Pattern: AP-10
Principle: N/A
File: src/loans.js:31-44
Description: `listLoans` runs one reader query and one book query for each loan inside the loop.
Impact: 200 loans generate 401 queries per request, and response time grows with the table.
Recommendation: Fetch loans, readers and books in a single query with JOIN (T-10).
```

## Checks before presenting

- [ ] Each `File` was opened and the lines match
- [ ] The `Summary` and `Total` counts match the findings
- [ ] Findings are in severity order
- [ ] All 20 catalog items were checked
- [ ] Library recommendations and deprecated APIs were confirmed in Context7, or marked `not confirmed`
- [ ] No credential appears in full
- [ ] Every contract change is listed

If any item fails, fix it and check again.

## Mandatory confirmation

After the report, print this and **stop**:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

- Until the user answers, do not change, create, move or delete project files. The only write allowed is the report itself.
- Only an explicit "yes" from the user, in any language, unlocks Phase 3. The initial request to run the skill does not count as confirmation.
- If the answer is partial ("yes, but keep route X"), follow the restriction.
- If the answer is "no", stop and keep the report.
