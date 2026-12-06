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

## Documentation
Documentation in the Read the Docs: https://sal-kiti.readthedocs.io/

## Development
### Style guide
Use black and isort for formatting and sorting imports.
Use flake8 for linting.

### Translations

Do not include line numbers or obsolete translations in the translation files.

python manage.py makemessages --all --ignore .venv --no-obsolete --add-location file

### Model graph
Update model graph after changes.

python manage.py graph_models -o docs/_static/models.png results
