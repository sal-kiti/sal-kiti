# Changelog

## Unreleased
- Added optional apps, enabled with the KITI_OPTIONAL_APPS setting.
- Added SJAL divari (`apps.divari`) and SJAL ranking (`apps.sjal_ranking`) from the sjal branch as optional apps.
- Moved Pohjolan Malja statistics to an optional app (`apps.pohjolan_malja`).
- SJAL ranking counts only public results.
- Fixed SJAL ranking listing athletes with the same name and no sport ID more than once.
- Fixed divari permissions: only organization members and staff may change or delete competitions and results, and
  only staff may recalculate seasons.
- Fixed divari teams not being copied to a new season.
- Fixed divari admin search.
- Fixed the "Missing requirement" result validation message not being translated.
- Fixed team record checks: a team result was only checked against the first matching record level.
- Fixed saving a personal result without an athlete (possible in the admin) failing in the record check.
- Fixed new competition notifications never being sent to sport managers.
- Fixed result validation and the `approve` command failing for an athlete without an organization when
  competition requirements are checked.
- Fixed the change log recording the previous request's user (or the default log user) instead of the user who
  made the change.
- Fixed Pohjolan Malja statistics failing on a result without an organization. Such a result now counts like an
  external organization's result.
- Fixed server errors in permission checks and event details when a competition type has no sport, an event or
  competition has no organization, or a competition has no event. A missing sport or organization now gives nobody
  its manager rights, so only staff and sport managers can delete or patch a competition in an event without an
  organization.
- Fixed a server error when a personal result without an athlete (possible in the admin) is changed through the API.
  The API now asks for the athlete.
- Fixed a server error when an area manager changes a partial result of an approved result.
- Fixed a server error (500 instead of 400) when an event is patched with a JSON array body, or a divari season
  calculation gets a JSON array body or a missing or non-numeric season.
- Removed the unused `-r` option of the `approve` management command. Competition requirements are always checked
  when results are approved, as before.
- Changed the API to return 403 instead of 400 when a user may not create, change or approve an athlete, event,
  competition, result, partial result, record or divari competition or result. The error is now in `detail`
  instead of `non_field_errors`.
- Changed the grouped result list (`group_results`) to an ORM query instead of raw SQL built from the query text.
  The `id` of each row is now the athlete's best result, and personal results without an athlete are left out
  instead of being summed into one row without an athlete.
- Changed code formatting and linting from black, isort and flake8 to Ruff (development only).
- Added type checking with mypy to CI (development only).

### Updating notes
Team records missed since 1.8.0 can be created with the `checkrecords` management command (unapproved, as usual).

API clients: permission errors from creating or changing objects now come with status 403 and
`{"detail": "…"}` instead of status 400 and `{"non_field_errors": ["…"]}`. The messages are unchanged.

Remove the `-r` option from any scheduled `approve` commands: it no longer exists and the command now fails with
it. Requirements are still always checked.

SAL deployments: add `"apps.pohjolan_malja"` to `KITI_OPTIONAL_APPS` in `local_settings.py` to keep the
Pohjolan Malja statistics. The API path is unchanged and no migrations are needed.

SJAL deployments: set `KITI_OPTIONAL_APPS = ["apps.divari", "apps.sjal_ranking"]` in `local_settings.py`. The
database is unchanged and no migrations are needed. The divari calculation API is now at `/api/divari/calculate/`;
the old path without the trailing slash still works.

## 1.8.0 - 2026-12-06
- Added type to CompetitionResultType.
- Added new competition notifications to sport managers.
- Improved admin views.
- Removed line numbers from translation files.
- Added package cooldown to uv to prevent supply chain poisoning.
- Added filters to check records management command
- Added gender filtering to result list. Disabled by default.
- Fixed area manager organizations.
- Fixed event patch API schema.
- Fixed competition permission when there is no event.
- Fixed event contact permissions.
- Updated requirements.

### Updating notes
Includes database changes, run migrations
- Added type to CompetitionResultType

## 1.7.1 - 2026-06-06
- Fixed uv.lock version

## 1.7.0 - 2026-06-06
- Updated to Django 5.2
- Updated other requirements
- Removed support for Python 3.9
- Changed package manager to uv
- Added public status to results
- Added new auth styles and templates to improve accessibility
- Improved AthleteInformation filtering
- Added has_results to competitions and events

### Updating notes
Includes database changes, run migrations
- Added public status results

