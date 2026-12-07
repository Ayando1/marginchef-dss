"""Készletkezelés a séf felületéhez, ellenőrzött adatbázis-műveletekkel."""
import math
import sqlite3
from contextlib import closing, contextmanager
from datetime import date

from services.inventory_service import DB_PATH


@contextmanager
def connection():
    with closing(sqlite3.connect(DB_PATH, timeout=30)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        with conn:
            yield conn


def list_stock():
    with connection() as conn:
        return [dict(row) for row in conn.execute('''
            SELECT t.*, a.nev, a.kategoria, a.mertekegyseg, a.tartos_kamrakeslet
            FROM alapanyag_tetelek t JOIN alapanyag_torzs a ON a.id=t.alapanyag_id
            ORDER BY t.lejarati_datum, a.nev, t.id
        ''')]


def list_ingredients():
    with connection() as conn:
        return [dict(row) for row in conn.execute('SELECT * FROM alapanyag_torzs ORDER BY nev')]


def _number(value, label, positive=False):
    if not math.isfinite(value) or value < 0 or (positive and value == 0):
        raise ValueError(f"{label}: adj meg érvényes {'pozitív' if positive else 'nem negatív'} számot.")


def add_delivery(ingredient_id, quantity, unit_price, delivered, expires, new_ingredient=None):
    _number(quantity, 'Mennyiség', positive=True)
    _number(unit_price, 'Egységár')
    delivered, expires = date.fromisoformat(str(delivered)), date.fromisoformat(str(expires))
    if expires < delivered:
        raise ValueError('A lejárat nem lehet korábbi a beszállításnál.')
    with connection() as conn:
        if new_ingredient is not None:
            name, category, unit, staple = new_ingredient
            name, category = name.strip(), category.strip()
            if not name or not category or unit not in ('g', 'ml', 'db'):
                raise ValueError('Add meg az alapanyag nevét, kategóriáját és mértékegységét.')
            if any(row[0].casefold() == name.casefold() for row in conn.execute('SELECT nev FROM alapanyag_torzs')):
                raise ValueError('Ez az alapanyag már létezik. Válaszd ki a listából!')
            ingredient_id = conn.execute('''INSERT INTO alapanyag_torzs
                (nev,kategoria,mertekegyseg,tartos_kamrakeslet) VALUES (?,?,?,?)''',
                (name, category, unit, int(staple))).lastrowid
        elif not conn.execute('SELECT id FROM alapanyag_torzs WHERE id=?', (ingredient_id,)).fetchone():
            raise ValueError('A kiválasztott alapanyag már nem létezik.')
        conn.execute('''INSERT INTO alapanyag_tetelek
            (alapanyag_id,beszallitas_datum,lejarati_datum,aktualis_mennyiseg,egyseg_beszerzesiar)
            VALUES (?,?,?,?,?)''', (ingredient_id, str(delivered), str(expires), quantity, unit_price))


def update_quantity(batch_id, quantity, expected_quantity):
    _number(quantity, 'Mennyiség')
    with connection() as conn:
        result = conn.execute('''UPDATE alapanyag_tetelek SET aktualis_mennyiseg=?
            WHERE id=? AND aktualis_mennyiseg=?''', (quantity, batch_id, expected_quantity))
        if result.rowcount != 1:
            raise ValueError('A készlet közben megváltozott. Frissítsd az oldalt, és próbáld újra!')


def remove_batch(batch_id, expected_quantity):
    # A receptelőzményekhez kapcsolt tételek megmaradnak, de kikerülnek az aktív készletből.
    with connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute('SELECT aktualis_mennyiseg FROM alapanyag_tetelek WHERE id=?', (batch_id,)).fetchone()
        if row is None or row[0] != expected_quantity:
            raise ValueError('A készlet közben megváltozott. Frissítsd az oldalt, és próbáld újra!')
        linked = conn.execute('SELECT 1 FROM recept_hozzavalok WHERE tetel_id=? LIMIT 1', (batch_id,)).fetchone()
        if linked:
            conn.execute('UPDATE alapanyag_tetelek SET aktualis_mennyiseg=0 WHERE id=?', (batch_id,))
        else:
            conn.execute('DELETE FROM alapanyag_tetelek WHERE id=?', (batch_id,))
        return bool(linked)
