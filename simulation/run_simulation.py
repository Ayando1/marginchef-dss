# simulation/run_simulation.py
import random
import pandas as pd
import numpy as np

def run_30_day_economic_simulation(seed: int = 42):
    random.seed(seed)
    np.random.seed(seed)
    
    napok_szama = 30
    
    # Eredménytárolók a 3 forgatókönyvhöz
    # A: Hagyományos hulladékképzés (kidobás)
    # B: Reakció alapú leárazás (-50% kiárusítás, 60% eladási eséllyel)
    # C: MarginChef (dinamikus recept, 28% Food Cost, 92% eladási arány a trendilleszkedés miatt)
    
    szimulacios_adatok = []
    
    tipikus_lejaro_alapanyagok = [
        {"nev": "Lazacfilé", "adag_ar": 1800, "eladasi_ar": 4500},
        {"nev": "Bébispenót", "adag_ar": 600, "eladasi_ar": 2200},
        {"nev": "Gorgonzola sajt", "adag_ar": 900, "eladasi_ar": 2900},
        {"nev": "Csirkemellfilé", "adag_ar": 1200, "eladasi_ar": 3600},
        {"nev": "Habtejszín", "adag_ar": 500, "eladasi_ar": 2100}
    ]
    
    for nap in range(1, napok_szama + 1):
        # Napi 2-4 tétel fenyeget lejárattal
        napi_tetelek_szama = random.randint(2, 4)
        napi_adagok = random.randint(10, 20)
        
        napi_cogs = 0 # Összes alapanyagköltség ami lejárna
        napi_potencialis_arbevetel = 0
        
        for _ in range(napi_tetelek_szama):
            alapanyag = random.choice(tipikus_lejaro_alapanyagok)
            adag = napi_adagok // napi_tetelek_szama
            napi_cogs += adag * alapanyag["adag_ar"]
            napi_potencialis_arbevetel += adag * alapanyag["eladasi_ar"]
            
        # A forgatókönyv: Kidobás
        a_veszteseg = napi_cogs
        a_arbevetel = 0
        a_fedezet = -a_veszteseg
        
        # B forgatókönyv: 50%-os last-minute leárazás (akció)
        # Az adagok kb. 60%-a fogy el nyomott áron, a többi így is selejt lesz
        b_eladasi_arany = random.uniform(0.50, 0.70)
        b_arbevetel = (napi_potencialis_arbevetel * 0.5) * b_eladasi_arany
        b_fedezet = b_arbevetel - napi_cogs
        
        # C forgatókönyv: MarginChef keresletvezérelt napi menü
        # A magas trendindex miatt 85-95%-os eladási siker
        c_eladasi_arany = random.uniform(0.85, 0.98)
        # Kis plusz tartós kamra költség hozzáadása (kb. 15%)
        c_cogs = napi_cogs * 1.15
        c_arbevetel = napi_potencialis_arbevetel * c_eladasi_arany
        c_fedezet = c_arbevetel - c_cogs
        
        szimulacios_adatok.append({
            "Nap": nap,
            "Lejárat_Költség_Ft": napi_cogs,
            "A_Kidobás_Fedezet": a_fedezet,
            "B_Leárazás_Fedezet": b_fedezet,
            "C_MarginChef_Fedezet": c_fedezet,
            "C_Megmentett_Élelmiszer_kg": round(napi_adagok * 0.35, 1) # kb. 350g/adag
        })
        
    df = pd.DataFrame(szimulacios_adatok)
    
    # Összesítés
    a_total = df["A_Kidobás_Fedezet"].sum()
    b_total = df["B_Leárazás_Fedezet"].sum()
    c_total = df["C_MarginChef_Fedezet"].sum()
    total_food_saved_kg = df["C_Megmentett_Élelmiszer_kg"].sum()
    
    print("\n" + "=" * 65)
    print("30 NAPOS GAZDASÁGI SZIMULÁCIÓ EREDMÉNYEI (TDK V. FEJEZET)")
    print("=" * 65)
    print(f"Összes veszélyeztetett alapanyagérték:  {df['Lejárat_Költség_Ft'].sum():,.0f} Ft")
    print("-" * 65)
    print(f"['A' szcenárió - Selejtezés / Kidobás]: {a_total:,.0f} Ft fedezet (tiszta veszteség)")
    print(f"['B' szcenárió - Féláras Kiárusítás]:   {b_total:,.0f} Ft fedezet")
    print(f"['C' szcenárió - MarginChef Motor]:     {c_total:,.0f} Ft nettó realizált fedezet")
    print("-" * 65)
    print(f"Többlet MarginChef nyereség a kiárusításhoz képest: +{c_total - b_total:,.0f} Ft")
    print(f"Megmentett élelmiszer tömege:                       {total_food_saved_kg:,.1f} kg")
    print(f"Becsült CO2 megtakarítás (2.5 kg CO2e / kg élelmiszer): {total_food_saved_kg * 2.5:,.1f} kg CO2e")
    print("=" * 65)
    
    # Mentés CSV-be a dolgozathoz / diagramkészítéshez
    df.to_csv("simulation/szimulacio_eredmenyek.csv", index=False)
    print("✅ Részletes napi adatok elmentve: simulation/szimulacio_eredmenyek.csv\n")

if __name__ == "__main__":
    run_30_day_economic_simulation()