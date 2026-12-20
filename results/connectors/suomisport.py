"""Import athletes, licences and merits from the Suomisport API."""

import datetime
import logging
from sys import stdout
from typing import Any, NotRequired, TypedDict

from dateutil.parser import isoparse
from django.conf import settings
from oauthlib.oauth2 import BackendApplicationClient
from requests.auth import HTTPBasicAuth
from requests_oauthlib import OAuth2Session

from results.models.athletes import Athlete, AthleteInformation
from results.models.organizations import Organization
from results.models.sports import Sport

logger = logging.getLogger(__name__)


# The Suomisport API payloads, as far as this connector reads them. Ids are integers.


class SuomisportSport(TypedDict):
    id: int
    name: str


class LicenceType(TypedDict):
    id: int
    type: NotRequired[str]
    usageStartTime: str
    usageEndTime: str
    licencePeriodId: int


class LicenceUser(TypedDict):
    sportId: int
    nickname: NotRequired[str]
    firstName: str
    lastName: str
    gender: str
    birthDate: str


class Licence(TypedDict):
    id: int
    name: str
    licenceOrganizationSportId: int
    usagePeriodStart: str
    usagePeriodEnd: str
    modificationTime: str
    user: LicenceUser


class SuomisportOrganization(TypedDict):
    sportId: int
    name: str
    shortName: NotRequired[str | None]


class MeritGroup(TypedDict):
    id: int
    name: str
    isSportBound: NotRequired[bool]
    sportId: NotRequired[int]


class Merit(TypedDict):
    id: int


class GrantedMeritInfo(TypedDict):
    id: int
    meritName: str
    grantingDate: str
    validUntilDate: str


class GrantedMerit(TypedDict):
    id: int
    grantedMerit: GrantedMeritInfo
    nickname: NotRequired[str]
    firstName: str
    lastName: str


class UserInfo(TypedDict):
    sportId: NotRequired[int]


