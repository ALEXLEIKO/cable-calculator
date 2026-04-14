import json
import os
import streamlit as st
import math
import requests
from bs4 import BeautifulSoup
import re
import pandas as pd
from io import BytesIO

wall_factors = {"Бетон": 1.5, "Цегла": 1.2, "Газоблок/Гіпс": 1.0}

def save_data():
    data = {
        "rooms": st.session_state.rooms,
        "spec_lines": st.session_state.spec_lines,
        "cable_prices": st.session_state.cable_prices,
        "selected_shop": st.session_state.get('selected_shop', "Власний прайс"), # Додай це
        "urls": st.session_state.get('urls', {})
    }
    with open("electric_data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def load_data():
    if os.path.exists("electric_data.json"):
        with open("electric_data.json", "r", encoding="utf-8") as f:
            return json.load(f)
    return None

def get_price_from_url(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        text = soup.get_text()
        prices = re.findall(r'\d+(?:[\.,]\d+)?\s?(?=грн|грн\.|₴)', text)
        if prices:
            return float(prices[0].replace(',', '.'))
        return None
    except:
        return None

# --- 1. ПРЕСЕТИ МАГАЗИНІВ ---
shop_presets = {
    "Епіцентр": {
        "ВВГнг-п 3х1.5": 42.5, "ВВГнг-п 3х2.5": 64.2, "ВВГнг 3х4.0": 98.0, 
        "ПВС 2х1.5": 32.0, "ПВС 3х2.5": 58.0, "FTP Cat5e (LAN)": 25.0, 
        "ТБ кабель (RG-6)": 18.0, "гофра": 14.5
    },
    "Капро (Опт)": {
        "ВВГнг-п 3х1.5": 36.8, "ВВГнг-п 3х2.5": 55.4, "ВВГнг 3х4.0": 82.1, 
        "ПВС 2х1.5": 28.0, "ПВС 3х2.5": 50.0, "FTP Cat5e (LAN)": 19.5, 
        "ТБ кабель (RG-6)": 14.0, "гофра": 11.0
    },
    "Власний прайс": {
        "ВВГнг-п 3х1.5": 38.0, "ВВГнг-п 3х2.5": 58.0, "ВВГнг 3х4.0": 85.0, 
        "ПВС 2х1.5": 30.0, "ПВС 3х2.5": 55.0, "FTP Cat5e (LAN)": 22.0, 
        "ТБ кабель (RG-6)": 16.0, "гофра": 12.0
    }
}

# --- 2. КОНФІГУРАЦІЯ СТОРІНКИ ТА ТЕМНА ТЕМА (CSS) ---
st.set_page_config(page_title="PRO Electric Master v31.6", layout="wide")

st.markdown("""
    <style>
    .stApp { 
        background-color: #0E1117; 
        color: #FAFAFA; 
    }
    [data-testid="stSidebar"] { 
        background-color: #161B22; 
        border-right: 1px solid #30363D; 
    }
    .stButton>button { 
        width: 100%; 
        border-radius: 5px; 
        background-color: #238636; 
        color: white; 
        border: none; 
        font-weight: bold;
        height: 3em;
    }
    .stButton>button:hover { 
        background-color: #2EA043; 
        border: none; 
    }
    div[data-testid="stExpander"] { 
        background-color: #1C2128; 
        border: 1px solid #30363D; 
        border-radius: 10px; 
        margin-bottom: 15px; 
    }
    p, span, label { 
        color: #E6EDF3 !important; 
    }
    input { 
        background-color: #0D1117 !important; 
        color: white !important; 
        border: 1px solid #30363D !important; 
    }
    </style>
    """, unsafe_allow_html=True)

# --- 3. ІНІЦІАЛІЗАЦІЯ СТАНУ ---
saved_state = load_data()

if 'rooms' not in st.session_state:
    st.session_state.rooms = saved_state['rooms'] if saved_state else []
if 'spec_lines' not in st.session_state:
    st.session_state.spec_lines = saved_state['spec_lines'] if saved_state else []
if 'selected_shop' not in st.session_state:
    st.session_state.selected_shop = "Власний прайс"
if 'cable_prices' not in st.session_state:
    st.session_state.cable_prices = saved_state['cable_prices'] if saved_state else shop_presets[st.session_state.selected_shop].copy()
if 'urls' not in st.session_state:
    # Створюємо URL-поля для ВСІХ кабелів, які є в поточному прайсі
    st.session_state.urls = saved_state['urls'] if saved_state else {cab: "" for cab in st.session_state.cable_prices.keys()}

# --- 4. SIDEBAR (НАЛАШТУВАННЯ) ---
with st.sidebar:
    st.header("🔗 Автозаповнення з мережі")
    
    # Використовуємо всі ключі з поточних цін для створення полів URL
    for cab in st.session_state.cable_prices.keys():
        st.session_state.urls[cab] = st.text_input(f"URL для {cab}", value=st.session_state.urls.get(cab, ""), key=f"url_{cab}")
    
    if st.button("🔄 Оновити ціни з посилань"):
        for cab, url in st.session_state.urls.items():
            if url:
                new_p = get_price_from_url(url)
                if new_p:
                    st.session_state.cable_prices[cab] = new_p
        st.success("Ціни оновлено!")
        st.rerun()
    
    st.divider()
    st.header("✨ Авто-пресет")
    total_area = st.number_input("Загальна площа м²", value=60.0)
    if st.button("🏠 Автозаповнити за площею"):
        num_rooms = max(1, int(total_area // 20))
        st.session_state.rooms = []
        for k in range(num_rooms):
            st.session_state.rooms.append({
                "name": f"Кімната {k+1}", 
                "dist_h": 5.0, "wall": "Цегла",
                "mags": [
                    {"name": "Розетки", "cable": "ВВГнг-п 3х2.5", "gofra": True, "dist_h": 5.0, "tail": 1.5, "route": "По стелі"},
                    {"name": "Освітлення", "cable": "ВВГнг-п 3х1.5", "gofra": True, "dist_h": 5.0, "tail": 1.5, "route": "По стелі"}
                ],
                "lines": [
                    {"cable": "ВВГнг-п 3х2.5", "route": "По стіні", "dist": total_area/num_rooms * 0.3/2, "h_p": 0.3, "cnt": int(total_area/num_rooms * 0.3), "conn_type": "Зірка"},
                    {"cable": "ВВГнг-п 3х1.5", "route": "По стіні", "dist": total_area/num_rooms * 0.1/2, "h_p": 1.2, "cnt": int(total_area/num_rooms * 0.1), "conn_type": "Зірка"}
                ]
            })
        st.success(f"Додано {num_rooms} кімнат! Розетки ~{total_area*0.3:.0f}, світло ~{total_area*0.1:.0f}")
        st.rerun()

    st.divider()
    st.header("🏪 Вибір магазину")
    
    shop_list = list(shop_presets.keys())
    current_shop = st.session_state.get('selected_shop', "Власний прайс")
    
    selected_shop_name = st.selectbox(
        "Оберіть магазин (ціни заповняться автоматично):", 
        shop_list, 
        index=shop_list.index(current_shop)
    )

    # ЛОГІКА АВТОЗАПОВНЕННЯ
    if selected_shop_name != current_shop:
        st.session_state.selected_shop = selected_shop_name
        preset_prices = shop_presets[selected_shop_name].copy()
        # Merge: keep custom prices where they exist
        for cab in st.session_state.cable_prices:
            if cab in preset_prices:
                preset_prices[cab] = st.session_state.cable_prices[cab]
        st.session_state.cable_prices = preset_prices
        st.rerun()

    st.subheader("💰 Актуальні ціни")
    
    # Автоматично створюємо інпути для ВСІХ кабелів, які є в пресеті магазину
    for cab_name, price in st.session_state.cable_prices.items():
        if cab_name != "гофра":
            st.session_state.cable_prices[cab_name] = st.number_input(
                f"{cab_name}, грн/м", 
                value=float(price),
                key=f"p_input_{cab_name}"
            )
    
    p_gofra = st.number_input(
        "Гофра ПВХ, грн/м", 
        value=float(st.session_state.cable_prices.get("гофра", 12.0)),
        key="p_input_gofra"
    )
    st.session_state.cable_prices["гофра"] = p_gofra

    st.divider()
    st.header("🛠️ Прайс на роботи")
    p_work_m = st.number_input("Прокладка кабелю (база), грн/м", value=40.0)
    p_work_box = st.number_input("Монтаж підрозетника, грн/шт", value=120.0)
    p_work_junc = st.number_input("Монтаж розп. коробки, грн/шт", value=250.0)
    p_work_shield = st.number_input("Збірка щита (за 1 модуль), грн", value=150.0)
    p_automat = st.number_input("Автомат 16A, грн/шт", value=120.0)
    
    st.divider()
    st.header("📐 Глобальні параметри")
    global_wall = st.selectbox("Глобальний матеріал стін", list(wall_factors.keys()), index=1)
    h_floor = st.number_input("Висота підлоги, м", value=0.0)
    h_ceiling = st.number_input("Макс. висота стелі, м", value=2.7)
    if h_ceiling < 2.0:
        st.warning("⚠️ Низька стеля! Перевірте розрахунки.")
    if any(sl.get('h_point', 0) > h_ceiling for sl in st.session_state.spec_lines):
        st.warning("⚠️ Висота приладу спецлінії > стелі!")
    h_shield = st.number_input("Висота встановлення щита, м", value=1.5)
    h_junc = st.number_input("Висота розп. коробок, м", value=2.5)
    global_margin = st.slider("Запас на повороти/вигини (%)", 5, 25, 10) / 100

st.title(f"⚡ PRO Electric Master v31.6")

def calc_v(start, end, r_type, ceil, track, h_floor=0.0):
    if r_type == "По стелі": return abs(ceil - start) + abs(ceil - end)
    elif r_type == "По підлозі": return (start - h_floor) + (end - h_floor)
    else: return abs(start - track) + abs(track - end)

# --- 5. СПЕЦІАЛЬНІ ЛІНІЇ ---
with st.expander("🔌 Спеціальні лінії (Прямі від щита до приладу)", expanded=False):
    if st.button("➕ Додати нову спецлінію"):
        st.session_state.spec_lines.append({
            "name": "Бойлер", "cable": "ВВГнг-п 3х2.5", "dist": 10.0, "h_point": 1.5, 
            "route": "По стелі", "route_h": 2.5, "tail": 1.5, "in_gofra": True
        })
    
    for i, sl in enumerate(st.session_state.spec_lines):
        c1, c2, c3, c4, c5 = st.columns([1.5, 1.5, 1, 1, 1])
        sl['name'] = c1.text_input(f"Назва приладу #{i+1}", sl['name'], key=f"sl_n_{i}")
        sl['cable'] = c2.selectbox("Марка кабелю", [c for c in st.session_state.cable_prices.keys() if c != "гофра"], key=f"sl_c_{i}")
        sl['dist'] = c3.number_input("L гориз., м", value=float(sl['dist']), key=f"sl_d_{i}")
        sl['h_point'] = c4.number_input("h точки, м", value=float(sl['h_point']), key=f"sl_h_{i}")
        sl['tail'] = c5.number_input("Хвіст (запас), м", value=float(sl.get('tail', 1.5)), key=f"sl_t_{i}")
        
        m1, m2, m3 = st.columns([1.5, 1.5, 1])
        sl['route'] = m1.selectbox("Тип траси кабелю", ["По стелі", "По підлозі", "По стіні"], key=f"sl_rt_{i}")
        if sl['route'] == "По стіні":
            sl['route_h'] = m2.number_input("Висота траси на стіні", value=float(sl.get('route_h', 2.5)), key=f"sl_rh_{i}")
        sl['in_gofra'] = m3.checkbox("Використати гофру", value=sl['in_gofra'], key=f"sl_g_{i}")
        if st.button(f"🗑️ Видалити лінію: {sl['name']}", key=f"sl_del_{i}"):
            st.session_state.spec_lines.pop(i); st.rerun()

# --- 6. КІМНАТИ ТА МАГІСТРАЛІ ---
with st.expander("🏠 Кімнати та Розподільчі коробки", expanded=True):
    if st.button("➕ Додати нову кімнату/вузол"):
        st.session_state.rooms.append({
            "name": f"Кімната {len(st.session_state.rooms)+1}", 
            "dist_h": 5.0, "wall": "Цегла",
            "mags": [
                {"name": "Розетки", "cable": "ВВГнг-п 3х2.5", "gofra": True, "tail": 1.5},
                {"name": "Освітлення", "cable": "ВВГнг-п 3х1.5", "gofra": True, "tail": 1.5},
                {"name": "Додаткова", "cable": "ВВГнг-п 3х2.5", "gofra": True, "tail": 1.5}
            ],
            "mag_route": "По стелі", "mag_h": 2.5,
            "lines": []
        })
    
    for i, r in enumerate(st.session_state.rooms):
        st.subheader(f"📍 {r['name']}")
        c1, c2, c3 = st.columns([2, 1, 1])
        r['name'] = c1.text_input("Назва приміщення", r['name'], key=f"rn_{i}")
        r['dist_h'] = c2.number_input("Гориз. відстань до щита, м", value=float(r['dist_h']), key=f"rdh_{i}")
        r['wall'] = c3.selectbox("Матеріал стін", list(wall_factors.keys()), key=f"rw_{i}")

        # Секція Магістралей (Кожна лінія тепер повністю автономна)
        st.caption("🚀 Магістральні лінії (Щит ➔ Коробка)")
        for mi, mag in enumerate(r['mags']):
            # Рядок 1: Основні дані та індивідуальна відстань
            mc1, mc2, mc3, mc4 = st.columns([1.5, 1.2, 1, 1])
            mag['name'] = mc1.text_input("Назва групи", mag['name'], key=f"mgn_{i}_{mi}")
            mag['cable'] = mc2.selectbox("Кабель", [c for c in st.session_state.cable_prices.keys() if c != "гофра"], key=f"mgc_{i}_{mi}")
            # Додаємо індивідуальну відстань для кожної магістралі
            mag['dist_h'] = mc3.number_input("Відстань до щита, м", value=float(mag.get('dist_h', r['dist_h'])), key=f"mgh_dist_{i}_{mi}")
            mag['tail'] = mc4.number_input("Запас (хвіст), м", value=float(mag.get('tail', 1.5)), key=f"mgt_{i}_{mi}")

            # Рядок 2: Налаштування траси та висоти
            ms1, ms2, ms3, ms4 = st.columns([1.5, 1.2, 1, 1])
            mag['route'] = ms1.selectbox("Тип траси", ["По стелі", "По підлозі", "По стіні"], key=f"mgrt_{i}_{mi}")
            
            # Додаємо вибір висоти прокладання для кожної магістралі індивідуально
            if mag['route'] == "По стіні":
                mag['route_h'] = ms2.number_input("Висота траси на стіні, м", value=float(mag.get('route_h', 2.5)), key=f"mgrh_{i}_{mi}")
            else:
                ms2.empty() # Залишаємо місце порожнім для збереження сітки
                
            mag['gofra'] = ms3.checkbox("Гофра", value=mag.get('gofra', True), key=f"mgg_{i}_{mi}")
            if ms4.button("❌ Видалити магістраль", key=f"mgd_{i}_{mi}"):
                r['mags'].pop(mi); st.rerun()
            st.markdown("<hr style='margin:10px 0; border:0.5px solid #30363D'>", unsafe_allow_html=True)

       # Секція Точок (Коробка ➔ Точки)
        st.caption("🔻 Лінії споживачів (Коробка ➔ Вимикач/Розетка ➔ Світильники)")
        for j, ln in enumerate(r['lines']):
            lc1, lc2, lc3, lc4, lc5, lc6 = st.columns([1.2, 1, 0.7, 0.7, 0.7, 0.5])
            
            ln['cable'] = lc1.selectbox("Кабель лінії", [c for c in st.session_state.cable_prices.keys() if c != "гофра"], key=f"l_c_{i}_{j}")
            ln['route'] = lc2.selectbox("Траса", ["По стіні", "По стелі", "По підлозі"], key=f"l_r_{i}_{j}")
            
            # Пояснення: для Зірки це середня відстань до КОЖНОЇ точки
            ln['dist'] = lc3.number_input("Відстань від коробки до точок, м", value=float(ln['dist']), key=f"l_d_{i}_{j}", help="Середня L від РК до кожної точки (для зірки).")
            ln['h_p'] = lc4.number_input("h точ., м", value=float(ln['h_p']), key=f"l_hp_{i}_{j}")
            ln['cnt'] = lc5.number_input("К-сть точок", value=int(ln.get('cnt', 1)), min_value=1, key=f"l_n_{i}_{j}")
            
            if lc6.button("🗑️ Видалити лінію", key=f"l_del_{i}_{j}"): 
                r['lines'].pop(j); st.rerun()
            
            # ВИБІР ТИПУ ПІДКЛЮЧЕННЯ (якщо точок більше 1)
            if ln['cnt'] > 1:
                sub_c1, sub_c2, sub_c3 = st.columns([1.5, 1.2, 1.5])
                ln['conn_type'] = sub_c1.selectbox("Тип підключення", ["Послідовно (Шлейф)", "Зірка (Рознесені)"], key=f"l_conn_{i}_{j}")
    
                if "Послідовно" in ln['conn_type']:
                    ln['dist_between'] = sub_c2.number_input("L між точками, м", value=float(ln.get('dist_between', 0.5)), key=f"l_db_{i}_{j}")
                    sub_c3.info("💡 Використовуйте для блоків розеток (шлейф).")
                else:
                    sub_c3.success("🎯 Кожна точка має свій дріт до РК.")

        col_btns = st.columns([1, 1])
        if col_btns[0].button(f"➕ Додати точку споживання", key=f"btn_add_ln_{i}"):
            r['lines'].append({"cable": "ВВГнг-п 3х2.5", "route": "По стіні", "dist": 2.0, "h_p": 0.3, "tail": 0.5, "cnt": 1})
            st.rerun()
            
        if col_btns[1].button(f"🗑️ Видалити приміщення повністю", key=f"btn_rm_rm_{i}"): 
            st.session_state.rooms.pop(i)
            st.rerun()
        st.divider()

        # --- 7. РОЗРАХУНОК ---
if st.button("🚀 ЗГЕНЕРУВАТИ ПОВНИЙ КОШТОРИС"):
    calc_details = {"Спецлінії": 0.0, "Магістралі": 0.0, "Точки": 0.0}
    res_cable = {n: 0.0 for n in st.session_state.cable_prices.keys() if n != "гофра"}
    res_gofra = 0.0
    sum_work_m = 0.0
    total_boxes = sum(ln.get('cnt', 0) for r in st.session_state.rooms for ln in r['lines']) + len(st.session_state.spec_lines)
    total_junc = len(st.session_state.rooms)
    
    # Спецлінії
    for sl in st.session_state.spec_lines:
        wf_spec = wall_factors[global_wall]
        v = calc_v(h_shield, sl['h_point'], sl['route'], h_ceiling, sl.get('route_h', h_ceiling), h_floor)
        l = (sl['dist'] + v) * (1 + global_margin) + sl['tail']
        
        if sl['cable'] in res_cable:
            res_cable[sl['cable']] += l
            calc_details["Спецлінії"] += l 
            if sl.get('in_gofra'): res_gofra += l
            sum_work_m += l * p_work_m * wf_spec 
            total_boxes += 1  # Прилад (endpoint)

    # Кімнати
    for r in st.session_state.rooms:
        wf = wall_factors[r['wall']]
        for mag in r['mags']:
            h_track = mag.get('route_h', h_ceiling) 
            v_m = calc_v(h_shield, h_junc, mag['route'], h_ceiling, h_track, h_floor)
            l_mag = (mag.get('dist_h', r['dist_h']) + v_m) * (1 + global_margin) + mag.get('tail', 1.5)
            
            if mag['cable'] in res_cable:
                res_cable[mag['cable']] += l_mag
                calc_details["Магістралі"] += l_mag
                if mag.get('gofra'): 
                    res_gofra += l_mag
                sum_work_m += l_mag * p_work_m * wf
                # НЕ додаємо total_boxes для магістралей (закінчуються на РК)
        
        for ln in r['lines']:
            v_l = calc_v(h_junc, ln['h_p'], ln['route'], h_ceiling, h_junc, h_floor)
            l_one_arm = (ln['dist'] + v_l) * (1 + global_margin) + 0.5
            
            conn_type = ln.get('conn_type', "Послідовно (Шлейф)")
            if ln['cnt'] <= 1:
                total_l_line = l_one_arm
            elif "Послідовно" in conn_type:
                dist_between = ln.get('dist_between', 0.5)
                l_between = (ln['cnt'] - 1) * (dist_between * (1 + global_margin) + 0.4)
                total_l_line = l_one_arm + l_between
            else:
                total_l_line = l_one_arm * ln['cnt']
            
            if ln['cable'] in res_cable:
                res_cable[ln['cable']] += total_l_line
                calc_details["Точки"] += total_l_line
                sum_work_m += total_l_line * p_work_m * wf
                total_boxes += ln['cnt']

    total_lines = len(st.session_state.spec_lines) + sum(len(r['mags']) + sum(len(ln) for ln in r['lines']) for r in st.session_state.rooms)
    total_shield_mods = max(4, total_lines // 2)
    total_automats = int(total_lines * 1.25) * p_automat  # 1.25 запас
    total_mat = sum(res_cable[n] * st.session_state.cable_prices[n] for n in res_cable) + (res_gofra * p_gofra) + total_automats
    total_work = sum_work_m + (total_boxes * p_work_box) + (total_junc * p_work_junc) + (total_shield_mods * p_work_shield)

    # --- 8. ВИВІД РЕЗУЛЬТАТІВ ---
    st.header("📋 Розгорнутий кошторис")
    
    # Секція 1: Деталізація по групах (Світло/Розетки/Спецлінії)
    with st.expander("📊 Детальний розподіл метражу за призначенням", expanded=True):
        cols = st.columns(len(calc_details))
        for idx, (label, value) in enumerate(calc_details.items()):
            cols[idx].metric(label, f"{round(value, 1)} м")

    col_res1, col_res2 = st.columns(2)
    
    with col_res1:
        st.subheader("📦 Матеріали (за марками)")
        for n, m in res_cable.items():
            if m > 0:
                price = st.session_state.cable_prices[n]
                st.write(f"• **{n}**: {round(m,1)} м.п. × {price} грн = `{round(m * price)} грн`")
        
        st.write(f"• **Гофра ПВХ**: {round(res_gofra,1)} м.п. × {p_gofra} грн = `{round(res_gofra * p_gofra)} грн`")
        st.markdown(f"### Разом за матеріали: `{round(total_mat)} грн`")
    
    with col_res2:
        st.subheader("🛠️ Монтажні роботи")
        st.write(f"• Прокладка кабелю (всі групи): `{round(sum_work_m)} грн`")
        st.write(f"• Монтаж підрозетників ({total_boxes} шт): `{total_boxes * p_work_box} грн`")
        st.write(f"• Монтаж розп. коробок ({total_junc} шт): `{total_junc * p_work_junc} грн`")
        st.write(f"• Автомати 16A (~{int(total_lines*1.25)} шт): `{total_automats} грн`")
        st.write(f"• Збірка щита (~{total_shield_mods} мод): `{total_shield_mods * p_work_shield} грн`")
        st.markdown(f"### Разом за роботу: `{round(total_work)} грн`")
        st.markdown(f"### **РОЗУМНІЙ ТОТАЛ (все включно): `{round(total_mat + total_work)} грн`**")

    st.divider()
    grand_total = total_mat + total_work
    st.markdown(f"## 🏁 ЗАГАЛЬНА ВАРТІСТЬ (все включно): :green[{round(grand_total)} грн]")

    # --- 9. ГЕНЕРАЦІЯ ЗВІТУ ДЛЯ КЛІЄНТА ---
    st.divider()
    st.subheader("📝 Звіт для клієнта")
    
    report_text = f"⚡ КОШТОРИС ЕЛЕКТРОМОНТАЖУ (PRO Electric Master)\n"
    report_text += f"-------------------------------------------\n"
    report_text += f"📍 Об'єкт: {len(st.session_state.rooms)} приміщень, {len(st.session_state.spec_lines)} спецліній\n\n"
    
    report_text += f"📦 МАТЕРІАЛИ:\n"
    for n, m in res_cable.items():
        if m > 0:
            report_text += f"- {n}: {round(m, 1)} м.п.\n"
    report_text += f"- Гофра ПВХ: {round(res_gofra, 1)} м.п.\n"
    report_text += f"💰 Всього за матеріали: {round(total_mat)} грн\n\n"
    
    report_text += f"🛠️ РОБОТИ:\n"
    report_text += f"- Монтаж кабелю: {round(sum_work_m)} грн\n"
    report_text += f"- Встановлення підрозетників: {total_boxes} шт.\n"
    report_text += f"- Встановлення РК: {total_junc} шт.\n"
    report_text += f"- Збірка щита: {total_shield_mods} мод.\n"
    report_text += f"💰 Всього за роботи: {round(total_work)} грн\n"
    
    report_text += f"-------------------------------------------\n"
    report_text += f"🏁 ЗАГАЛЬНА СУМА: {round(grand_total)} грн"
    
    st.text_area("Скопіюйте цей текст для клієнта:", value=report_text, height=300)

if st.button("🧹 Очистити всі дані"):
    st.session_state.rooms = []
    st.session_state.spec_lines = []
    if os.path.exists("electric_data.json"):
        os.remove("electric_data.json")
    st.rerun()

# Автоматичне збереження при будь-якій взаємодії
save_data()