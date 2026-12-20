# SAL Kiti
SAL Kiti (Kiti) is a sport results and statistics service created for the Finnish Shooting Sport Federation.

This is the backend/API side of Kiti.

Backend is written in Python, using [Django](https://www.djangoproject.com/) and
[Django REST framework](https://www.django-rest-framework.org/).

## Versioning
Kiti uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Check [CHANGELOG](CHANGELOG.md) for current status

## Requirements
Tested with Python 3.11 and 3.15.

Install requirements for production from requirements.txt and for development from
requirements_dev.txt

Copy sal_kiti/settings/local_settings_example.py to sal_kiti/settings/local_settings.py and edit as necessary.

## Optional apps
Deployment-specific features are optional Django apps under `apps/`. Enable them with `KITI_OPTIONAL_APPS` in
`local_settings.py`, or with the environment variable of the same name (comma-separated):

| App | Feature | API |
|---|---|---|
| `apps.divari` | SJAL divari, a team competition for archery clubs | `/api/divari/` |
| `apps.pohjolan_malja` | SAL Pohjolan Malja, club points from SM competitions | `/api/sal/pohjolanmalja/` |
| `apps.sjal_ranking` | SJAL archer ranking | `/api/sjal/ranking/` |

Run `python manage.py migrate` after enabling an app. Tests run for the core and the enabled apps only; CI tests both
with all apps and with none.

## Documentation
Documentation in the Read the Docs: https://sal-kiti.readthedocs.io/

## Development
### Style guide
Use Ruff for formatting, import sorting and linting:
`uv run ruff format .` and `uv run ruff check --fix .`.
Check types with `uv run mypy .` (strict mode).

### Translations

Do not include line numbers or obsolete translations in the translation files.

python manage.py makemessages --all --ignore .venv --no-obsolete --add-location file

### Model graph
Update model graph after changes.

python manage.py graph_models -o docs/_static/models.png results

KITI_OPTIONAL_APPS=apps.divari python manage.py graph_models -o docs/_static/divari.png divari
