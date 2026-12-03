import hashlib
import io
import unittest
import zipfile
from pathlib import Path
from generate import generate

TEMPLATE = Path(__file__).with_name('template.sdocx')

@unittest.skipUnless(TEMPLATE.exists(), 'Provide a compatible template.sdocx')
class ChecklistTests(unittest.TestCase):
    def test_archive(self):
        for items in [['Milk'], ['Apples','Äpfel','Bread'], ['Item '+str(i) for i in range(40)]]:
            with self.subTest(items=len(items)):
                result = generate(TEMPLATE, 'Shopping list', items)
                with zipfile.ZipFile(io.BytesIO(result)) as z:
                    self.assertIsNone(z.testzip())
                    note=z.read('note.note')
                    self.assertEqual(note[-32:], hashlib.sha256(note[:-32]).digest())
                    self.assertEqual(note[-32:], z.read('pageIdInfo.dat')[:32])
                    self.assertIn(('\n'.join(items)+'\n').encode('utf-16le'),note)
                self.assertTrue(result.endswith(b'Document for S-Pen SDK'))
    def test_empty(self):
        with self.assertRaises(ValueError):
            generate(TEMPLATE, 'Shopping list', [])

if __name__ == '__main__': unittest.main()
