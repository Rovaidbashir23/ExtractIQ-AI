import unittest
from pathlib import Path
from engine import parse,validate
class Tests(unittest.TestCase):
    def test_invoice(self):
        d=parse(Path('samples/invoice.txt').read_text()); self.assertEqual(d['total'],'1650.00'); self.assertEqual(d['invoice_id'],'INV-0042'); self.assertEqual(validate(d),[])
    def test_mismatch(self):
        d=parse(Path('samples/invoice.txt').read_text()); d['total']='10'; self.assertTrue(validate(d))
if __name__=='__main__':unittest.main()