class Suomisport:
    """
    Connector for updating athlete and licence information from Suomisport
    API description: https://info.suomisport.fi/wp-content/uploads/2020/01/suomisport-API.html
    """

    def __init__(self) -> None:
        """Connect to the API with the ``SUOMISPORT`` settings.

        :raises KeyError: if a required setting is missing.
        """
        client_id: str = settings.SUOMISPORT["CLIENT_ID"]
        client_secret: str = settings.SUOMISPORT["CLIENT_SECRET"]
        self.token_url: str = settings.SUOMISPORT["TOKEN_URL"]
        self.base_url: str = settings.SUOMISPORT["BASE_URL"]
        self.organization_id: str = settings.SUOMISPORT["ORGANIZATION_ID"]
        self.licence_types: list[str] = settings.SUOMISPORT["LICENCE_TYPES"]
        self.fetch_size: int = settings.SUOMISPORT.get("FETCH_SIZE", 1000)
        auth = HTTPBasicAuth(client_id, client_secret)
        client = BackendApplicationClient(client_id=client_id)
        self.oauth = OAuth2Session(client=client)
        self.token = self.oauth.fetch_token(token_url=self.token_url, auth=auth)

    # Returns list[Any]: the JSON content, which each caller types with one of the TypedDicts above.
    def _fetch_from_api(self, path: str, ts: datetime.datetime | None = None) -> list[Any]:
        """Fetch a list from the API, in several requests if it doesn't fit in ``FETCH_SIZE``.

        :param path: path to the resource, e.g. ``"licence/"``.
        :param ts: fetch only items updated since this time.
        """
        content: list[Any] = []
        page = 0
        while True:
            url = self.base_url + path + "?page=" + str(page) + "&size=" + str(self.fetch_size)
            if ts:
                url += "&ts=" + ts.isoformat(timespec="milliseconds").replace("+00:00", "Z")
            result = self.oauth.get(url).json()
            if not result or "content" not in result:
                break
            content += result["content"]
            if (
                "pageable" not in result
                or result["pageable"]["total"] < result["pageable"]["size"]
                or (page > 0 and result["pageable"]["total"] < result["pageable"]["size"] * (page + 1))
            ):
                break
            page += 1
        return content

    def get_licence_types(self, date: datetime.date | None = None) -> list[LicenceType]:
        """Return the licence types, only those in use on ``date`` if it is given."""
        url = "licence/" + self.organization_id
        licence_types: list[LicenceType] = self._fetch_from_api(url)
        result = []
        for licence_type in licence_types:
            start = datetime.datetime.strptime(licence_type["usageStartTime"], "%Y-%m-%d").date()
            end = datetime.datetime.strptime(licence_type["usageEndTime"], "%Y-%m-%d").date()
            if date is None or start <= date <= end:
                result.append(licence_type)
        return result

    def get_sports(self) -> list[SuomisportSport]:
        """Return the organization's sports."""
        url = "sport/" + self.organization_id
        sports: list[SuomisportSport] = self._fetch_from_api(url)
        return sports

    def get_merit_groups(self) -> list[MeritGroup]:
        """Return the organization's merit groups."""
        url = "merit-group/" + self.organization_id
        merit_groups: list[MeritGroup] = self._fetch_from_api(url)
        return merit_groups

    def get_merits(self, merit_group_id: int) -> list[Merit]:
        """Return the merits of a merit group."""
        url = "merit/" + str(merit_group_id)
        merits: list[Merit] = self._fetch_from_api(url)
        return merits

    def get_granted_merits(self, merit_id: int) -> list[GrantedMerit]:
        """Return the users' grants of a merit."""
        url = "granted-merit/" + str(merit_id)
        merits: list[GrantedMerit] = self._fetch_from_api(url)
        return merits

    def get_user_info(self, user_id: int) -> UserInfo:
        """Return the user's information."""
        url = "user-info/" + str(user_id)
        user: UserInfo = self.oauth.get(self.base_url + url).json()
        return user

    def get_licences(
        self, licence_period_id: int, licence_type_id: int, ts: datetime.datetime | None = None
    ) -> list[Licence]:
        """Return the licences of a licence type and period.

        :param ts: fetch only licences updated since this time.
        """
        url = "user-licence/" + self.organization_id + "/" + str(licence_period_id) + "/" + str(licence_type_id)
        licences: list[Licence] = self._fetch_from_api(url, ts)
        return licences

    @staticmethod
    def _parse_gender(gender: str) -> str:
        """Return the Kiti gender code (``W``, ``M``, ``O`` or ``U``) for a Suomisport gender."""
        if gender == "Female":
            return "W"
        if gender == "Male":
            return "M"
        if gender == "Both":
            return "O"
        else:
            return "U"

    @staticmethod
    def _capitalize_name(name: str) -> str:
        """Capitalize each part of a hyphenated name."""
        parts = name.split("-")
        for index, part in enumerate(parts):
            parts[index] = part.strip().capitalize()
        return "-".join(parts)

    def _update_athletes(
        self, licences: list[Licence], print_to_stdout: bool = False, only_year: bool = False
    ) -> None:
        """Create or update the athletes and their licences from Suomisport licences.

        :param only_year: set the athlete's date of birth to 1 January of the birth year.
        """
        for licence in licences:
            try:
                organization = Organization.objects.get(sport_id=str(licence["licenceOrganizationSportId"]))
            except Organization.DoesNotExist:
                logger.warning("Could not find organization with ID: %s", str(licence["licenceOrganizationSportId"]))
                if print_to_stdout:
                    stdout.write(f"Could not find organization with ID: {licence['licenceOrganizationSportId']}\n")
                continue
            licence_start_date = datetime.datetime.strptime(licence["usagePeriodStart"], "%Y-%m-%d").date()
            licence_end_date = datetime.datetime.strptime(licence["usagePeriodEnd"], "%Y-%m-%d").date()
            if licence_start_date > datetime.date.today() or licence_end_date < datetime.date.today():
                continue
            licence_id = licence["id"]
            licence_name = licence["name"]
            modification_time = isoparse(licence["modificationTime"])
            user = licence["user"]
            sport_id = str(user["sportId"])
            first_name = self._capitalize_name(user["nickname"]) if "nickname" in user else None
            if not first_name:
                first_name = self._capitalize_name(user["firstName"].split(" ")[0])
            last_name = self._capitalize_name(user["lastName"])
            gender = self._parse_gender(user["gender"])
            date_of_birth = datetime.datetime.strptime(user["birthDate"], "%Y-%m-%d").date()
            if only_year:
                date_of_birth = date_of_birth.replace(month=1, day=1)
            try:
                athlete = Athlete.objects.get(sport_id=sport_id)
                modified = False
                if athlete.first_name != first_name:
                    athlete.first_name = first_name
                    modified = True
                if athlete.last_name != last_name:
                    athlete.last_name = last_name
                    modified = True
                if athlete.gender != gender:
                    athlete.gender = gender
                    modified = True
                if athlete.date_of_birth != date_of_birth:
                    athlete.date_of_birth = date_of_birth
                    modified = True
                if not athlete.organization or athlete.organization != organization:
                    athlete.organization = organization
                    modified = True
                if modified:
                    if not athlete.no_auto_update:
                        athlete.save()
                        logger.info("Updated athlete information from Suomisport: %s", sport_id)
                        if print_to_stdout:
                            stdout.write(f"Modified athlete: {sport_id}\n")
                    else:
                        if print_to_stdout:
                            stdout.write(f"Athlete update prevented by no_auto_update: {sport_id}\n")
            except Athlete.DoesNotExist:
                athlete = Athlete.objects.create(
                    sport_id=sport_id,
                    first_name=first_name,
                    last_name=last_name,
                    date_of_birth=date_of_birth,
                    gender=gender,
                    organization=organization,
                )
                logger.info("Created new athlete from Suomisport: %s", sport_id)
                if print_to_stdout:
                    stdout.write(f"Created athlete: {sport_id}\n")
            AthleteInformation.objects.update_or_create(
                athlete=athlete,
                type="licence",
                value=licence_name,
                suomisport_id=licence_id,
                defaults={
                    "value": licence_name,
                    "date_start": licence_start_date,
                    "date_end": licence_end_date,
                    "visibility": "A",
                    "modification_time": modification_time,
                },
            )

    def update_licences(
        self, update_only_latest: bool = True, print_to_stdout: bool = False, only_year: bool = False
    ) -> None:
        """Fetch the licences and update the athletes.

        :param update_only_latest: fetch only licences changed since the latest stored modification time.
        :param only_year: set the athlete's date of birth to 1 January of the birth year.
        """
        if update_only_latest:
            try:
                latest_modification = (
                    AthleteInformation.objects.filter(type="licence", modification_time__isnull=False)
                    .latest("modification_time")
                    .modification_time
                )
            except AthleteInformation.DoesNotExist:
                latest_modification = None
        else:
            latest_modification = None
        licence_types = self.get_licence_types(datetime.date.today())
        for licence_type in licence_types:
            if "type" in licence_type:
                if licence_type["type"] in self.licence_types:
                    licences = self.get_licences(
                        licence_type["licencePeriodId"], licence_type["id"], ts=latest_modification
                    )
                    self._update_athletes(licences=licences, print_to_stdout=print_to_stdout, only_year=only_year)
            else:
                if print_to_stdout:
                    stdout.write(f"WARNING: Licence type does not include type attribute: {licence_type}\n")

    def get_organizations(self, print_to_stdout: bool = False) -> None:
        """Fetch the organizations and report which ones match a Kiti organization.

        :param print_to_stdout: print a ``FOUND`` or ``NOT FOUND`` line for each organization.
        """
        url = "organization/" + self.organization_id + "/list"
        organizations: list[SuomisportOrganization] = self._fetch_from_api(url)
        for item in organizations:
            sport_id = item["sportId"]
            name = item["name"]
            if "shortName" in item and item["shortName"]:
                abbreviation = item["shortName"]
            else:
                abbreviation = None
            organization = Organization.objects.none()
            if abbreviation:
                organization = Organization.objects.filter(abbreviation__iexact=abbreviation)
            if organization.count() != 1:
                organization = Organization.objects.filter(name__iexact=name)
            if print_to_stdout:
                if organization.count() == 1:
                    stdout.write(f"FOUND;{organization[0].abbreviation};{sport_id};{name}\n")
                else:
                    stdout.write(f"NOT FOUND;{sport_id};{name};{abbreviation}\n")

    def update_merit_user(
        self, sport_id: int, granted_merit: GrantedMerit, sport: Sport | None = None, print_to_stdout: bool = True
    ) -> None:
        """Store a granted merit for the athlete, creating the athlete if needed. Skip expired merits."""
        merit_info = granted_merit.get("grantedMerit")
        merit_name = merit_info.get("meritName")
        merit_id = merit_info.get("id")
        merit_start_date = datetime.datetime.strptime(merit_info["grantingDate"], "%Y-%m-%d").date()
        merit_end_date = datetime.datetime.strptime(merit_info["validUntilDate"], "%Y-%m-%d").date()
        if merit_end_date < datetime.date.today():
            return
        try:
            athlete = Athlete.objects.get(sport_id=sport_id)
        except Athlete.DoesNotExist:
            first_name = self._capitalize_name(granted_merit["nickname"]) if "nickname" in granted_merit else None
            if not first_name:
                first_name = self._capitalize_name(granted_merit["firstName"].split(" ")[0])
            last_name = self._capitalize_name(granted_merit["lastName"].split(" ")[0])
            athlete = Athlete.objects.create(sport_id=sport_id, first_name=first_name, last_name=last_name, gender="U")
            logger.info("Created new athlete from Suomisport: %s", sport_id)
            if print_to_stdout:
                stdout.write(f"Created athlete: {sport_id}\n")
        AthleteInformation.objects.update_or_create(
            athlete=athlete,
            sport=sport,
            type="merit",
            suomisport_id=merit_id,
            defaults={
                "value": merit_name,
                "date_start": merit_start_date,
                "date_end": merit_end_date,
                "visibility": "A",
                "modification_time": None,
            },
        )

    def update_merit(self, merit: Merit, sport: Sport | None = None, print_to_stdout: bool = False) -> None:
        """Store the merit for every user it has been granted to."""
        granted_merits = self.get_granted_merits(merit.get("id"))
        for granted_merit in granted_merits:
            user = self.get_user_info(granted_merit.get("id"))
            sport_id = user.get("sportId")
            if sport_id:
                self.update_merit_user(
                    sport_id=sport_id,
                    granted_merit=granted_merit,
                    sport=sport,
                    print_to_stdout=print_to_stdout,
                )

    def update_judge_merits(self, print_to_stdout: bool = False) -> None:
        """Update the merits in the merit groups named in ``SUOMISPORT_JUDGE_MERITS``."""
        merit_groups = self.get_merit_groups()
        judge_merit_names = settings.SUOMISPORT_JUDGE_MERITS
        for group in merit_groups:
            update_merit_group = False
            for judge_merit_name in judge_merit_names:
                if judge_merit_name in group.get("name").lower():
                    update_merit_group = True
            if update_merit_group:
                sport = None
                if group.get("isSportBound"):
                    try:
                        sport = Sport.objects.get(suomisport_id=group.get("sportId"))
                    except Sport.DoesNotExist:
                        if print_to_stdout:
                            stdout.write(f"Sport not found with Suomisport ID: {group.get('sportId')}\n")
                        continue
                merits = self.get_merits(group.get("id"))
                for merit in merits:
                    self.update_merit(merit, sport=sport, print_to_stdout=print_to_stdout)
