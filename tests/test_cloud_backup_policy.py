"""Safety boundary for destination validation, with synthetic API responses."""
import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location(
    'cloud_backup_policy', Path(__file__).resolve().parents[1] /
    'desktop/src-tauri/src/cloud_backup_policy.py')
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


class CloudDestinationPolicy(unittest.TestCase):
    def setUp(self):
        self.repo = {'id': 123, 'private': True, 'archived': False,
                     'disabled': False, 'permissions': {'pull': True, 'push': True}}
        self.marker = {'schema': policy.MARKER_SCHEMA, 'repository_id': 123}

    def check(self, *, write=False):
        return policy.assess_destination(self.repo, self.marker, 123, write=write)

    def test_read_and_write_require_identified_private_destination(self):
        self.assertEqual(self.check(), 'ready')
        self.assertEqual(self.check(write=True), 'ready')
        self.repo['private'] = False
        self.assertEqual(self.check(write=True), 'not_private')

    def test_identity_is_stable_and_strictly_numeric(self):
        for value in (456, '123', True, None):
            self.repo['id'] = value
            self.assertEqual(self.check(), 'identity_changed')
        self.assertEqual(policy.assess_destination(self.repo, self.marker, True), 'unverified')

    def test_marker_must_identify_same_repository_and_format(self):
        for marker in (None, {}, {'schema': policy.MARKER_SCHEMA, 'repository_id': 456},
                       {'schema': 'other', 'repository_id': 123}):
            self.marker = marker
            self.assertEqual(self.check(), 'marker_unverified')

    def test_missing_fields_fail_closed(self):
        for field, reason in (('private', 'not_private'), ('archived', 'unavailable'),
                              ('disabled', 'unavailable'), ('permissions', 'read_not_confirmed')):
            repo = self.repo.copy()
            del repo[field]
            self.assertEqual(policy.assess_destination(repo, self.marker, 123, write=True), reason)

    def test_read_and_write_permissions_are_distinct(self):
        self.repo['permissions']['push'] = False
        self.assertEqual(self.check(), 'ready')
        self.assertEqual(self.check(write=True), 'write_not_confirmed')
        self.repo['permissions']['pull'] = False
        self.assertEqual(self.check(), 'read_not_confirmed')

    def test_lookup_failure_does_not_prove_absence(self):
        self.assertEqual(policy.assess_lookup(404), 'missing_or_inaccessible')
        self.assertEqual(policy.assess_lookup(403), 'forbidden_or_limited')
        self.assertEqual(policy.assess_lookup(401), 'authentication_required')
        self.assertEqual(policy.assess_lookup(500), 'lookup_failed')


if __name__ == '__main__':
    unittest.main()
