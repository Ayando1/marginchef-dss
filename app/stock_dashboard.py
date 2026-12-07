from datetime import date, timedelta
import sqlite3

import pandas as pd
import streamlit as st

from services.stock_management import (
    list_stock, list_ingredients, add_delivery, update_quantity, remove_batch,
)


def money(value):
    return f'{value:,.0f}'.replace(',', ' ') + ' Ft'


def status(row):
    days = (date.fromisoformat(row['lejarati_datum']) - date.today()).days
    if row['aktualis_mennyiseg'] <= 0:
        return '⚪ Elfogyott'
    if days < 0:
        return '🔴 Lejárt'
    if days <= 2:
        return '🟠 Hamarosan lejár'
    return '🟢 Rendben'


def saved(message):
    # A korábbi ajánlat már nem feltétlenül illik a megváltozott készlethez.
    for key in ('recept', 'fin', 'preview_items'):
        st.session_state.pop(key, None)
    st.session_state['stock_message'] = message
    st.rerun()


def render_stock_dashboard():
    st.subheader('📦 A konyhád készlete')
    st.caption('Lásd, mi van raktáron, mi igényel figyelmet, és rögzítsd az új beszállításokat néhány kattintással.')
    if message := st.session_state.pop('stock_message', None):
        st.success(message)
    rows = list_stock()
    ingredients = list_ingredients()
    active = [r for r in rows if r['aktualis_mennyiseg'] > 0]
    expired = [r for r in active if status(r) == '🔴 Lejárt']
    soon = [r for r in active if status(r) == '🟠 Hamarosan lejár']
    cards = st.columns(4)
    for col, label, value in zip(cards,
        ('Aktív alapanyag', 'Hamarosan lejáró tétel', 'Lejárt tétel', 'Teljes készletérték'),
        (len({r['alapanyag_id'] for r in active}), len(soon), len(expired),
         money(sum(r['aktualis_mennyiseg'] * r['egyseg_beszerzesiar'] for r in active)))):
        with col:
            with st.container(border=True):
                st.metric(label, value)
    if expired:
        st.error(f'{len(expired)} lejárt tétel van a készletben. Ellenőrizd és vezesd ki őket a készletből.')
    elif soon:
        st.warning(f'{len(soon)} tétel legfeljebb két napon belül lejár. Ezekre érdemes tervezni a napi ajánlatot.')
    else:
        st.info('Nincs sürgős lejárat. Az új beszállításokat alább tudod felvenni.')

    with st.expander('➕ Új beszállítás / új alapanyag felvétele'):
        ingredient_map = {r['id']: r for r in ingredients}
        selected = st.selectbox('Melyik alapanyag érkezett?', [None] + list(ingredient_map),
            format_func=lambda key: '＋ Új alapanyag' if key is None else ingredient_map[key]['nev'])
        with st.form('delivery', clear_on_submit=True):
            new = selected is None
            if new:
                name = st.text_input('Alapanyag neve', placeholder='Pl. Koktélparadicsom')
                category = st.text_input('Kategória', placeholder='Pl. Zöldség')
                unit = st.selectbox('Mértékegység', ['g', 'ml', 'db'])
                staple = st.checkbox('Tartós kamrakészlet')
            else:
                unit = ingredient_map[selected]['mertekegyseg']
                st.caption(f"{ingredient_map[selected]['kategoria']} · Mértékegység: {unit}")
            left, right = st.columns(2)
            quantity = left.number_input(f'Érkezett mennyiség ({unit})', min_value=0.0, step=100.0)
            price = right.number_input(f'Beszerzési egységár (Ft / {unit})', min_value=0.0, step=0.1, format='%.2f')
            st.caption('Példa: 2 kg = 2000 g; 7800 Ft/kg esetén az egységár 7,80 Ft/g.')
            delivered = left.date_input('Beszállítás napja', value=date.today())
            expires = right.date_input('Lejárat napja', value=date.today() + timedelta(days=5))
            if st.form_submit_button('Beszállítás rögzítése', type='primary'):
                try:
                    add_delivery(selected, quantity, price, delivered, expires,
                        (name, category, unit, staple) if new else None)
                except (ValueError, sqlite3.Error) as error:
                    st.error(str(error))
                else:
                    saved('Az új beszállítást felvettem a készletbe.')

    st.markdown('#### Készletáttekintő')
    left, right = st.columns([2, 1])
    search = left.text_input('Alapanyag keresése', placeholder='Kezdd el beírni az alapanyag nevét…')
    view = right.selectbox('Mutasd ezeket', ['Aktív készlet', 'Hamarosan lejár', 'Lejárt', 'Kamrakészlet', 'Minden tétel'])
    filtered = [r for r in rows if search.casefold() in r['nev'].casefold() and (
        view == 'Minden tétel' or
        (r['aktualis_mennyiseg'] > 0 and (
            view == 'Aktív készlet' or
            (view == 'Hamarosan lejár' and status(r) == '🟠 Hamarosan lejár') or
            (view == 'Lejárt' and status(r) == '🔴 Lejárt') or
            (view == 'Kamrakészlet' and r['tartos_kamrakeslet']))))]
    if filtered:
        display = pd.DataFrame([{
            'Állapot': status(r), 'Alapanyag': r['nev'], 'Kategória': r['kategoria'],
            'Mennyiség': f"{r['aktualis_mennyiseg']:g} {r['mertekegyseg']}",
            'Egységár': f"{r['egyseg_beszerzesiar']:.2f} Ft/{r['mertekegyseg']}".replace('.', ','),
            'Készletérték': money(r['aktualis_mennyiseg'] * r['egyseg_beszerzesiar']),
            'Lejárat': date.fromisoformat(r['lejarati_datum']),
            'Beszállítás': date.fromisoformat(r['beszallitas_datum']),
        } for r in filtered])
        st.dataframe(display, hide_index=True, use_container_width=True,
            column_config={key: st.column_config.DateColumn(key, format='YYYY. MM. DD.') for key in ('Lejárat', 'Beszállítás')})
    else:
        st.info('Ehhez a szűréshez nincs készlettétel.')

    with st.expander('✏️ Mennyiség javítása / tétel eltávolítása'):
        if not filtered:
            st.caption('Válassz olyan szűrést, amelyben van készlettétel.')
            return
        batches = {r['id']: r for r in filtered}
        batch_id = st.selectbox('Kezelendő készlettétel', list(batches), format_func=lambda key:
            f"{batches[key]['nev']} · lejárat: {batches[key]['lejarati_datum']} · {batches[key]['aktualis_mennyiseg']:g} {batches[key]['mertekegyseg']} · #{key}")
        batch = batches[batch_id]
        with st.form(f'quantity_{batch_id}_{batch["aktualis_mennyiseg"]}'):
            quantity = st.number_input(f"Jelenlegi mennyiség ({batch['mertekegyseg']})", value=float(batch['aktualis_mennyiseg']), min_value=0.0)
            if st.form_submit_button('Mennyiség mentése'):
                try:
                    update_quantity(batch_id, quantity, batch['aktualis_mennyiseg'])
                except (ValueError, sqlite3.Error) as error:
                    st.error(str(error))
                else:
                    saved('A készletmennyiséget frissítettem.')
        st.caption('Az eltávolítás a teljes hátralévő mennyiséget kivezeti. A korábbi receptelőzmények megmaradnak.')
        confirm = st.checkbox('Eltávolítom ezt a készlettételt', key=f'remove_confirm_{batch_id}')
        if st.button('🗑️ Tétel eltávolítása', disabled=not confirm, key=f'remove_{batch_id}'):
            try:
                remove_batch(batch_id, batch['aktualis_mennyiseg'])
            except (ValueError, sqlite3.Error) as error:
                st.error(str(error))
            else:
                saved('A tételt eltávolítottam az aktív készletből.')
