"""Upload submission, deliberately not performed here.

This package stops once a recording, and any metadata files that came with it,
are in their session folder on the share. Submission to the cloud is the transfer service's job, driven by its
own job-type presets, so a rig-side submitter would duplicate that policy and
put its failures in front of an operator mid-session.
"""

from __future__ import annotations


def submit_upload() -> None:
    """Raise: submission belongs to the transfer service, not to a rig."""
    raise NotImplementedError("Upload submission is handled by the transfer service, not by rig ops.")
