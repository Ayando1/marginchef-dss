# test_run.py
import sys
import json
from services.inventory_service import get_inventory_and_trends, deduct_inventory_fifo
from services.finance_service import calculate_recipe_financials
from services.ai_generator import generate_market_driven_recipe

def run_system_test():
    print("=" * 60)
    print("MARGINCHEF RENDSZERTESZT (OLLAMA + FIFO + PYDANTIC)")
    print("=" * 60)

    # 1. Készlet és statisztikák lekérdezése az adatbázisból
    print("\n[1/4] Adatbázis lekérdezése...")
    expiring, staples, trends = get_inventory_and_trends(hours_threshold=48)
    
    print(f"  -> Lejáró sarzsok: {len(expiring)} tétel")
    for b in expiring:
        print(f"     * {b[1]} ({b[3]} {b[4]}) - Lejárat: {b[7]} (Beszállítva: {b[6]})")
        
    print(f"  -> Tartós kamra: {len(staples)} kategória")
    print(f"  -> POS trendek: {len(trends)} kategória")

    if not expiring:
        print("HIBA: Nincs lejáró sarzs az adatbázisban. Futtasd: python -m database.init_db")
        return

    # 2. Helyi AI meghívása
    print("\n[2/4] Google Gemini API hívása és Pydantic validáció...")
    try:
        recept = generate_market_driven_recipe(expiring, staples, trends)
        print("  -> AI válasz sikeresen megérkezett és validálva!")
        print(f"  -> Étel neve: {recept.etel_neve}")
        print(f"  -> Kategória: {recept.kategoria}")
        print(f"  -> Trend illeszkedés: {recept.fogyasi_trend_illeszkedes}")
        print(f"  -> Tervezett adag: {recept.adagok_szama} fő")
    except Exception as e:
        print(f"HIBA a generálás során: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return

    # 3. Pénzügyi kalkuláció
    print("\n[3/4] Gazdasági mutatók számítása (Cél Food Cost: 28%)...")
    test_items = []
    for h in recept.felhasznalt_alapanyagok:
        # A teszt kedvéért az első talált árat vesszük előzetes kalkulációhoz
        egysegar = 2.5 # Átlagos becsült ár Ft/g
        for b in expiring:
            if b[1] == h.alapanyag_neve:
                egysegar = b[5]
                break
        test_items.append({
            "alapanyag_nev": h.alapanyag_neve,
            "mennyiseg": h.felhasznalt_mennyiseg,
            "egysegar": egysegar
        })
        print(f"     - {h.alapanyag_neve}: {h.felhasznalt_mennyiseg} {h.mertekegyseg}")

    fin = calculate_recipe_financials(test_items, target_food_cost_pct=28.0)
    portion_cost = fin["total_cost"] / recept.adagok_szama
    portion_price = fin["suggested_price"] / recept.adagok_szama

    print(f"  -> Összes önköltség: {fin['total_cost']:,.0f} Ft")
    print(f"  -> Adagonkénti önköltség: {portion_cost:,.0f} Ft")
    print(f"  -> Javasolt eladási ár / adag: {portion_price:,.0f} Ft")
    print(f"  -> Tervezett bruttó árrés: {fin['margin_value']:,.0f} Ft ({100 - fin['target_food_cost_pct']:.0f}%)")

    # 4. FIFO levonási próba
    print("\n[4/4] FIFO készletlevonási teszt az első hozzávalóra...")
    elso_hozzavalo = recept.felhasznalt_alapanyagok[0]
    levonasok = deduct_inventory_fifo(elso_hozzavalo.alapanyag_neve, elso_hozzavalo.felhasznalt_mennyiseg)
    
    print(f"  -> Levonva: {elso_hozzavalo.alapanyag_neve} ({elso_hozzavalo.felhasznalt_mennyiseg} {elso_hozzavalo.mertekegyseg})")
    for d in levonasok:
        print(f"     * Sarzs ID {d['batch_id']}-ből levonva: {d['mennyiseg']} egység ({d['reszkoltseg']:,.0f} Ft értékben)")

    print("\n" + "=" * 60)
    print("✅ MINDEN RENDSZERELEM SIKERESEN LEFUTOTT!")
    print("=" * 60)

if __name__ == "__main__":
    run_system_test()