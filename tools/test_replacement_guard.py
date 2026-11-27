"""Self-contained regression tests; run: python -m unittest discover -s tools"""
import json
import tempfile
import unittest
from pathlib import Path

from replacement_guard import inspect, resolved_member


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        (self.repo / 'src').mkdir()
        self.ledger_file = self.repo / 'ledger.json'

    def tearDown(self):
        self.tmp.cleanup()

    def ledger(self, entry):
        self.ledger_file.write_text(json.dumps({'replacements': [entry]}))

    def test_flags_old_file_still_present(self):
        (self.repo / 'src/old.ts').write_text('export const a = 1;')
        (self.repo / 'src/new.ts').write_text('export const b = 1;')
        self.ledger({'action': 'replace', 'old': 'src/old.ts', 'new': 'src/new.ts'})
        errors, _ = inspect(self.repo, self.ledger_file)
        self.assertTrue(any('still exists' in e for e in errors))

    def test_flags_stale_reference_after_deletion(self):
        (self.repo / 'src/new.ts').write_text("import { f } from './oldService';")
        self.ledger({'action': 'replace', 'old': 'src/oldService.ts', 'new': 'src/new.ts', 'reference_markers': ['oldService']})
        errors, _ = inspect(self.repo, self.ledger_file)
        self.assertTrue(any('stale marker' in e for e in errors))

    def test_clean_replacement_passes(self):
        (self.repo / 'src/new.rs').write_text('pub fn f() {}')
        self.ledger({'action': 'replace', 'old': 'src/old.rs', 'new': 'src/new.rs', 'reference_markers': ['old_impl']})
        errors, _ = inspect(self.repo, self.ledger_file)
        self.assertEqual(errors, [])

    def test_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            resolved_member(self.repo, '../elsewhere')

    def test_no_delete_on_error(self):
        old = self.repo / 'src/old.ts'
        old.write_text('keep me')
        (self.repo / 'src/new.ts').write_text('replace me')
        self.ledger({'action': 'replace', 'old': 'src/old.ts', 'new': 'src/new.ts'})
        inspect(self.repo, self.ledger_file)
        self.assertTrue(old.exists())


if __name__ == '__main__':
    unittest.main()
