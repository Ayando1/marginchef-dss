import io
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from database import init_db
from services import stock_management as stock


class StockManagementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = str(Path(self.temp.name) / 'stock.db')
        self.patch = patch.object(stock, 'DB_PATH', self.path)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        with patch.object(init_db, 'DB_DIR', self.temp.name), patch.object(init_db, 'DB_PATH', self.path):
            with redirect_stdout(io.StringIO()):
                init_db.init_database()

    def test_new_ingredient_delivery_and_duplicate_rollback(self):
        today = date.today()
        stock.add_delivery(None, 500, 2.5, today, today, ('Paradicsom', 'Zöldség', 'g', False))
        item = next(r for r in stock.list_stock() if r['nev'] == 'Paradicsom')
        self.assertEqual(item['aktualis_mennyiseg'], 500)
        with self.assertRaises(ValueError):
            stock.add_delivery(None, 500, 2.5, today, today, ('paradicsom', 'Zöldség', 'g', False))
        self.assertEqual(len(stock.list_stock()), 13)

    def test_invalid_delivery_does_not_create_ingredient(self):
        with self.assertRaises(ValueError):
            stock.add_delivery(None, 10, 1, date.today(), date.today() - timedelta(days=1), ('Invalid', 'Test', 'g', False))
        self.assertEqual(len(stock.list_ingredients()), 11)

    def test_quantity_and_stale_edit_protection(self):
        batch = stock.list_stock()[0]
        stock.update_quantity(batch['id'], 100, batch['aktualis_mennyiseg'])
        with self.assertRaises(ValueError):
            stock.update_quantity(batch['id'], 200, batch['aktualis_mennyiseg'])
        with self.assertRaises(ValueError):
            stock.remove_batch(batch['id'], batch['aktualis_mennyiseg'])
        with self.assertRaises(ValueError):
            stock.update_quantity(batch['id'], float('nan'), 100)

    def test_remove_unused_batch(self):
        batch = stock.list_stock()[0]
        self.assertFalse(stock.remove_batch(batch['id'], batch['aktualis_mennyiseg']))
        self.assertNotIn(batch['id'], [r['id'] for r in stock.list_stock()])

    def test_remove_used_batch_keeps_recipe_history(self):
        batch = stock.list_stock()[0]
        with closing(sqlite3.connect(self.path)) as conn, conn:
            recipe = conn.execute('''INSERT INTO mentett_receptek
                (etel_neve,kategoria,adagok_szama,elkeszitesi_ido_perc,adagonkenti_onkoltseg,
                javasolt_eladasi_ar,cel_haszonkulcs_pct,letrehozva)
                VALUES ('Teszt','Teszt',4,20,100,400,75,'2026-10-27 10:00:00')''').lastrowid
            conn.execute('''INSERT INTO recept_hozzavalok
                (recept_id,tetel_id,felhasznalt_menny,tetel_onkoltseg) VALUES (?,?,10,20)''', (recipe, batch['id']))
        self.assertTrue(stock.remove_batch(batch['id'], batch['aktualis_mennyiseg']))
        self.assertEqual(next(r for r in stock.list_stock() if r['id'] == batch['id'])['aktualis_mennyiseg'], 0)
        with closing(sqlite3.connect(self.path)) as conn:
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM recept_hozzavalok').fetchone()[0], 1)
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])


if __name__ == '__main__':
    unittest.main()
