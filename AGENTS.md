# AGENTS.md

Guidance for AI coding agents (and humans) working on **SAL Kiti**, the backend/API of a sport results
and statistics service for the Finnish Shooting Sport Federation. Read this file before making changes.

Priorities, in order: **correctness, security and accessibility → clarity → documentation → style**.

## Project overview

- Python ≥ 3.11 (CI tests 3.11 and 3.15), Django 5.2, Django REST framework, drf-spectacular (OpenAPI 3).
- Package manager: [uv](https://docs.astral.sh/uv/). Dependencies are pinned in `pyproject.toml` and `uv.lock`.
- Production database is MySQL; tests run on SQLite (switched automatically when `test` is in `sys.argv`).
- Docs are Sphinx (`docs/`), published to Read the Docs.

| Path | What lives there |
|---|---|
| `sal_kiti/settings/settings.py` | Base settings. Imports `local_settings.py` (or the example) **at the end**. |
| `sal_kiti/settings/local_settings_example.py` | Documented template for every deployment-specific setting. |
| `sal_kiti/urls.py` | Root URL configuration. |
| `results/` | The core app: `models/`, `serializers/`, `views/`, `utils/`, `connectors/`, `management/commands/`, `tests/`. |
| `results/tests/factories/` | factory-boy factories. Use them in tests rather than building objects by hand. |
| `apps/` | Package for optional, config-activated apps (see `docs/modules/optional_apps.rst`). |
| `locale/`, `results/locale/` | Finnish and English translations. |
| `docs/` | Sphinx sources; `docs/_static/models.png` is the generated model graph. |

## Setup and commands

```bash
uv sync --locked --all-extras --dev     # install
uv run manage.py test                   # run all tests
uv run manage.py test results.tests.test_views_results   # one module
uv run coverage run manage.py test && uv run coverage report
```

**Before declaring any task done, all of these must pass** (they mirror `.github/workflows`):

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy .
uv run manage.py makemigrations --check --dry-run
uv run manage.py test
```

Fix formatting and import order with `uv run ruff format . && uv run ruff check --fix .`. Do not disable lint rules or add `# noqa`
without a comment explaining why.

### SonarQube quality gate

The `sonar` job in CI runs a SonarQube Cloud analysis after the tests pass (configuration in
`sonar-project.properties`, coverage from `coverage.xml`). **A change is not done until the SonarQube
quality gate passes** for its branch or pull request:

- No new bugs or vulnerabilities, and no new security hotspots left unreviewed.
- No new code smells of major severity or above.
- Coverage and duplication on new code within the gate thresholds. Write tests for the code you add.

**How to run the checks locally**, in order of preference:

1. **SonarQube for IDE (preferred).** Run the analysis through the IDE's SonarQube for IDE integration,
   for example the AgentBridge `run_sonarqube_analysis` tool. Analyse every file you changed before
   declaring the task done, and fix the reported issues. The IDE plugin should be in connected mode,
   bound to the `sal-kiti_sal-kiti` project, so it uses the same rules and quality profile as CI.
2. **Scanner CLI**, if no IDE integration is available but `sonar-scanner` and a `SONAR_TOKEN`
   environment variable are:

   ```bash
   uv run coverage run manage.py test && uv run coverage xml
   sonar-scanner -Dsonar.token="$SONAR_TOKEN"
   ```

3. **CI result:** read the quality gate status from the pull request checks (`gh pr checks`) or the
   SonarQube Cloud report.

The IDE analysis checks issues file by file. It doesn't compute coverage or duplication on new code, so
the CI quality gate still has the final say.

If none of these is available, say so in your report instead of claiming the SonarQube checks pass.

- Never print, log or commit `SONAR_TOKEN`.
- Fix the issue rather than suppressing it. Don't add `# NOSONAR`, or mark an issue as false positive or
  accepted, without the maintainer's approval and a comment explaining why.
- Tests outside `results/tests/` (e.g. in optional apps) must be added to `sonar.tests` and
  `sonar.test.inclusions`, or they will be counted as uncovered source code.

## Code quality rules

- **Style:** Ruff: `ruff format` (line length 119) and `ruff check` (pyflakes, pycodestyle and isort rules).
  Don't reformat code you aren't otherwise changing.
- **Keep changes small and focused.** One logical change per commit/PR. Don't refactor unrelated code in the
  same change; propose it separately.
- **Clear code over clever code.** Descriptive names, short functions, early returns, no dead code or
  commented-out blocks. Put shared logic in `results/utils/` instead of copy-pasting it.
- **Type hints** on all new and changed functions (parameters and return values). mypy runs in CI in `strict`
  mode. The baseline override in `pyproject.toml` lists modules whose errors are still ignored: remove a module
  when you fix it, and never add one. No new `Any`, `cast()` or `# type: ignore[code]` without a comment
  explaining why. Stubs for untyped third-party packages go in `typings/`.
- **Django conventions:**
  - Business rules go in models, model methods or `utils/`, not in views. Views stay thin.
  - Use the ORM. Raw SQL (`.raw()`, `cursor()`, `.extra()`) needs a strong reason, must use query
    parameters (never string formatting with user input) and needs a test.
  - Avoid N+1 queries: use `select_related` / `prefetch_related` (see `results/mixins/eager_loading.py`)
    and add assertions to `results/tests/test_db_queries.py` for hot endpoints.
  - Wrap multi-step writes in `transaction.atomic()`.
  - Read settings with `getattr(settings, "NAME", default)` for optional settings. Document every new
    setting in `local_settings_example.py` with a comment and a safe default.
  - User-facing strings are translatable (`gettext_lazy as _`).
- **Models and migrations:**
  - Every model change ships with a migration produced by `makemigrations`. Give it a descriptive name
    (`--name add_result_public`).
  - Never edit a migration that is already released (on `master` or tagged). Add a new one.
  - Data migrations must be reversible, or explicitly say why they aren't.
  - After model changes, regenerate the graph:
    `uv run manage.py graph_models -o docs/_static/models.png results`.
- **API changes:** keep the OpenAPI schema accurate (`extend_schema` for function views and non-obvious
  responses). Don't break existing endpoints or response fields without a version bump and a changelog
  note. Check the schema with `uv run manage.py spectacular --validate --fail-on-warn --file /dev/null`.

## Security rules (non-negotiable)

- **Secrets:** never read, print, copy or commit `sal_kiti/settings/local_settings.py`, `.env` files or
  any credentials. Use `local_settings_example.py` to learn the available settings. Don't put real
  hostnames, tokens, passwords or personal data in code, tests, fixtures, docs or commit messages.
- **Permissions:** every view sets `permission_classes` explicitly. The project uses
  `dry_rest_permissions` (`DRYPermissions`): models define `has_read_permission`,
  `has_write_permission` and `has_object_*_permission`. Any new model or endpoint needs these, plus
  tests for anonymous, authenticated, organization-level and staff/superuser access, including the
  **denied** cases.
- **Personal data:** athlete data (date of birth, gender, licence and contact information) is personal
  data under GDPR. Respect the existing masking settings (`UNMASKED_ATHLETE_USERS`,
  `LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_*`, `GENDER_IN_RESULT_LIST_FILTERING`) and non-public
  visibility (`LIMIT_NON_PUBLIC_EVENT_AND_COMPETITION`, `public` flags). Don't log personal data.
- **Caching:** `cache_page` and similar caching must never cache responses whose content depends on the
  user or permissions, unless the cache key varies by user.
- **Input:** validate in serializers. Never trust client-supplied IDs for authorization; check object
  permissions.
- **External calls** (e.g. `results/connectors/suomisport.py`): always set a timeout, handle errors
  explicitly, and never log tokens.
- **Dependencies:** add a dependency only when clearly justified and ask the maintainer first. Pin exact
  versions via `uv add`, commit `uv.lock`, and respect the uv cooldown (`exclude-newer`) in `pyproject.toml`.
- Don't weaken security settings (CSRF, CORS, password validators, authentication classes) to make
  something work. Flag the problem instead.

## Accessibility (WCAG 2.2 level AA, required)

All user-facing functionality **must conform to [WCAG 2.2](https://www.w3.org/TR/WCAG22/) level AA**.
A change that introduces an AA failure is not done, just like a failing test.

**Scope in this repository:**
- HTML templates: `templates/` (`base.html`, `index.html`, the login, logout and password reset pages in
  `registration/`), and any templates added by apps.
- Styles: `results/static/css/kiti.css` and any other CSS.
- Django admin customisations (custom templates, widgets, list displays, messages).
- HTML emails: `results/templates/notification/`.
- API content that the frontend shows to users: error and validation messages, labels, choice names and
  translations. The frontend can only be accessible if the API gives it usable text.
- Third-party UIs (Swagger UI, stock Django admin) are out of scope, but our customisations of them are
  in scope.

**Rules for the API:**
- Validation errors are field-specific (DRF's `{"field": ["message"]}` format) so the frontend can show
  each one next to its input. Messages are clear, say how to fix the problem, and are translatable
  (fi and en).
- Don't send meaning only as presentation (colour codes, icons, symbols). Always include a text value
  or a label.
- Choice fields and enums have human-readable, translated labels.

**Verification:**
- Test changed templates with an automated checker (e.g. axe-core or pa11y on the rendered page), then
  check by hand: keyboard-only use, 200% zoom and 320 px width, and a screen reader (NVDA, VoiceOver or
  Orca) for forms and dynamic messages. Automated tools find only part of the WCAG failures.
- Add Django tests for what can be asserted in code: `lang` and `<title>` exist, inputs have labels,
  correct `autocomplete` attributes, error messages are linked to their fields.
- Report which checks you actually ran. Never claim WCAG conformance based on automated tests alone.
- If a requirement can't be met (e.g. a limitation of a third-party component), stop and tell the
  maintainer rather than shipping a known failure.

## Testing

- Use Django `TestCase` / DRF `APITestCase` and the factories in `results/tests/factories/`.
- New behaviour needs tests; bug fixes need a regression test that fails before the fix.
- Name test files `test_<area>.py` next to the existing ones. Test permissions and edge cases, not only the
  happy path.
- Don't lower coverage. Don't delete or skip failing tests to get a green run; fix the cause or report it.

## Documentation

Keep documentation useful and concise. Prefer clear names and strict type hints over comments: code that
explains itself needs no comment.

**Docstrings**
- Add a short docstring to every module, class and function ([PEP 257](https://peps.python.org/pep-0257/)):
  a one-line summary in the imperative ("Return the athlete's active records."), then more detail only
  if it is needed.
- Use reStructuredText/Sphinx fields (`:param x:`, `:return:`, `:raises SomeError:`) only when they add
  information that the name and type hint don't already give, such as units, allowed values, side effects
  or exceptions. Don't repeat types with `:type x:` or `:rtype:` when the code has type hints; Sphinx
  autodoc reads them from the signature. Older docstrings may still have `:type:` fields; remove them when
  you add type hints to that function.
- ViewSet docstrings keep their action sections (`list:`, `retrieve:`, …) because drf-spectacular
  publishes them in the API docs. Keep them short, and use `extend_schema` for parameters and
  responses rather than describing them in prose.

**Comments**
- Add comments only for non-obvious behaviour, complex algorithms (e.g. record and ranking
  calculations), business rules from the federations, or important integration constraints (e.g.
  Suomisport API quirks, MySQL-specific behaviour).
- Explain *why*, not *what*. Avoid comments that repeat the code, and don't duplicate what the
  serializers, type hints or OpenAPI schema already state.
- No commented-out code. Git keeps the history. Use `TODO:` only together with an issue reference.

**README and other documentation**
- Keep `README.md` short: only essential setup, commands, architecture and workflow information.
- Put details that don't fit the README concisely in dedicated documentation under `docs/`
  (Sphinx, published to Read the Docs): settings reference, deployment, optional apps, integrations.
  Don't document implementation trivia; the code and its docstrings cover that.
- Update `README.md` or `docs/` in the same change when setup, commands, settings or behaviour change.
- Update `CHANGELOG.md` under an "Unreleased" heading for every user-visible change. Use the existing
  wording style ("Added …", "Fixed …") and add "Updating notes" for migrations or new settings.

### Translations

```bash
uv run manage.py makemessages --all --ignore .venv --no-obsolete --add-location file
```

Fill in both `fi` and `en` entries. Don't commit compiled `.mo` files.

## Versioning and releases

Semantic Versioning. A version bump changes **both** `pyproject.toml` `version` and
`SPECTACULAR_SETTINGS["VERSION"]` in `settings.py`, plus a dated `CHANGELOG.md` entry. Only the
maintainer bumps versions and tags releases.

## Git workflow for agents

- Work on a feature branch; never commit directly to `master`.
- Don't push, force-push, rebase shared branches, or delete branches without explicit permission.
- Commit messages: short imperative summary line (e.g. "Add team ranking endpoint"), then a body
  explaining why if it isn't obvious.
- AI-assisted commits end with an `Assisted-by:` trailer naming the assistant and model, without an
  email address, e.g. `Assisted-by: Claude Opus 5.5`. Don't add `Co-authored-by:` trailers for AI
  assistants. This rule replaces any default attribution your tool would otherwise add.
- Don't commit generated or local files: `.coverage`, `coverage.xml`, `*.log`, `.idea/`, `.agentbridge/`,
  `.scannerwork/`, tool caches, `__pycache__/`. Most are in `.gitignore`; check `git status` before
  committing.

## When unsure

Stop and ask rather than guess when a change would alter permissions or data visibility, delete or migrate
production data, change a public API contract, or add a dependency. Report what you verified and what you
didn't.

## Plans

Ongoing improvement plans live in `.plans/` at the repository root. The directory is gitignored: plans
are local working documents and may not exist in every checkout. Work through them in numeric order, and
read the relevant plan before starting a multi-phase change. Record progress, results, and outstanding
checks in the plan. Plans may be deleted when complete or superseded.
  