## 1.6.0 - 2025-03-09
- Added sport managers
- Changed API schema to OpenAPI 3
- Changed CI testing from Travis to GitHub Actions
- Removed support for Python 3.8
- Fixed missing organization in permission check
- Updated Pohjolan malja calculation
- Updated requirements

### Updating notes
Includes database changes, run migrations
- Added manager group for sports
- Renamed manager group for areas

## 1.5.0 - 2024-12-16
- Added notifications for new events and competitions
- Added option to include competitions in event status change
- Added new event contact type
- Added athlete to EventContact filters
- Added limited event info to EventContact serializer
- Updated requirements

### Updating notes
Includes database changes, run migrations
- Added new event contact type

## 1.4.0 - 2024-06-21
- Updated to Django 4.2
- Updated requirements
- Added support to SuomiSport merits
- Fixed signal name for area group creation
- Updated type choices for event contacts
- Added missing basenames to routers
- Filter athlete information to currently valid

## 1.3.0 - 2023-12-17
### Changes
- Add support for area managers
- Remove support for Python 3.7
- Update requirements
- Add validation that competition dates are within event dates
- Lock competitions and events based on the end date, not start date
- Add organization id and abbreviation to Athletes filter
- Add ordering filter to events and competitions
- Fix permission group check in events serializer

### Updating notes
Includes database changes, run migrations
- Add groups to Area model
- Add area_competition option to competition levels

## 1.2.0 - 2022-07-09
### Changes
- Add description field to statistic links
- Add support for result greater or less than filtering
- Add info to AthleteLimitedSerializer and limit info values
- Change dry-rest-permissions to supported fork
- Fix licence check when licence type is not specified

### Updating notes
Includes database changes, run migrations
- Updated StatisticsLink model

## 1.1.0 - 2022-05-27
### Changes
- Remove support for Python 3.6
- Django upgraded to 3.2 series
- Requirements version updates
- Add extra searchable fields
- Ignore historical records in record approval
- Limit Pohjolan Malja statistics to positive positions
- Add support to saving statistics links

### Updating notes
Includes database changes, run migrations
- Added StatisticsLink model
- Django upgrade

## 1.0.1 - 2021-02-10
### Changes
- Fixed field name in event filter

## 1.0.0 - 2020-11-16
### Changes
- Requirements version updates
- Added missing text field to partial result nested serializer

## 0.4.0 - 2020-08-14
### Changes
- Added group by one support to statistics list
- Fixed missing user id in logging
- Changed parameter to limit organizations to users own 

## 0.3.0 - 2020-08-11
### Changes
- Added support nested partial results in results import
- Fixed various record check limitations and bugs
- Added partial record check limiting by result type and category
- Added option to specify if same result value should create a record
- Added result code to partial results
- Fixed partial result maximum value in team results
- Added competition calendar support
  - Added event information fields and event contacts
  - Added competitions to event serializer
  - Changed limit event information in competition serializer
  - Added event and Competition approval
- Added management task to get list of organizations from Suomisport
- Added setting to save only birth year from Suomisport
- Added timestamps to Competition, Event, Record and Result models
- Added management task for approvals based on last update date
- Added limit and search options for events and competitions
- Added until filter to competitions
- Added visibility restrictions setting for events and competitions
- Fixed multipart name case in Suomisport connector
- Added dry run option to result create and update
- Added text base partial result value
- Changed DateTime partial result value to Time
- Changed result values and limits to 3 decimals
- Added missing result info parameter to serializers

### Updating notes
Includes database changes, run migrations
- Added event related name to Competition model
- Added check_record_partial and limit_partial options to
  CategoryForCompetitionType model
- Added Event and Competition approval
- Added EventContact model
- Added various Event information fields
- Added result code to ResultPartial model
- Added created and changed timestamps to Competition, Event, Record and
  Result models
- Changed DateTime partial result value to Time
- Changed result values to 3 decimals
- Changed result limits to decimal values

## 0.2.0 - 2020-03-05
### Changes
- Added Suomisport connector
- Fixed results grouping
- Fixed templates path in settings
- Test and documentation updates

### Updating notes
Includes database changes, run migrations
- Changed public (boolean) to visibility (char) in AthleteInformation model
- Added modification_time to AthleteInformation model
- Added no_auto_update option to Athlete model
- Added sport_id and historical status to Organizations model

## 0.1.0 - 2020-02-17
Initial public version