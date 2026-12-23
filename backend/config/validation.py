from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured
from django.http.request import split_domain_port


def validate_production(secret: str, internal: str, hosts: list[str], origins: list[str]) -> None:
    if (
        secret == internal
        or len(secret.strip()) < 50
        or len(internal.strip()) < 32
        or any(
            key.strip().startswith(("dev-", "django-insecure-")) or len(set(key.strip())) < 5
            for key in (secret, internal)
        )
    ):
        raise ImproperlyConfigured("Set distinct production SECRET_KEY and INTERNAL_SECRET values.")

    if not hosts or any(not _valid_host(host) for host in hosts):
        raise ImproperlyConfigured("Set ALLOWED_HOSTS to explicit hostnames without wildcards.")
    if any(not _valid_origin(origin) for origin in origins):
        raise ImproperlyConfigured("CSRF_TRUSTED_ORIGINS requires explicit HTTPS origins.")


def _valid_host(value: str) -> bool:
    domain, port = split_domain_port(value)
    return bool(domain) and not port and not domain.startswith(".") and ".." not in domain


def _valid_origin(value: str) -> bool:
    try:
        origin = urlsplit(value)
        return (
            origin.scheme == "https"
            and bool(origin.hostname)
            and _valid_host(origin.hostname or "")
            and origin.port != 0
            and origin.username is None
            and not (origin.path or origin.query or origin.fragment)
            and not origin.netloc.endswith(":")
        )
    except ValueError:
        return False
