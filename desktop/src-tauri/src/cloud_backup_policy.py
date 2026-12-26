"""Fail-closed checks for a cloud backup destination.

This module only evaluates already obtained API responses. It does not create
repositories or transfer files. Callers must re-fetch the data immediately before
each mutation, and must never treat a failed lookup as proof of nonexistence.
"""

MARKER_SCHEMA = 'devstation-cloud-backup-v1'


def assess_destination(repository, marker, expected_id, *, write=False):
    """Return a stable reason, or 'ready' for a verified destination.

    expected_id is the numeric GitHub repository ID remembered when the user
    selected or created the destination. Comparing only its name is insufficient:
    names may be reused after deletion or transferred between owners.
    """
    if not isinstance(repository, dict) or type(expected_id) is not int or expected_id <= 0:
        return 'unverified'
    if type(repository.get('id')) is not int or repository['id'] != expected_id:
        return 'identity_changed'
    if repository.get('private') is not True:
        return 'not_private'
    if repository.get('archived') is not False or repository.get('disabled') is not False:
        return 'unavailable'
    permissions = repository.get('permissions')
    if not isinstance(permissions, dict) or permissions.get('pull') is not True:
        return 'read_not_confirmed'
    if write and permissions.get('push') is not True:
        return 'write_not_confirmed'
    if not isinstance(marker, dict) or marker.get('schema') != MARKER_SCHEMA:
        return 'marker_unverified'
    if type(marker.get('repository_id')) is not int or marker['repository_id'] != expected_id:
        return 'marker_unverified'
    return 'ready'


def assess_lookup(status):
    """Classify HTTP status without asserting that an inaccessible repo is absent."""
    if status == 200:
        return 'found'
    if status == 401:
        return 'authentication_required'
    if status == 403:
        return 'forbidden_or_limited'
    if status == 404:
        return 'missing_or_inaccessible'
    return 'lookup_failed'
