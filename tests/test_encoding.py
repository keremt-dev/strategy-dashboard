"""Specs and settings are read as UTF-8 whatever the system code page is (Windows defaults to cp1252)."""
import re
import tempfile
import unittest
from pathlib import Path

from sdc.__main__ import _load

ROOT = Path(__file__).parent.parent


class Encoding(unittest.TestCase):
    def test_spec_with_non_ascii_names(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'spec.json'
            f.write_bytes('{"name": "Bakım Bölgesi – Işıklı"}'.encode('utf-8'))
            self.assertEqual(_load(f)['name'], 'Bakım Bölgesi – Işıklı')

    def test_every_text_read_names_its_encoding(self):
        bad = [f'{p.relative_to(ROOT)}:{i}' for d in ('sdc', 'spike', 'tests') for p in (ROOT / d).glob('*.py')
               for i, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1)
               if re.search(r'(read|write)_text\((?!.*encoding=)', line) and 're.search' not in line]
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()
