import unittest
import tempfile
import sqlite3
from contextlib import closing
from pathlib import Path
from pipeline import build, ROOT, cents


class TestWarehouse(unittest.TestCase):
    def test_money(self):
        self.assertEqual(cents('19.99'),1999)
        with self.assertRaises(ValueError):
            cents('19.999')

    def test_olist(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            for _ in range(2):
                build(ROOT/'data',out)
                with closing(sqlite3.connect(out/'retail.sqlite')) as db:
                    totals = db.execute('SELECT sum(orders),sum(delivered),sum(delivered-measured) FROM mart_monthly').fetchone()
                    self.assertEqual(totals,(99441,96478,8))
                    self.assertEqual(db.execute('SELECT count(*) FROM fact_order_items').fetchone()[0],112650)
                    with self.assertRaises(sqlite3.IntegrityError):
                        db.execute('INSERT INTO fact_order_items SELECT * FROM fact_order_items LIMIT 1')
                current = (out/'dashboard.html').read_bytes()
                if _:
                    self.assertEqual(current,previous)
                previous = current
