import unittest
from unittest.mock import Mock
from tools.check_oracle_studies import probe


class StudyProbe(unittest.TestCase):
    def test_reconnect_only_reads_persisted_results(self):
        app = Mock()
        app.run.return_value = ' DS_PASS\n'
        probe(app, True)
        self.assertIn('create or replace trigger', app.run.call_args.kwargs['data'])
        probe(app)
        sql = app.run.call_args.kwargs['data']
        self.assertNotIn('create ', sql)
        self.assertIn('employees)=107', sql)
        self.assertIn('n=42', sql)

    def test_sqlplus_errors_or_missing_marker_fail(self):
        app = Mock()
        for result in ('', 'DS_PASS\nSP2-001', 'ORA-00942', 'PLS-001 DS_PASS'):
            app.run.return_value = result
            with self.assertRaises(RuntimeError):
                probe(app)
