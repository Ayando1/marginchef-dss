# services/inventory_service.py
import sqlite3
import os
import math
from contextlib import closing
from datetime import datetime, timedelta
from typing import List, Tuple, Dict

DB_PATH = os.path.join("database", "kitchen_data.db")

def get_inventory_and_trends(hours_threshold: int = 48):
    """
    Kigyűjti a 48 órán belül lejáró specifikus sarzsokat, 
    a tartós kamrakészletet és a vendégpreferenciákat.
    """
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")  # Write-Ahead Logging a párhuzamos olvasás/írás támogatásához
    conn.execute("PRAGMA busy_timeout = 30000;")  # 30 másodperces várakozás, ha a DB foglalt
    cursor = conn.cursor()
    
    cel_datum = (datetime.now() + timedelta(hours=hours_threshold)).date()
    
    # 1. Kritikus, lejáró sarzsok lekérése (alapanyag nevével összekötve)
    cursor.execute("""
        SELECT t.id, torzs.nev, torzs.kategoria, t.aktualis_mennyiseg, torzs.mertekegyseg, 
               t.egyseg_beszerzesiar, t.beszallitas_datum, t.lejarati_datum
        FROM alapanyag_tetelek t
        JOIN alapanyag_torzs torzs ON t.alapanyag_id = torzs.id
        WHERE torzs.tartos_kamrakeslet = 0 
          AND t.lejarati_datum <= ? 
          AND t.aktualis_mennyiseg > 0
        ORDER BY t.lejarati_datum ASC
    """, (str(cel_datum),))
    expiring_batches = cursor.fetchall()
    
    # 2. Tartós kamrakészlet aggregált mennyisége
    cursor.execute("""
        SELECT torzs.id, torzs.nev, torzs.kategoria, SUM(t.aktualis_mennyiseg), torzs.mertekegyseg, AVG(t.egyseg_beszerzesiar)
        FROM alapanyag_tetelek t
        JOIN alapanyag_torzs torzs ON t.alapanyag_id = torzs.id
        WHERE torzs.tartos_kamrakeslet = 1 AND t.aktualis_mennyiseg > 0
        GROUP BY torzs.id, torzs.nev, torzs.kategoria, torzs.mertekegyseg
    """)
    staples = cursor.fetchall()

    # 3. Fogyási trendek
    cursor.execute("""
        SELECT id, kategoria_vagy_etel, heti_eladott_adag, nepszerusegi_index, vendeg_preferencia
        FROM fogyasi_statisztika
        ORDER BY nepszerusegi_index DESC
    """)
    trends = cursor.fetchall()
    
    conn.close()
    return expiring_batches, staples, trends

def deduct_inventory_fifo(
    alapanyag_nev: str,
    szukseges_mennyiseg: float,
    conn: sqlite3.Connection = None,
) -> List[Dict]:
    """
    FIFO elvű készletlevonás: a leghamarabb lejáró sarzsból von le először.
    Visszaadja a levont sarzsok listáját és a tényleges önköltséget.
    """
    if not math.isfinite(szukseges_mennyiseg) or szukseges_mennyiseg <= 0:
        raise ValueError("A szükséges mennyiségnek pozitív, véges számnak kell lennie.")

    # A menü mentésekor a hívó kezeli a közös tranzakciót.
    if conn is not None:
        return _deduct_inventory_fifo(conn, alapanyag_nev, szukseges_mennyiseg)

    with closing(sqlite3.connect(DB_PATH, timeout=30.0)) as own_conn:
        with own_conn:
            own_conn.execute("BEGIN IMMEDIATE")
            return _deduct_inventory_fifo(own_conn, alapanyag_nev, szukseges_mennyiseg)


def _deduct_inventory_fifo(conn, alapanyag_nev, szukseges_mennyiseg):
    cursor = conn.cursor()
    
    # Adott alapanyag elérhető sarzsai lejárati sorrendben
    cursor.execute("""
        SELECT t.id, t.aktualis_mennyiseg, t.egyseg_beszerzesiar
        FROM alapanyag_tetelek t
        JOIN alapanyag_torzs torzs ON t.alapanyag_id = torzs.id
        WHERE torzs.nev = ? AND t.aktualis_mennyiseg > 0
        ORDER BY t.lejarati_datum ASC
    """, (alapanyag_nev,))
    batches = cursor.fetchall()

    if sum(batch[1] for batch in batches) < szukseges_mennyiseg:
        raise ValueError(f"Nincs elegendő készlet ebből az alapanyagból: {alapanyag_nev}")
    
    maradek_levonando = szukseges_mennyiseg
    levonasok = []
    
    for batch_id, aktualis_menny, egysegar in batches:
        if maradek_levonando <= 0:
            break
            
        levont = min(aktualis_menny, maradek_levonando)
        uj_mennyiseg = aktualis_menny - levont
        
        cursor.execute("""
            UPDATE alapanyag_tetelek 
            SET aktualis_mennyiseg = ? 
            WHERE id = ?
        """, (uj_mennyiseg, batch_id))
        
        levonasok.append({
            "batch_id": batch_id,
            "mennyiseg": levont,
            "egysegar": egysegar,
            "reszkoltseg": levont * egysegar
        })
        maradek_levonando -= levont
        
    return levonasok
