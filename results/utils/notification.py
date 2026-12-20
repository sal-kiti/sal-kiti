"""Send email notifications."""

import logging
from smtplib import SMTPException

from django.conf import settings
from django.core.mail import send_mail
from django.core.mail.message import BadHeaderError
from django.template.loader import render_to_string

from results.models.competitions import Competition
from results.models.events import Event

logger = logging.getLogger(__name__)


def send_notification(addresses: list[str], subject: str, message: str) -> None:
    """Send email notification."""
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, addresses)
    except SMTPException:
        logger.error("SMTP error when sending notification.")
    except BadHeaderError:
        logger.error("Notification email contained invalid headers.")


def event_creation_notification(event: Event | None) -> None:
    """Send notification when event is created."""
    addresses = getattr(settings, "EVENT_CREATION_NOTIFICATION_ADDRESSES", [])
    if addresses and event:
        creator = event.organization.abbreviation if event.organization else ""
        subject = render_to_string("notification/event_creation_subject.html", {"creator": creator})
        message = render_to_string("notification/event_creation_message.html", {"event": event})
        send_notification(addresses, subject, message)


def competition_creation_notification(competition: Competition) -> None:
    """Send notification when competition is created."""
    default_addresses = getattr(settings, "COMPETITION_CREATION_NOTIFICATION_ADDRESSES", [])
    manager_addresses: list[str] = []
    notify_sport_managers = getattr(settings, "COMPETITION_CREATION_NOTIFY_SPORT_MANAGERS", False)
    if notify_sport_managers:
        sport = competition.type.sport
        manager_group = sport.manager if sport else None
        if manager_group:
            managers = manager_group.user_set.exclude(email="")
            for user in managers:
                if user.email not in manager_addresses:
                    manager_addresses.append(user.email)
    if_event_unapproved = getattr(settings, "COMPETITION_CREATION_NOTIFICATION_IF_EVENT_UNAPPROVED", False)
    if not competition.event or if_event_unapproved or competition.event.approved:
        addresses = list(set(default_addresses + manager_addresses))
    elif (
        not Competition.objects.filter(event=competition.event, type=competition.type)
        .exclude(pk=competition.pk)
        .exists()
    ):
        addresses = manager_addresses
    else:
        addresses = []
    if addresses:
        creator = competition.organization.abbreviation if competition.organization else ""
        subject = render_to_string("notification/competition_creation_subject.html", {"creator": creator})
        message = render_to_string("notification/competition_creation_message.html", {"competition": competition})
        send_notification(addresses, subject, message)
