# simulation/plot_results.py
import pandas as pd
import matplotlib.pyplot as plt
import os

CSV_PATH = os.path.join("simulation", "szimulacio_eredmenyek.csv")
OUTPUT_DIR = os.path.join("simulation", "abrak")

def generate_thesis_charts():
    if not os.path.exists(CSV_PATH):
        print(f"HIBA: Nem található a '{CSV_PATH}' fájl. Futtasd előbb a simulation/run_simulation.py-t!")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df = pd.read_csv(CSV_PATH)

    # Betűméretek és stílus a tudományos dolgozathoz
    plt.rcParams.update({
        "font.size": 11,
        "figure.titlesize": 13,
        "axes.labelsize": 11,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 10,
        "figure.autolayout": True
    })

    # -----------------------------------------------------------
    # 1. ÁBRA: Kumulált Fedezet Alakulása (Vonaldiagram)
    # -----------------------------------------------------------
    df["A_Kumulalt"] = df["A_Kidobás_Fedezet"].cumsum()
    df["B_Kumulalt"] = df["B_Leárazás_Fedezet"].cumsum()
    df["C_Kumulalt"] = df["C_MarginChef_Fedezet"].cumsum()

    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=300)

    ax.plot(df["Nap"], df["C_Kumulalt"] / 1000, label="C forgatókönyv (MarginChef)", color="#2ca02c", linewidth=2.5)
    ax.plot(df["Nap"], df["B_Kumulalt"] / 1000, label="B forgatókönyv (Féláras leárazás)", color="#ff7f0e", linewidth=2, linestyle="--")
    ax.plot(df["Nap"], df["A_Kumulalt"] / 1000, label="A forgatókönyv (Selejtezés / Kidobás)", color="#d62728", linewidth=2, linestyle=":")

    ax.set_title("1. ábra: Kumulált bruttó fedezet alakulása a 30 napos szimuláció során")
    ax.set_xlabel("Szimulációs nap")
    ax.set_ylabel("Kumulált fedezet (ezer Ft)")
    ax.grid(True, linestyle="--", alpha=0.6)
    ax.axhline(0, color="black", linewidth=0.8, linestyle="-")
    ax.legend(loc="upper left")

    chart1_path = os.path.join(OUTPUT_DIR, "kumulalt_fedezet.png")
    plt.savefig(chart1_path)
    plt.close()
    print(f"✅ 1. Ábra elmentve: {chart1_path}")

    # -----------------------------------------------------------
    # 2. ÁBRA: Napi Átlagos Eredmények Összehasonlítása (Oszlopdiagram)
    # -----------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 5), dpi=300)

    szcenariok = ["A: Selejtezés", "B: Féláras akció", "C: MarginChef"]
    osszesitett_ertekek = [
        df["A_Kidobás_Fedezet"].sum() / 1000,
        df["B_Leárazás_Fedezet"].sum() / 1000,
        df["C_MarginChef_Fedezet"].sum() / 1000
    ]
    szinek = ["#d62728", "#ff7f0e", "#2ca02c"]

    bars = ax.bar(szcenariok, osszesitett_ertekek, color=szinek, width=0.55, edgecolor="black", linewidth=0.8)

    ax.set_title("2. ábra: 30 napos összesített realizált fedezet forgatókönyvenként")
    ax.set_ylabel("Összesített fedezet (ezer Ft)")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.grid(axis="y", linestyle="--", alpha=0.6)

    # Értékek ráírása az oszlopokra
    for bar in bars:
        magassag = bar.get_height()
        eltolas = 15 if magassag >= 0 else -30
        ax.annotate(f"{magassag:,.0f} eFt",
                    xy=(bar.get_x() + bar.get_width() / 2, magassag),
                    xytext=(0, eltolas),
                    textcoords="offset points",
                    ha="center", va="bottom",
                    fontweight="bold")

    chart2_path = os.path.join(OUTPUT_DIR, "osszesitett_fedezet_oszlop.png")
    plt.savefig(chart2_path)
    plt.close()
    print(f"✅ 2. Ábra elmentve: {chart2_path}")

if __name__ == "__main__":
    generate_thesis_charts()