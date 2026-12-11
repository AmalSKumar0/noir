"""Resolve an authenticated provider subject without merging accounts by email."""

from uuid import uuid4

from django.db import transaction
from apps.accounts.models import SocialAuth, User


class IdentityUnavailable(ValueError):
    pass


@transaction.atomic
def provider_user(provider, subject, email, username, first_name="", last_name=""):
    if not subject or not email:
        raise IdentityUnavailable()
    identities = list(SocialAuth.objects.select_related("user").filter(
        provider=provider, provider_id=str(subject)
    )[:2])
    if identities:
        if len(identities) != 1 or not identities[0].user.is_active:
            raise IdentityUnavailable()
        return identities[0].user
    if User.objects.filter(email__iexact=email).exists():
        raise IdentityUnavailable()
    username = username[:150]
    if User.objects.filter(username=username).exists():
        username = f"{username[:117]}_{uuid4().hex}"
    user = User.objects.create_user(username=username, email=email, first_name=first_name, last_name=last_name)
    SocialAuth.objects.create(user=user, provider=provider, provider_id=str(subject))
    return user
