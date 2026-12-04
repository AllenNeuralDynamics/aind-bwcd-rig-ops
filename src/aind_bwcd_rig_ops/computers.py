"""Rig computer identity, resolved from the MPE computer registry.

A rig's hostname is infrastructure: it changes when a machine is swapped, and
nothing on the rig should hold a stale copy of it. The registry at
:data:`REGISTRY_URL` is the authority, so this module stores only the logical
computer id (``ND_Ephys.2-Ephys``) and looks the hostname up at runtime.
"""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

REGISTRY_URL = "http://mpe-computers/v2.0"
"""Authority mapping logical computer ids to hostnames."""

DEFAULT_TIMEOUT_SECONDS = 5.0


class RegistryUnavailable(RuntimeError):
    """The computer registry could not be read."""


@dataclass(frozen=True)
class ComputerIdentity:
    """One rig computer, as the registry describes it."""

    computer_id: str
    hostname: str


def fetch_registry(url: str = REGISTRY_URL, *, timeout: float = DEFAULT_TIMEOUT_SECONDS) -> dict[str, Any]:
    """Read the computer registry, raising :class:`RegistryUnavailable` on any failure."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            document = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise RegistryUnavailable(f"could not read the computer registry at {url}: {exc}") from exc

    if not isinstance(document, dict):
        raise RegistryUnavailable(f"the computer registry at {url} is not a JSON object")
    return document


def local_hostname() -> str:
    """Return this machine's hostname without its domain."""
    return socket.gethostname().split(".", 1)[0]


def identify(
    hostname: str | None = None,
    *,
    registry: dict[str, Any] | None = None,
) -> ComputerIdentity:
    """Resolve a hostname to its logical computer id.

    Pass *registry* to avoid the network call; otherwise it is fetched.
    """
    hostname = (hostname or local_hostname()).split(".", 1)[0]
    registry = fetch_registry() if registry is None else registry

    for computer_id, entry in _computers(registry).items():
        known = entry.get("hostname") if isinstance(entry, dict) else None
        if isinstance(known, str) and known.split(".", 1)[0].casefold() == hostname.casefold():
            return ComputerIdentity(computer_id=computer_id, hostname=hostname)

    raise LookupError(f"hostname {hostname!r} is not in the computer registry")


def hostname_for(computer_id: str, *, registry: dict[str, Any] | None = None) -> str:
    """Return the hostname the registry holds for one logical computer id."""
    registry = fetch_registry() if registry is None else registry
    entry = _computers(registry).get(computer_id)
    known = entry.get("hostname") if isinstance(entry, dict) else None
    if not isinstance(known, str) or not known:
        raise LookupError(f"computer id {computer_id!r} has no hostname in the registry")
    return known


def _computers(registry: dict[str, Any]) -> dict[str, Any]:
    comp_ids = registry.get("comp_ids")
    if not isinstance(comp_ids, dict):
        raise RegistryUnavailable("registry response has no 'comp_ids' mapping")
    return comp_ids
