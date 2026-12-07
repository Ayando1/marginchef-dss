# app/main.py
import base64
import os
import sqlite3
from contextlib import closing
from datetime import datetime

import pandas as pd
import streamlit as st

from services.inventory_service import (
    DB_PATH,
    deduct_inventory_fifo,
    get_inventory_and_trends,
)
from app.stock_dashboard import render_stock_dashboard, money
from services.finance_service import calculate_recipe_financials
from services.ai_generator import generate_market_driven_recipe

st.set_page_config(
    page_title="MarginChef - Döntéstámogató Rendszer",
    page_icon="👨‍🍳",
    layout="wide"
)

# --- HÁRMAS OSZLOPOS FEJLÉC (JOBB FELÜL A MEGNÖVELT TÉMAKAPCSOLÓVAL) ---
col_logo, col_desc, col_toggle = st.columns([1.1, 2.4, 0.5], vertical_alignment="center")

with col_toggle:
    st.markdown(
        """
        <style>
            .st-key-theme_switch div[data-testid="stCheckbox"] {
                display: flex !important;
                align-items: center !important;
                justify-content: flex-end !important;
                margin-right: -25px !important;
                margin-top: 0 !important;
                margin-bottom: 0 !important;
                padding: 0 !important;
            }
            .st-key-theme_switch div[data-testid="stCheckbox"] label {
                display: flex !important;
                align-items: center !important;
                gap: 8px !important;
                cursor: pointer !important;
                transform: scale(1.6) !important;
                transform-origin: right center !important;
            }
            .st-key-theme_switch div[data-testid="stCheckbox"] label::before {
                content: "🌙";
                font-size: 1.1rem;
                line-height: 1;
                display: inline-block;
            }
            .st-key-theme_switch div[data-testid="stCheckbox"] label p {
                font-size: 1.1rem !important;
                line-height: 1 !important;
                margin: 0 !important;
            }
        </style>
        """,
        unsafe_allow_html=True
    )
    with st.container(key="theme_switch"):
        is_light = st.toggle("☀️", value=False)

# Téma és logó kiválasztása
if is_light:
    st.markdown(
        """
        <style>
            .stApp { background-color: #F8FAFC !important; color: #0F172A !important; }
            .stMarkdown, p, span, label, h1, h2, h3, h4 { color: #0F172A !important; }
            div[data-testid="stMetricValue"] { color: #0F172A !important; }
            section[data-testid="stSidebar"] { background-color: #F1F5F9 !important; }
        </style>
        """,
        unsafe_allow_html=True
    )
    logo_file = "logo.png" if os.path.exists("logo.png") else "logo.svg"
else:
    st.markdown(
        """
        <style>
            .stApp { background-color: #0E1117 !important; color: #FAFAFA !important; }
            .stMarkdown, p, span, label, h1, h2, h3, h4 { color: #FAFAFA !important; }
            section[data-testid="stSidebar"] { background-color: #262730 !important; }
        </style>
        """,
        unsafe_allow_html=True
    )
    logo_file = "logo_dark.png" if os.path.exists("logo_dark.png") else "logo_dark.svg"

if not os.path.exists(logo_file):
    alt_file = os.path.join("app", logo_file)
    if os.path.exists(alt_file):
        logo_file = alt_file

with col_logo:
    if os.path.exists(logo_file):
        st.image(logo_file, use_container_width=True)
    else:
        st.title("🍳 MarginChef")

with col_desc:
    st.markdown("### Keresletvezérelt és Sarzsoptimalizált Konyhai Döntéstámogató Rendszer")
    st.caption("AI-vezérelt menütervezés • FIFO alapú készletvédelem • Dinamikus árrés-maximalizálás")

st.divider()

# Készlet és trend adatok betöltése
expiring_batches, staples, trends = get_inventory_and_trends(hours_threshold=48)

tab_keszlet, tab_trendek, tab_copilot, tab_riport = st.tabs([
    "📦 Sarzsok & Készletállapot",
    "📊 Éttermi Fogyási Trendek",
    "🤖 MarginChef Copilot",
    "📈 Megmentett Fedezet & Történet"
])

# ----------------------------------------------------
# 1. TAB: SARZSOK ÉS KÉSZLET
# ----------------------------------------------------
with tab_keszlet:
    render_stock_dashboard()

# ----------------------------------------------------
# 2. TAB: ÉTTERMI FOGYÁSI STATISZTIKÁK
# ----------------------------------------------------
with tab_trendek:
    st.subheader("Vendégpreferenciák és Heti Forgalmi Rangsúlyok (POS Adatok)")
    st.write("A rendszer az alábbi valós fogyási mintákhoz igazítja a receptek kiválasztását:")

    if trends:
        df_trends = pd.DataFrame(trends, columns=[
            "ID", "Étel / Kategória", "Heti Eladott Adag", "Népszerűség (1-100)", "Vendégpreferencia"
        ])
        st.dataframe(df_trends.drop(columns=["ID"]), use_container_width=True)
        st.bar_chart(data=df_trends.set_index("Étel / Kategória")["Heti Eladott Adag"])

# ----------------------------------------------------
# 3. TAB: AI COPILOT & ÁRRÉS-TERVEZÉS
# ----------------------------------------------------
with tab_copilot:
    st.subheader("Keresletvezérelt Napi Ajánlat Generálása")
    st.write("Az AI összeköti a **legkorábban lejáró sarzsokat** a **legnépszerűbb éttermi kategóriákkal**.")

    target_food_cost = st.slider(
        "Cél Food Cost % (Alapanyagköltség / Ár arány)",
        min_value=15,
        max_value=40,
        value=28,
        step=1
    )

    if st.button("🚀 Napi Ajánlat Tervezése és Árrés-kalkuláció", type="primary"):
        if not expiring_batches:
            st.warning("Nincs mentendő lejáró sarzs a raktárban!")
        else:
            with st.spinner("MarginChef elemzi a sarzsokat és generálja a receptet..."):
                try:
                    # 1. AI Recept generálása Gemini segítségével
                    recept = generate_market_driven_recipe(expiring_batches, staples, trends)

                    # 2. Pénzügyi előkalkuláció a legrégebbi aktív sarzsok árai alapján
                    preview_items = []
                    missing_items = []

                    with closing(sqlite3.connect(DB_PATH)) as conn:
                        cur = conn.cursor()
                        for h in recept.felhasznalt_alapanyagok:
                            cur.execute("""
                                SELECT t.egyseg_beszerzesiar 
                                FROM alapanyag_tetelek t
                                JOIN alapanyag_torzs torzs ON t.alapanyag_id = torzs.id
                                WHERE LOWER(torzs.nev) = LOWER(?) AND t.aktualis_mennyiseg > 0
                                ORDER BY t.lejarati_datum ASC 
                                LIMIT 1
                            """, (h.alapanyag_neve.strip(),))
                            row = cur.fetchone()

                            if row:
                                egysegar = row[0]
                            else:
                                # Ha nem találja a pontos sarzsot, az átlagos kamraárból próbálunk venni
                                cur.execute("""
                                    SELECT AVG(t.egyseg_beszerzesiar)
                                    FROM alapanyag_tetelek t
                                    JOIN alapanyag_torzs torzs ON t.alapanyag_id = torzs.id
                                    WHERE LOWER(torzs.nev) = LOWER(?)
                                """, (h.alapanyag_neve.strip(),))
                                avg_row = cur.fetchone()
                                egysegar = avg_row[0] if (avg_row and avg_row[0] is not None) else 0.0
                                missing_items.append(h.alapanyag_neve)

                            preview_items.append({
                                "alapanyag_nev": h.alapanyag_neve.strip(),
                                "mennyiseg": float(h.felhasznalt_mennyiseg),
                                "mertekegyseg": getattr(h, "mertekegyseg", "adag"),
                                "egysegar": float(egysegar)
                            })

                    if missing_items:
                        st.warning(f"Figyelem: Néhány alapanyaghoz nem található aktív sarzsár az adatbázisban: {', '.join(missing_items)}")

                    fin = calculate_recipe_financials(preview_items, target_food_cost_pct=float(target_food_cost))

                    # Session state mentés
                    st.session_state["recept"] = recept
                    st.session_state["fin"] = fin
                    st.session_state["preview_items"] = preview_items
                    st.success("Recept és kalkuláció sikeresen elkészült!")
                    st.rerun()

                except Exception as e:
                    st.error(f"Hiba történt a generálás vagy a kalkuláció közben: {e}")

    # Eredmények megjelenítése
    if "recept" in st.session_state:
        rec = st.session_state["recept"]
        fin = st.session_state["fin"]
        preview_items = st.session_state["preview_items"]

        st.divider()
        col_bal, col_jobb = st.columns([3, 2])

        with col_bal:
            st.markdown(f"### 🍽️ {rec.etel_neve}")
            st.caption(f"Kategória: **{rec.kategoria}** | Elkészítési idő: **{rec.elkeszitesi_ido_perc} perc** | Tervezett adag: **{rec.adagok_szama} adag**")
            st.write(f"*{rec.leiras}*")

            st.info(f"📈 **Piaci illeszkedés:** {rec.fogyasi_trend_illeszkedes}")
            st.success(f"💡 **Gazdasági mentés:** {rec.gazdasagi_indoklas}")

            st.markdown("#### Tervezett alapanyag-szükséglet")
            df_hozzavalok = pd.DataFrame([
                {
                    "Alapanyag": item["alapanyag_nev"],
                    "Szükséges Mennyiség": item["mennyiseg"],
                    "Mértékegység": item["mertekegyseg"],
                    "Becsült egységár": f"{item['egysegar']:,.0f} Ft"
                }
                for item in preview_items
            ])
            st.dataframe(df_hozzavalok, use_container_width=True, hide_index=True)

            with st.expander("👨‍🍳 Konyhatechnológiai lépések megtekintése"):
                for idx, step in enumerate(rec.konyhai_lepesek, 1):
                    st.write(f"**{idx}.** {step}")

        with col_jobb:
            st.markdown("### 💰 Pénzügyi Elemzés és Árazás")
            portions = max(int(rec.adagok_szama), 1)
            portion_cost = fin["total_cost"] / portions
            portion_price = fin["suggested_price"] / portions

            st.metric("Összesített Alapanyagköltség (COGS)", f"{fin['total_cost']:,.0f} Ft")
            st.metric("Adagonkénti Önköltség", f"{portion_cost:,.0f} Ft")
            st.metric("Javasolt Eladási Ár / adag", f"{portion_price:,.0f} Ft", delta=f"{100 - fin['target_food_cost_pct']:.0f}% cél haszonkulcs")
            st.metric("Tervezett Bruttó Fedezet (Batch Margin)", f"{fin['margin_value']:,.0f} Ft")

            if st.button("✅ Menü Jóváhagyása és FIFO Készletlevonás", type="primary"):
                try:
                    # Tranzakció kezelése egyetlen kapcsolaton
                    with closing(sqlite3.connect(DB_PATH, timeout=30.0)) as conn, conn:
                        conn.execute("PRAGMA foreign_keys = ON")
                        conn.execute("BEGIN IMMEDIATE")
                        cur = conn.cursor()

                        # 1. Recept rögzítése a törzsbe
                        cur.execute("""
                            INSERT INTO mentett_receptek (
                                etel_neve, kategoria, adagok_szama, elkeszitesi_ido_perc,
                                adagonkenti_onkoltseg, javasolt_eladasi_ar, cel_haszonkulcs_pct,
                                piaci_indoklas, letrehozva
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            rec.etel_neve,
                            rec.kategoria,
                            rec.adagok_szama,
                            rec.elkeszitesi_ido_perc,
                            portion_cost,
                            portion_price,
                            100 - fin['target_food_cost_pct'],
                            rec.gazdasagi_indoklas,
                            str(datetime.now())
                        ))
                        recept_id = cur.lastrowid

                        # 2. FIFO levonások és tételek rögzítése
                        for item in preview_items:
                            deductions = deduct_inventory_fifo(
                                item["alapanyag_nev"], item["mennyiseg"], conn=conn
                            )
                            for d in deductions:
                                cur.execute("""
                                    INSERT INTO recept_hozzavalok (recept_id, tetel_id, felhasznalt_menny, tetel_onkoltseg)
                                    VALUES (?, ?, ?, ?)
                                """, (recept_id, d["batch_id"], d["mennyiseg"], d["reszkoltseg"]))

                        conn.commit()

                    st.success(f"A(z) '{rec.etel_neve}' recept sikeresen rögzítve, és a legrégebbi sarzsok készlete levonásra került!")
                    del st.session_state["recept"]
                    if "fin" in st.session_state:
                        del st.session_state["fin"]
                    if "preview_items" in st.session_state:
                        del st.session_state["preview_items"]
                    st.rerun()

                except Exception as ex:
                    st.error(f"Hiba történt a mentés és levonás során: {ex}")

# ----------------------------------------------------
# 4. TAB: GAZDASÁGI RIPORT
# ----------------------------------------------------
with tab_riport:
    st.subheader("📈 Menüeredmények és előzmények")
    st.caption("A jóváhagyott menük tervezett bevétele és alapanyag-fedezete. Az összegek nem igazolt eladásokat jelentenek.")
    with closing(sqlite3.connect(DB_PATH)) as conn:
        df_saved = pd.read_sql_query("""
            SELECT id, etel_neve, kategoria, adagok_szama, adagonkenti_onkoltseg, javasolt_eladasi_ar, cel_haszonkulcs_pct, letrehozva 
            FROM mentett_receptek 
            ORDER BY id DESC
        """, conn)

    if not df_saved.empty:
        total_rev = (df_saved["adagok_szama"] * df_saved["javasolt_eladasi_ar"]).sum()
        total_cogs = (df_saved["adagok_szama"] * df_saved["adagonkenti_onkoltseg"]).sum()
        total_margin = total_rev - total_cogs

        m1, m2, m3 = st.columns(3)
        m1.metric("Tervezett árbevétel", money(total_rev))
        m2.metric("Felhasználásra jóváhagyott alapanyag", money(total_cogs))
        m3.metric("Tervezett bruttó fedezet", money(total_margin))

        st.divider()
        history = pd.DataFrame({
            "Étel": df_saved["etel_neve"],
            "Kategória": df_saved["kategoria"],
            "Adag": df_saved["adagok_szama"],
            "Alapanyagköltség / adag": df_saved["adagonkenti_onkoltseg"].map(money),
            "Ajánlott ár / adag": df_saved["javasolt_eladasi_ar"].map(money),
            "Tervezett fedezet": ((df_saved["javasolt_eladasi_ar"] - df_saved["adagonkenti_onkoltseg"]) * df_saved["adagok_szama"]).map(money),
            "Cél fedezeti hányad": df_saved["cel_haszonkulcs_pct"].map(lambda value: f"{value:.0f}%"),
            "Jóváhagyás": pd.to_datetime(df_saved["letrehozva"], errors="coerce"),
        })
        st.dataframe(history, use_container_width=True, hide_index=True,
            column_config={
                "Étel": st.column_config.TextColumn("Étel", width="large"),
                "Jóváhagyás": st.column_config.DatetimeColumn("Jóváhagyás", format="YYYY. MM. DD. HH:mm"),
            })
    else:
        st.info("Még nincs jóváhagyott menü rögzítve az adatbázisban.")
