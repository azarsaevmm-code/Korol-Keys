from pathlib import Path
import telebot
from telebot import types
import os
import json
import sqlite3
import os
print("RUN FILE:", os.path.abspath(__file__))




# =========================
# НАСТРОЙКИ
# =========================
TOKEN = "8240009779:AAGw7KTRxMtyIoaFTzdkTXJbLtKzPRI7Kq4"
bot = telebot.TeleBot(TOKEN, threaded=True, num_threads=4)

import hashlib
import urllib.parse

FK_MERCHANT_ID = "68764"
FK_SECRET1 = "YFdD1*Oz4!VJ$B@"
FK_CURRENCY = "RUB"

def create_fk_link(order_id: int, amount: int, desc: str):
    amount_str = f"{float(amount):.2f}"
    sign_str = f"{FK_MERCHANT_ID}:{amount_str}:{FK_SECRET1}:{FK_CURRENCY}:{order_id}"
    sign = hashlib.md5(sign_str.encode()).hexdigest()

    params = {
        "m": FK_MERCHANT_ID,
        "oa": amount_str,
        "currency": FK_CURRENCY,
        "o": str(order_id),
        "s": sign,
        "i": "42",          # СБП
        "us_desc": desc,
        "lang": "ru",
    }
    return "https://pay.fk.money/?" + urllib.parse.urlencode(params)

def init_db():
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_num INTEGER,
            user_id INTEGER,
            username TEXT,
            status TEXT,
            total INTEGER,
            method TEXT,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()





ASSETS_DIR = Path(__file__).parent / "assets"
SUPPORT_BANNER_PATH = ASSETS_DIR / "support_banner.png"
CHANNEL_BANNER_PATH = ASSETS_DIR / "channel_banner.png"
CHANNEL_URL = "https://t.me/KOROL_KEYS"
SUPPORT_URL = "https://t.me/KOROL_SUPPORT_OFFICIAL"
AGREEMENT_URL = "https://telegra.ph/Polzovatelskoe-soglashenie-Korol-Keys-Magazin-01-12"


# состояния
user_state = {}  # chat_id -> state

STATE_SUPPORT = "support"
STATE_MAIN = "main"
STATE_CATALOG = "catalog"
STATE_GAME = "game"
STATE_CATEGORY = "category"
STATE_DEVICE = "device"
STATE_PRODUCTS = "products"
BACK_BTN = "⬅️ Назад"

print("🔥 ЗАПУЩЕН НОВЫЙ КОД main.py 🔥")

ADMIN_ID = 7507209860

OWNER_ID = 7507209860  # ТВОЙ ЛИЧНЫЙ ID (НЕ username)
ADMIN_FILE = "admin.txt"


last_order = {}          # chat_id -> "Товар/срок"
waiting_receipt = set()  # chat_id, которые ждут чек
pending_users = {}
pending_total = {}   # chat_id -> сумма
pending_order_num = {}  # chat_id -> order_num
support_tickets = {}  
# ключ: message_id в чате админа
# значение: {"chat_id": user_chat_id, "user_id": user_id}





STATE_TOPUP_AMOUNT = "topup_amount"
STATE_TOPUP_CURRENCY = "topup_currency"
STATE_TOPUP_METHOD = "topup_method"

pending_topup = {}  # chat_id -> {"amount": int, "currency": str, "method": str, "invoice_id": str, "pay_url": str}



import json
import qrcode
from io import BytesIO

def send_qr_payment(chat_id: int, pay_url: str, caption: str):
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(pay_url)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    bio = BytesIO()
    bio.name = "pay_qr.png"
    img.save(bio, "PNG")
    bio.seek(0)

    bot.send_photo(chat_id, bio, caption=caption)


PROFILE_FILE = "profiles.json"

def load_profiles():
    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        return {}

def save_profiles(data: dict):
    with open(PROFILE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

profiles = load_profiles()

def get_profile(user_id: int) -> dict:
    uid = str(user_id)
    if uid not in profiles:
        profiles[uid] = {
            "balance": 0,
            "orders_count": 0,
            "orders_sum": 0
        }
        save_profiles(profiles)
    return profiles[uid]



# =========================
# КНОПКИ (клавиатуры)
# =========================


REVIEWS_URL = "https://t.me/Kor_key"

def ikb_reviews():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("Отзывы 💬", url=REVIEWS_URL))
    return kb

@bot.message_handler(func=lambda m: m.text == "⭐ Отзывы")
def handle_reviews(message):
    text = (
        "💬 Отзывы\n\n"
        ">>> Честные, настоящие и объективные отзывы.\n"
        "Также результаты игр с читами, мнения клиентов и многое другое!\n\n"
        "⬇️ Переходите по кнопке ниже!"
    )
    bot.send_message(message.chat.id, text, reply_markup=ikb_reviews(), disable_web_page_preview=True)


def ikb_catalog_inline():
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("PUBG MOBILE", callback_data="cat:pubg"))
    return kb


def ikb_profile():
    kb = types.InlineKeyboardMarkup(row_width=2)

    kb.add(
        types.InlineKeyboardButton("💳 Пополнить баланс", callback_data="profile_topup")
    )

    kb.add(
        types.InlineKeyboardButton("🎟 Купоны", callback_data="profile_coupons"),
        types.InlineKeyboardButton("💸 Вывод баланса", callback_data="profile_withdraw")
    )

    kb.add(
        types.InlineKeyboardButton("📜 История заказов", callback_data="profile_orders")
    )

    # 🔥 ВОТ ЭТА КНОПКА
    kb.add(
        types.InlineKeyboardButton("👥 Реферальная программа", callback_data="profile_referral")
    )

    kb.add(
        types.InlineKeyboardButton(
            "📄 Правила",
            url="https://telegra.ph/Polzovatelskoe-soglashenie-Korol-Keys-Magazin-01-12"
        )
    )

    return kb



MAIN_BTNS = [
    "📦 Каталог",
    "📣 Наш канал",
    "🛠 Тех.Поддержка",
    "👤 Профиль / Баланс",
    "❓ Как купить",
    "⭐ Отзывы",
]



def kb_admin():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("📊 Информация", "👥 Пользователи")
    kb.row("📦 Управление товарами")
    kb.row("📢 Управление рассылками")
    kb.row("🔍 Поиск заказа")
    kb.row("❌ Отмена")
    return kb



def kb_profile():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(types.KeyboardButton("Пополнить баланс"))
    kb.add(types.KeyboardButton("Купоны"), types.KeyboardButton("Вывод баланса"))
    kb.add(types.KeyboardButton("История заказов"))
    kb.add(types.KeyboardButton("Реферальная программа"))
    kb.add(types.KeyboardButton("Правила"))
    kb.add(types.KeyboardButton("🏠 В меню"))
    return kb



def kb_main():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        types.KeyboardButton("📦 Каталог"),
        types.KeyboardButton("📣 Наш канал"),
    )
    kb.add(
        types.KeyboardButton("🛠 Тех.Поддержка"),
        types.KeyboardButton("👤 Профиль / Баланс"),
    )
    kb.add(
        types.KeyboardButton("❓ Как купить"),
        types.KeyboardButton("⭐ Отзывы"),
    )
    return kb


def stick_menu(chat_id: int, text: str = "🏠 Меню:"):
    # “прибивает” главное меню вниз
    bot.send_message(chat_id, text, reply_markup=kb_main())


def ikb_topup_currencies():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("RUB ₽", callback_data="topcur:RUB"),
        types.InlineKeyboardButton("KZT ₸", callback_data="topcur:KZT"),
        types.InlineKeyboardButton("BYN Br", callback_data="topcur:BYN"),
        types.InlineKeyboardButton("UAH ₴", callback_data="topcur:UAH"),
    )
    kb.add(types.InlineKeyboardButton("CRYPTO BOT", callback_data="topcur:CRYPTO"))
    kb.add(types.InlineKeyboardButton("✖ Отмена", callback_data="topcancel"))
    return kb


def topup_reset(chat_id: int):
    pending_topup.pop(chat_id, None)
    user_state[chat_id] = STATE_MAIN


@bot.callback_query_handler(func=lambda c: c.data == "cat:pubg")
def cb_cat_pubg(call):
    bot.answer_callback_query(call.id)
    show_game(call.message)


@bot.callback_query_handler(func=lambda c: c.data == "topcancel")
def cb_topcancel(call):
    chat_id = call.message.chat.id
    topup_reset(chat_id)
    bot.answer_callback_query(call.id, "Отменено")
    # можно просто отредактировать сообщение
    try:
        bot.edit_message_text("❌ Пополнение отменено.", chat_id, call.message.message_id)
    except:
        bot.send_message(chat_id, "❌ Пополнение отменено.")

@bot.callback_query_handler(func=lambda c: c.data == "topcancelpay")
def cb_topcancelpay(call):
    chat_id = call.message.chat.id
    topup_reset(chat_id)
    bot.answer_callback_query(call.id, "Оплата отменена")
    try:
        bot.edit_message_text("❌ Оплата отменена.", chat_id, call.message.message_id)
    except:
        bot.send_message(chat_id, "❌ Оплата отменена.")

@bot.callback_query_handler(func=lambda c: c.data.startswith("topback:"))
def cb_topback(call):
    chat_id = call.message.chat.id
    what = call.data.split(":", 1)[1]
    bot.answer_callback_query(call.id)
    if what == "currency":
        user_state[chat_id] = STATE_TOPUP_CURRENCY
        bot.edit_message_text(
            "Выберите валюту:",
            chat_id=chat_id,
            message_id=call.message.message_id,
            reply_markup=ikb_topup_currencies()
        )


def ikb_topup_methods_rub():
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("СБП • QR", callback_data="topm:SBP_QR"))
    kb.add(types.InlineKeyboardButton("КАРТЫ • VISA/MIR", callback_data="topm:CARD"))
    kb.add(types.InlineKeyboardButton("← Назад", callback_data="topback:currency"))
    kb.add(types.InlineKeyboardButton("✖ Отмена", callback_data="topcancel"))
    return kb


def ikb_pay_link(pay_url: str):
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("Перейти к оплате", url=pay_url))
    kb.add(types.InlineKeyboardButton("Отмена оплаты", callback_data="topcancelpay"))
    return kb



def kb_catalog():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    kb.add(types.KeyboardButton("PUBG MOBILE"))
    kb.add(types.KeyboardButton(BACK_BTN))
    return kb


def kb_game_categories():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    kb.add(types.KeyboardButton("Приватный софт"))  # можешь переименовать
    kb.add(types.KeyboardButton(BACK_BTN))
    return kb

def kb_devices():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    kb.add(types.KeyboardButton("Android - БЕЗ РУТ"))
    kb.add(types.KeyboardButton("iOS - iPad - iPhone"))
    kb.add(types.KeyboardButton("Эмулятор (Gameloop)"))
    kb.add(types.KeyboardButton("Android - РУТ"))
    kb.add(types.KeyboardButton(BACK_BTN))
    return kb

def kb_products_android_no_root():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(types.KeyboardButton("Zolo ORIG"), types.KeyboardButton("Zolo KITAI"))
    kb.add(types.KeyboardButton("DV"), types.KeyboardButton("WOLF"))
    kb.add(types.KeyboardButton("Impact Mod"), types.KeyboardButton("KYBERMOD"))
    kb.add(types.KeyboardButton("X project"), types.KeyboardButton("Dexo"))
    kb.add(types.KeyboardButton("VOID HACK"))
    kb.add(types.KeyboardButton(BACK_BTN))
    return kb

def kb_products_ios():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(types.KeyboardButton("STAR"))
    kb.add(types.KeyboardButton(BACK_BTN))
    return kb


def kb_products_emu():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(types.KeyboardButton("CERBERUS BYPASS"), types.KeyboardButton("VOID BYPASS + RAGEHACK"))
    kb.add(types.KeyboardButton(BACK_BTN))
    return kb

def kb_products_android_root():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(types.KeyboardButton("SharpShuter"), types.KeyboardButton("KERNEL"))
    kb.add(types.KeyboardButton(BACK_BTN))
    return kb



def kb_finish():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(types.KeyboardButton("💳 Оплатить"))
    kb.add(types.KeyboardButton(BACK_BTN), types.KeyboardButton("🏠 В меню"))
    return kb


def kb_channel():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✅ Подписаться", url=CHANNEL_URL))
    return kb


# =========================
# УНИВЕРСАЛЬНО: ТОВАР -> СРОКИ -> ИТОГ
# =========================


PRODUCTS = {
    "Zolo ORIG": {
        "plans": ["1 Day", "3 Day", "7 Day", "14 Day", "30 Day", "60 Day"],
        "text": "Zolo ORIG\n\nВыберите срок ⬇️",
        "prices": {
            "1 Day": 169,
            "3 Day": 399,
            "7 Day": 799,
            "14 Day": 999,
            "30 Day": 1499,
            "60 Day": 1999
        }
    },

    "Zolo KITAI": {
        "plans": ["1 день"],
        "text": "Zolo KITAI\n\nВыберите срок ⬇️",
        "prices": {
            "1 день": 149
        }
    },

    "DV": {
        "plans": ["5 ЧАСОВ", "1 ДЕНЬ"],
        "text": "DV\n\nВыберите срок ⬇️",
        "prices": {
            "5 ЧАСОВ": 60,
            "1 ДЕНЬ": 150
        }
    },

    "WOLF": {
        "plans": ["1 ДЕНЬ"],
        "text": "WOLF\n\nВыберите срок ⬇️",
        "prices": {
            "1 ДЕНЬ": 159
        }
    },

    "Impact Mod": {
        "plans": ["1 Day"],
        "text": "Impact Mod\n\nВыберите срок ⬇️",
        "prices": {
            "1 Day": 150
        }
    },


    "KYBERMOD": {
        "plans": ["1 Day", "3 Days", "7 Days"],
        "text": "KYBERMOD\n\nВыберите срок ⬇️",
        "prices": {
            "1 Day": 100,
            "3 Days": 175,
            "7 Days": 300
        }
    },


    "X project": {
        "plans": ["1 Day"],
        "text": "X project\n\nВыберите срок ⬇️",
        "prices": {
            "1 Day": 160
        }
    },

    "Dexo": {
        "plans": ["1 Day"],
        "text": "Dexo\n\nВыберите срок ⬇️",
        "prices": {
            "1 Day": 169
        }
    },

    "VOID HACK": {
        "plans": ["6 часов", "8 часов", "12 часов", "1 день", "3 дня", "7 дней", "14 дней", "30 дней", "60 дней"],
        "text": "VOID HACK\n\nВыберите срок ⬇️",
        "prices": {
            "6 часов": 50,
            "8 часов": 75,
            "12 часов": 100,
            "1 день": 150,
            "3 дня": 350,
            "7 дней": 600,
            "14 дней": 850,
            "30 дней": 1150,
            "60 дней": 1450
        }
    },

    "STAR": {
        "plans": ["1 день"],
        "text": "STAR\n\nВыберите срок ⬇️",
        "prices": {
            "1 день": 199
        }
    },

    "CERBERUS BYPASS": {
        "plans": ["3 Часа","4 Часа","5 Часов","6 Часов","7 Часов","8 Часов","12 Часов","24 Часа","1 День","3 Дня","7 Дней","30 Дней","LIFETIME"],
        "text": "CERBERUS BYPASS\n\nВыберите срок ⬇️",
        "prices": {
            "3 Часа": 12,
            "4 Часа": 14,
            "5 Часов": 17,
            "6 Часов": 20,
            "7 Часов": 22,
            "8 Часов": 27,
            "12 Часов": 40,
            "24 Часа": 80,
            "3 Дня": 230,
            "7 Дней": 500,
            "30 Дней": 1200,
            "LIFETIME": 5000
        }
    },


    "VOID BYPASS + RAGEHACK": {
        "plans": ["3 ЧАСА", "4 ЧАСА", "5 ЧАСОВ", "6 ЧАСОВ", "8 ЧАСОВ", "12 ЧАСОВ", "1 ДЕНЬ", "3 ДНЯ", "7 ДНЕЙ", "14 ДНЕЙ", "30 ДНЕЙ", "60 ДНЕЙ"],
        "text": "VOID BYPASS + RAGEHACK\n\nВыберите срок ⬇️",
        "prices": {
            "3 ЧАСА": 9,
            "4 ЧАСА": 12,
            "5 ЧАСОВ": 14,
            "6 ЧАСОВ": 18,
            "8 ЧАСОВ": 24,
            "12 ЧАСОВ": 36,
            "1 ДЕНЬ": 60,
            "3 ДНЯ": 160,
            "7 ДНЕЙ": 370,
            "14 ДНЕЙ": 600,
            "30 ДНЕЙ": 1050,
            "60 ДНЕЙ": 1800,
        }
    },



    "SharpShuter": {
        "plans": ["1 день"],
        "text": "SharpShuter\n\nВыберите срок ⬇️",
        "prices": {"1 день": 190}

    },
    "KERNEL": {
        "plans": ["1 день"],
        "text": "KERNEL\n\nВыберите срок ⬇️",
        "prices": {"1 день": 190}
    },

}


def kb_plans(product_name: str):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    for p in PRODUCTS[product_name]["plans"]:
        kb.add(types.KeyboardButton(f"{product_name} {p}"))
    kb.add(types.KeyboardButton(BACK_BTN))
    return kb

# =========================
# УТИЛИТЫ
# =========================


@bot.callback_query_handler(func=lambda c: c.data == "topcancel")
def cb_topcancel(call):
    chat_id = call.message.chat.id
    pending_topup.pop(chat_id, None)
    set_state(call.message, STATE_MAIN)
    bot.answer_callback_query(call.id, "Отменено")
    bot.send_message(chat_id, "❌ Пополнение отменено.", reply_markup=kb_main())


@bot.callback_query_handler(func=lambda c: c.data.startswith("topback:"))
def cb_topback(call):
    chat_id = call.message.chat.id
    where = call.data.split(":", 1)[1]

    if where == "currency":
        set_state(call.message, STATE_TOPUP_CURRENCY)
        bot.edit_message_text(
            "Выберите валюту:",
            chat_id=chat_id,
            message_id=call.message.message_id,
            reply_markup=ikb_topup_currencies()
        )
    bot.answer_callback_query(call.id)


def get_referral_link(user_id: int) -> str:
    return f"https://t.me/{bot.get_me().username}?start=ref{user_id}"


def set_state(message, state: str):
    user_state[message.chat.id] = state

def get_state(message) -> str:
    return user_state.get(message.chat.id, STATE_MAIN)

def go_back(message):
    st = get_state(message)

    if st == STATE_CATALOG:
        show_main(message)
        return

    if st == STATE_CATEGORY:
        show_game(message)
        return

    if st == STATE_DEVICE:
        show_category(message)   # назад с устройств -> к категориям
        return

    if st == STATE_PRODUCTS:
        show_device(message)     # назад с продуктов -> к устройствам
        return

    if st.startswith("product:"):
        show_products(message)   # назад со сроков -> к продуктам
        return

    show_main(message)
    return


@bot.message_handler(func=lambda m: m.text in MAIN_BTNS)
def handle_main_router(message):
    t = (message.text or "").strip()

    # если был режим поддержки — выходим из него
    set_state(message, STATE_MAIN)

    if t == "📦 Каталог":
        show_catalog(message)  # или handle_catalog(message), если у тебя есть handle_catalog
        return

    if t == "📣 Наш канал":
        handle_channel(message)
        return

    if t == "🛠 Тех.Поддержка":
        handle_support(message)
        return

    if t == "👤 Профиль / Баланс":
        handle_profile(message)
        return

    if t == "❓ Как купить":
        bot.send_message(message.chat.id, "ℹ️ Инструкция (в разработке)", reply_markup=kb_main())
        return

    if t == "⭐ Отзывы":
        handle_reviews(message)
        return


@bot.message_handler(func=lambda m: m.text in ["Android - БЕЗ РУТ", "iOS - iPad - iPhone", "Эмулятор (Gameloop)", "Android - РУТ"])
def handle_device_router(message):
    t = (message.text or "").strip()

    if t == "Android - БЕЗ РУТ":
        show_products(message)
        return
    if t == "iOS - iPad - iPhone":
        show_products_ios(message)
        return
    if t == "Эмулятор (Gameloop)":
        show_products_emu(message)
        return
    if t == "Android - РУТ":
        show_products_android_root(message)
        return


# =========================
# ПОКАЗ ЭКРАНОВ
# =========================


def show_game(message):
    set_state(message, STATE_GAME)
    caption = "PUBG MOBILE\nВыберите категорию ⬇️"
    bot.send_message(message.chat.id, caption, reply_markup=kb_game_categories())


def get_users_count():
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    count = cur.fetchone()[0]
    conn.close()
    return count



def show_main(message):
    set_state(message, STATE_MAIN)
    bot.send_message(message.chat.id, "Главное меню:", reply_markup=kb_main())

def show_catalog(message):
    set_state(message, STATE_CATALOG)
    bot.send_message(message.chat.id, "Выберите вашу игру ⬇️", reply_markup=ikb_catalog_inline())

def show_category(message):
    set_state(message, STATE_CATEGORY)
    bot.send_message(message.chat.id, "Выберите категорию ⬇️", reply_markup=kb_game_categories())

def show_device(message):
    set_state(message, STATE_DEVICE)
    bot.send_message(message.chat.id, "Выберите ваше устройство ⬇️", reply_markup=kb_devices())


def show_products(message):
    set_state(message, STATE_PRODUCTS)
    bot.send_message(message.chat.id, "Выберите продукт ⬇️", reply_markup=kb_products_android_no_root())

def show_product(message, product_name: str):
    set_state(message, f"product:{product_name}")
    bot.send_message(message.chat.id, PRODUCTS[product_name]["text"], reply_markup=kb_plans(product_name))


def show_products_ios(message):
    set_state(message, STATE_PRODUCTS)
    bot.send_message(message.chat.id, "Выберите продукт ⬇️", reply_markup=kb_products_ios())


def show_products_emu(message):
    set_state(message, STATE_PRODUCTS)
    bot.send_message(message.chat.id, "Выберите продукт ⬇️", reply_markup=kb_products_emu())

def show_products_android_root(message):
    set_state(message, STATE_PRODUCTS)
    bot.send_message(message.chat.id, "Выберите продукт ⬇️", reply_markup=kb_products_android_root())



# =========================
# ХЕНДЛЕРЫ
# =========================


import math
from datetime import datetime

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M")

def add_order(user_id, username, total, method, status="Оплачен"):
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    # красивый номер заказа (чтобы был похож на #3359....)
    order_num = int(datetime.now().strftime("%d%H%M%S"))

    cur.execute("""
        INSERT INTO orders (order_num, user_id, username, status, total, method, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (order_num, user_id, username, status, int(total), method, now_str()))

    conn.commit()
    conn.close()
    return order_num

def get_orders_count(user_id):
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM orders WHERE user_id=?", (user_id,))
    c = cur.fetchone()[0]
    conn.close()
    return c

def get_orders_page(user_id, page, per_page=3):
    page = max(1, int(page))
    offset = (page - 1) * per_page

    conn = sqlite3.connect("database.db")
    cur = conn.cursor()
    cur.execute("""
        SELECT order_num, created_at, status, total, method
        FROM orders
        WHERE user_id=?
        ORDER BY id DESC
        LIMIT ? OFFSET ?
    """, (user_id, per_page, offset))
    rows = cur.fetchall()
    conn.close()
    return rows


def show_orders(message, page=1):
    user_id = message.from_user.id
    per_page = 3

    total = get_orders_count(user_id)
    pages = max(1, math.ceil(total / per_page))
    page = max(1, min(int(page), pages))

    orders = get_orders_page(user_id, page, per_page=per_page)

    text_lines = [f"Всего у Вас заказов: {total}", "—" * 18, ""]
    for order_num, created_at, status, total_sum, method in orders:
        text_lines += [
            f"💡 Заказ #{order_num}",
            f"🕒 Время заказа: {created_at}",
            f"✅ Статус заказа: {status}",
            f"💰 Итоговая сумма: {total_sum} ₽",
            f"💳 Способ оплаты: {method}",
            "—" * 18,
            ""
        ]

    text_lines.append(f"Страница {page} из {pages}")
    bot.send_message(message.chat.id, "\n".join(text_lines))



def get_order_by_num(user_id, order_num):
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()
    cur.execute("""
        SELECT order_num, created_at, status, total, method
        FROM orders
        WHERE user_id=? AND order_num=?
        LIMIT 1
    """, (user_id, order_num))
    row = cur.fetchone()
    conn.close()
    return row



@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.from_user.id != ADMIN_ID:
        return

    users = get_users_count()

    text = (
        "ℹ️ Информация:\n\n"
        "🤖 Бот: KorolKeyBot\n"
        "💰 Валюта: RUB\n\n"
        f"👥 Пользователей: {users}\n"
    )

    bot.send_message(
        message.chat.id,
        text,
        reply_markup=kb_admin()
    )


@bot.message_handler(func=lambda m: m.from_user and m.from_user.id == ADMIN_ID and m.text and m.text.startswith("/to "))
def admin_to_user(message):
    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        bot.send_message(message.chat.id, "Пример: /to 8190161163 Привет, чем помочь?")
        return

    uid = parts[1]
    text = parts[2]

    if not uid.isdigit():
        bot.send_message(message.chat.id, "❌ User ID должен быть числом.")
        return

    user_id = int(uid)
    try:
        bot.send_message(user_id, "🛠 Ответ поддержки:\n" + text)
        bot.send_message(message.chat.id, "✅ Отправлено.")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Не смог отправить. Возможно, пользователь не нажал /start.\n{e}")



@bot.message_handler(func=lambda m: m.text == "📦 Управление товарами")
def admin_products(message):
    if message.from_user.id != ADMIN_ID:
        return
    bot.send_message(message.chat.id, "📦 Управление товарами\n\n(в разработке)", reply_markup=kb_admin())


@bot.message_handler(func=lambda m: m.text == "📢 Управление рассылками")
def admin_broadcasts(message):
    if message.from_user.id != ADMIN_ID:
        return
    bot.send_message(message.chat.id, "📢 Управление рассылками\n\n(в разработке)", reply_markup=kb_admin())


@bot.message_handler(func=lambda m: m.text == "🔍 Поиск заказа")
def admin_search_order(message):
    if message.from_user.id != ADMIN_ID:
        return
    bot.send_message(message.chat.id, "🔍 Поиск заказа\n\n(в разработке)", reply_markup=kb_admin())


@bot.message_handler(func=lambda m: m.text == "❌ Отмена")
def admin_cancel(message):
    if message.from_user.id != ADMIN_ID:
        return
    show_main(message)



@bot.message_handler(func=lambda m: m.text == "❌ Отмена")
def admin_exit(message):
    if message.from_user.id != ADMIN_ID:
        return

    show_main(message)


@bot.message_handler(func=lambda m: m.text == "👥 Пользователи")
def admin_users(message):
    if message.from_user.id != ADMIN_ID:
        return

    bot.send_message(
        message.chat.id,
        "👥 Управление пользователями\n\n(в разработке)",
        reply_markup=kb_admin()
    )



@bot.message_handler(func=lambda m: m.text == "📊 Информация")
def admin_info(message):
    if message.from_user.id != ADMIN_ID:
        return

    users = get_users_count()

    bot.send_message(
        message.chat.id,
        f"ℹ️ Главная информация\n\n"
        f"👥 Пользователей: {users}\n",
        reply_markup=kb_admin()
    )


@bot.message_handler(commands=["admin"])
def admin_panel(message):
    if message.from_user.id != ADMIN_ID:
        return

    users = get_users_count()

    text = (
        "ℹ️ Информация:\n\n"
        "🤖 Бот: KorolKeyBot\n"
        "💰 Валюта: RUB\n\n"
        f"👥 Пользователей: {users}\n"
    )

    bot.send_message(
        message.chat.id,
        text,
        reply_markup=kb_admin()
    )



AGREEMENT_URL = "https://telegra.ph/Polzovatelskoe-soglashenie-Korol-Keys-Magazin-01-12"

@bot.message_handler(commands=['start'])
def handle_start(message):
    user_id = message.from_user.id
    username = message.from_user.username

    # достаём аргумент после /start (например: /start ref7507209860)
    args = (message.text or "").split(maxsplit=1)
    referrer_id = None
    if len(args) > 1:
        payload = args[1].strip()  # то, что после /start
        if payload.startswith("ref"):
            num = payload.replace("ref", "", 1).strip()
            if num.isdigit():
                referrer_id = int(num)

    # твоя логика регистрации
    is_new = register_user(user_id, username)

    # тут позже можно обработать реферала (например: только если is_new и referrer_id != user_id)
    # if is_new and referrer_id and referrer_id != user_id:
    #     save_referral(user_id, referrer_id)

    if is_new:
        uname = f"@{username}" if username else "без username"
        bot.send_message(ADMIN_ID, f"👤 Зарегистрирован новый пользователь: {uname}")

    text = (
        "Спасибо, что решили воспользоваться нашим сервисом.\n"
        "━━━━━━━━━━━\n"
        "Если у вас есть вопросы или проблемы с товаром купленным в нашем боте то напишите нам в поддержку, "
        "найти ее вы можете по кнопке «👨🏻‍💻 Тех.Поддержка» так же большинство ответов на ваши вопросы есть "
        "в статье по кнопке «❓Как купить»\n\n"
        "📝 Перед началом использования бота пожалуйста, ознакомьтесь с "
        f"<a href=\"{AGREEMENT_URL}\">Пользовательским соглашением</a>"
    )

    set_state(message, STATE_MAIN)
    bot.send_message(
        message.chat.id,
        text,
        parse_mode="HTML",
        disable_web_page_preview=True,
        reply_markup=kb_main()
    )



@bot.message_handler(func=lambda m: m.text == "Правила")
def handle_rules(message):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("📄 Открыть правила", url=AGREEMENT_URL))

    bot.send_message(
        message.chat.id,
        "📄 Правила / Пользовательское соглашение:",
        reply_markup=kb,
        disable_web_page_preview=True
    )




@bot.message_handler(
    func=lambda m: (m.from_user and m.from_user.id == ADMIN_ID and m.reply_to_message is not None),
    content_types=['text','photo','document','video','voice','audio','sticker']
)
def admin_reply_to_user(message):
    replied_id = message.reply_to_message.message_id
    user_chat_id = pending_users.get(replied_id)
    if not user_chat_id:
        bot.send_message(message.chat.id, "⚠️ Это не ответ на обращение из поддержки.")
        return

    try:
        if message.content_type == "text":
            bot.send_message(user_chat_id, "🛠 Ответ поддержки:\n\n" + message.text)
        else:
            bot.copy_message(user_chat_id, message.chat.id, message.message_id)

        bot.send_message(message.chat.id, "✅ Ответ отправлен пользователю.")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Не смог отправить ответ: {e}")


def register_user(user_id, username):
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()

    cur.execute("SELECT id FROM users WHERE id = ?", (user_id,))
    exists = cur.fetchone()

    if not exists:
        cur.execute(
            "INSERT INTO users (id, username) VALUES (?, ?)",
            (user_id, username)
        )
        conn.commit()
        conn.close()
        return True  # новый пользователь

    conn.close()
    return False  # уже был


def get_last_users(limit=10):
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()
    cur.execute(
        "SELECT id, username FROM users ORDER BY rowid DESC LIMIT ?",
        (limit,)
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def notify_admin_purchase(order_id, user_id, username, product, price, method):
    uname = f"@{username}" if username else "без username"

    text = (
        "🛒 Уведомление о покупке в боте:\n\n"
        f"📦 Товар: {product}\n"
        f"💰 Цена: {price} ₽\n"
        f"🆔 Заказ: {order_id}\n"
        f"👤 Покупатель: {uname}\n"
        f"🆔 ID: {user_id}\n"
        f"💳 Способ оплаты: {method}"
    )

    bot.send_message(ADMIN_ID, text)




@bot.message_handler(func=lambda m: get_state(m) == STATE_TOPUP_AMOUNT and m.text)
def handle_topup_amount(message):
    t = (message.text or "").strip()

    # ✅ если нажали кнопки меню — НЕ ругаемся "Введите число"
    if t in MAIN_BTNS:
        handle_main_router(message)  # откроет нужный раздел
        return


    # ✅ назад / в меню
    if t in [BACK_BTN, "Назад", "< Назад"]:
        set_state(message, STATE_MAIN)
        bot.send_message(message.chat.id, "Главное меню:", reply_markup=kb_main())
        return
    if t in ["🏠 В меню", "В меню"]:
        set_state(message, STATE_MAIN)
        bot.send_message(message.chat.id, "Главное меню:", reply_markup=kb_main())
        return

    # ✅ принимаем только число
    if not t.isdigit():
        bot.send_message(message.chat.id, "❌ Введите число, например: 500", reply_markup=kb_main())
        return

    amount = int(t)
    if amount < 50 or amount > 10_000_000:
        bot.send_message(message.chat.id, "❌ Сумма должна быть от 50 до 10 000 000", reply_markup=kb_main())
        return

    pending_topup[message.chat.id] = {"amount": amount}
    set_state(message, STATE_TOPUP_CURRENCY)

    bot.send_message(
        message.chat.id,
        f"✅ Сумма {amount} принята.\n\nВыберите валюту:",
        reply_markup=ikb_topup_currencies()
    )


@bot.message_handler(func=lambda m: m.text == "🏠 В меню")
def handle_to_menu(message):
    set_state(message, STATE_MAIN)
    bot.send_message(message.chat.id, "Главное меню:", reply_markup=kb_main())



def kb_support_chat():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(types.KeyboardButton("⬅️ Назад"), types.KeyboardButton("🏠 В меню"))
    return kb

@bot.message_handler(func=lambda m: m.text == "🛠 Тех.Поддержка")
def handle_support(message):
    set_state(message, STATE_SUPPORT)

    text = (
        "🛠 Техподдержка\n\n"
        "✍️ Напишите вашу проблему ПРЯМО ЗДЕСЬ в этом чате следующим сообщением.\n"
        "✅ Лучше одним сообщением.\n"
        "📎 Можно прикрепить фото/видео/файл.\n\n"
        "⏳ Мы ответим в порядке очереди."
    )

    # меню НЕ пропадает — оставляем kb_main()
    if SUPPORT_BANNER_PATH.exists():
        with open(SUPPORT_BANNER_PATH, "rb") as f:
            bot.send_photo(message.chat.id, f, caption=text, reply_markup=kb_main())
    else:
        bot.send_message(message.chat.id, text, reply_markup=kb_main())


@bot.message_handler(func=lambda m: get_state(m) == STATE_SUPPORT,
                     content_types=["text", "photo", "document", "video", "voice"])
def support_forward(message):
    # ✅ если нажали кнопки меню — НЕ слать админу, а открыть нужный раздел
    if message.content_type == "text":
        t = (message.text or "").strip()

        # "Назад" — реально назад
        if t in [BACK_BTN, "Назад", "< Назад"]:
            go_back(message)
            return

        # "В меню" — реально в меню
        if t in ["🏠 В меню", "В меню"]:
            set_state(message, STATE_MAIN)
            bot.send_message(message.chat.id, "Главное меню:", reply_markup=kb_main())
            return

        # любые кнопки главного меню — выйти из поддержки и открыть то, что нажали
        if t in MAIN_BTNS:
            handle_main_router(message)
            return

    # если это НЕ кнопка меню — тогда это обращение в поддержку
    if ADMIN_ID is None:
        bot.send_message(message.chat.id, "❌ Админ не установлен.")
        set_state(message, STATE_MAIN)
        return

    user = message.from_user
    full_name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "без имени"
    username = f"@{user.username}" if user.username else "нет"
    profile_link = f"tg://user?id={user.id}"

    head = (
        "🛠 НОВОЕ ОБРАЩЕНИЕ В ПОДДЕРЖКУ\n\n"
        f"👤 Имя: {full_name}\n"
        f"🔗 Username: {username}\n"
        f"🆔 User ID: {user.id}\n"
        f"💬 Chat ID: {message.chat.id}\n"
        f"🔗 Профиль: {profile_link}\n\n"
        "📩 Сообщение ниже ⬇️"
    )
    bot.send_message(ADMIN_ID, head)

    fwd = bot.forward_message(ADMIN_ID, message.chat.id, message.message_id)
    pending_users[fwd.message_id] = message.chat.id

    bot.send_message(message.chat.id, "✅ Отправлено в поддержку. Ожидайте ответа.", reply_markup=kb_main())



@bot.message_handler(func=lambda m: m.text == "📣 Наш канал")
def handle_channel(message):
    text = ">>>Хочешь быть в курсе последних обновлений?\n\n- Тогда подписывайся на наш телеграмм канал ниже по кнопке"

    if CHANNEL_BANNER_PATH.exists():
        with open(CHANNEL_BANNER_PATH, "rb") as f:
            bot.send_photo(message.chat.id, f, caption=text, reply_markup=kb_channel())
    else:
        bot.send_message(message.chat.id, text, reply_markup=kb_channel())


@bot.message_handler(func=lambda m: m.text in ["👤 Профиль / Баланс", "Профиль / Баланс"])
def handle_profile(message):
    p = get_profile(message.from_user.id)
    username = f"@{message.from_user.username}" if message.from_user.username else "нет"

    text = (
        f"Ваш ID: {message.from_user.id}\n"
        f"Пользователь: {username}\n\n"
        f"Количество заказов: {p['orders_count']}\n"
        f"Общая сумма заказов: {p['orders_sum']} ₽\n\n"
        f"{p['balance']} RUB — Ваш баланс"
    )

    bot.send_message(message.chat.id, text, reply_markup=ikb_profile())



@bot.message_handler(func=lambda m: m.text == "История заказов")
def history_orders_btn(message):
    show_orders(message, page=1)



@bot.message_handler(func=lambda m: m.text in [BACK_BTN, "< Назад", "Назад"])
def handle_back(message):
    go_back(message)
    return

@bot.message_handler(func=lambda m: m.text in ["📦 Каталог", "Каталог"])
def handle_catalog(message):
    show_catalog(message)
    return

@bot.message_handler(func=lambda m: m.text == "PUBG MOBILE")
def handle_pubg(message):
    show_game(message)
    return


def show_catalog(message):
    set_state(message, STATE_CATALOG)
    bot.send_message(
        message.chat.id,
        "Выберите вашу игру ⬇️",
        reply_markup=ikb_catalog_inline()
    )


@bot.message_handler(func=lambda m: m.text == "Приватный софт")
def handle_category(message):
    show_device(message)
    return

@bot.message_handler(func=lambda m: m.text == "Android - БЕЗ РУТ")
def handle_android_no_root(message):
    show_products(message)
    return

@bot.message_handler(func=lambda m: m.text == "iOS - iPad - iPhone")
def handle_ios(message):
    show_products_ios(message)
    return

@bot.message_handler(func=lambda m: m.text == "Android - РУТ")
def handle_android_root(message):
    show_products_android_root(message)
    return


@bot.message_handler(func=lambda m: m.text == "Эмулятор (Gameloop)")
def handle_emu(message):
    show_products_emu(message)
    return


# Выбор товара

@bot.message_handler(func=lambda m: m.text and m.text.strip() in PRODUCTS)
def handle_product_pick(message):
    name = message.text.strip()
    show_product(message, name)


# Выбор срока (кнопки вида: "<товар> <срок>")
@bot.message_handler(func=lambda m: m.text and any(m.text.startswith(name + " ") for name in PRODUCTS.keys()))
def handle_plan_pick(message):
    text = message.text.strip()

    # находим, какой товар выбрали (лучше брать самый длинный ключ)
    product_name = next(
        (name for name in sorted(PRODUCTS.keys(), key=len, reverse=True)
         if text.startswith(name + " ")),
        None
    )

    if not product_name:
        bot.send_message(message.chat.id, "⚠ Не смог определить товар.")
        return

    plan = text[len(product_name) + 1:]  # всё после "<товар> "

    price = PRODUCTS[product_name].get("prices", {}).get(plan)
    if price is None:
        bot.send_message(message.chat.id, "⚠ Цена для этого срока не задана. Напиши администратору.")
        return

    # ✅ сохраняем сумму и заказ
    pending_total[message.chat.id] = price
    last_order[message.chat.id] = f"{product_name} | {plan} | {price}₽"

    msg = (
        "✅ Заказ оформлен\n\n"
        f"📦 Товар: {product_name}\n"
        f"⏳ Срок: {plan}\n"
        f"💰 Цена: {price}₽\n\n"
        "Для продолжения выберите действие 👇"
    )
    bot.send_message(message.chat.id, msg, reply_markup=kb_finish())

    
# ✅ ВСТАВЬ ВОТ ТУТ (ПЕРЕД print и polling)

@bot.message_handler(func=lambda m: m.text == "💳 Оплатить")
def handle_pay(message):
    chat_id = message.chat.id

    price = pending_total.get(chat_id)
    if not price:
        bot.send_message(chat_id, "⚠️ Сначала выберите товар и срок.", reply_markup=kb_main())
        return

    # создаём заказ в БД
    order_num = add_order(
        user_id=message.from_user.id,
        username=message.from_user.username,
        total=price,
        method="FK",
        status="Ожидание оплаты"
    )

    pay_url = create_fk_link(order_num, price, "KorolKeys")

    caption = (
        f"💳 Оплата заказа #{order_num}\n\n"
        f"Сумма: {price} ₽\n\n"
        f"Сканируйте QR и оплатите."
    )

    send_qr_payment(chat_id, pay_url, caption)
    bot.send_message(chat_id, "После оплаты просто дождитесь подтверждения ✅", reply_markup=kb_finish())

@bot.message_handler(func=lambda m: m.text and any(x in m.text for x in ["✅ Я оплатил", "Я оплатил", "Я оплатил✅"]))
def handle_paid(message):
    print(f"[DEBUG] Получено сообщение: {repr(message.text)}")  # Лог для отладки

    # Нормализуем текст, чтобы ловить любые варианты кнопки
    text = message.text.replace("✅", "").replace("💳", "").strip().lower()
    if "оплат" not in text:
        return

    # Проверяем, есть ли сумма
    price = pending_total.get(message.chat.id)
    if not price:
        bot.send_message(
            message.chat.id,
            "⚠ Ошибка: не удалось найти активный заказ.\n"
            "Пожалуйста, оформите заказ заново."
        )
        return

    # Отмечаем, что ждём чек
    waiting_receipt.add(message.chat.id)

    # Создаём заказ
    order_num = add_order(
        user_id=message.from_user.id,
        username=message.from_user.username,
        total=price,
        method="CARD",
        status="На проверке"
    )
    pending_order_num[message.chat.id] = order_num

    bot.send_message(
        message.chat.id,
        f"📩 Пришли чек/скрин оплаты (фото или файл).\n🧾 Заказ #{order_num}"
    )



@bot.message_handler(content_types=['photo', 'document'])
def handle_receipt_files(message):
    if message.chat.id not in waiting_receipt:
        return

    waiting_receipt.discard(message.chat.id)

    if ADMIN_ID is None:
        bot.send_message(message.chat.id, "❌ Админ не установлен.")
        return

    user = message.from_user
    full_name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "без имени"
    username = f"@{user.username}" if user.username else "нет"
    profile_link = f"tg://user?id={user.id}"



    info_text = (
        "🧾 ПРИШЁЛ ЧЕК\n\n"
        f"👤 От: {full_name}\n"
        f"🔗 Username: {username}\n"
        f"🆔 User ID: {user.id}\n"
        f"💬 Chat ID: {message.chat.id}\n"
    )

    order_num = pending_order_num.get(message.chat.id)
    if not order_num:
        bot.send_message(message.chat.id, "⚠ Не нашёл номер заказа. Нажми сначала ✅ Я оплатил.")
        return

    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("✅ Подтвердить", callback_data=f"order_ok:{order_num}"),
        types.InlineKeyboardButton("❌ Отклонить", callback_data=f"order_bad:{order_num}")
    )

    admin_msg = bot.send_message(
        ADMIN_ID,
        info_text + f"\n🧾 Заказ #{order_num}",
        reply_markup=kb
    )

    pending_users[admin_msg.message_id] = message.chat.id
    bot.forward_message(ADMIN_ID, message.chat.id, message.message_id)

    bot.send_message(
        message.chat.id,
        "✅ Чек отправлен администратору. Ожидай подтверждения.",
        reply_markup=kb_finish()
    )


@bot.message_handler(commands=["setadmin"])
def cmd_setadmin(message):
    global ADMIN_ID

    # ✅ проверяем КТО написал команду (а не чат)
    if message.from_user.id != OWNER_ID:
        bot.send_message(message.chat.id, "❌ У тебя нет прав.")
        return

    # (по желанию) запретить назначать админа в группах:
    # if message.chat.type != "private":
    #     bot.send_message(message.chat.id, "❌ Напиши /setadmin в ЛС боту.")
    #     return

    ADMIN_ID = message.chat.id
    with open(ADMIN_FILE, "w", encoding="utf-8") as f:
        f.write(str(ADMIN_ID))

    bot.send_message(message.chat.id, f"✅ Админ сохранён: {ADMIN_ID}")


@bot.message_handler(commands=["resetadmin"])
def cmd_resetadmin(message):
    global ADMIN_ID

    if message.from_user.id != OWNER_ID:
        bot.send_message(message.chat.id, "❌ У тебя нет прав.")
        return

    ADMIN_ID = None
    try:
        import os
        if os.path.exists(ADMIN_FILE):
            os.remove(ADMIN_FILE)
    except Exception as e:
        bot.send_message(message.chat.id, f"⚠️ Не смог удалить admin.txt: {e}")
        return

    bot.send_message(message.chat.id, "✅ Админ сброшен. Назначь заново через /setadmin.")


@bot.message_handler(commands=["whoadmin"])
def cmd_whoadmin(message):
    bot.send_message(message.chat.id, f"👑 ADMIN_ID = {ADMIN_ID}")


@bot.callback_query_handler(func=lambda c: c.data == "profile_topup")
def cb_profile_topup(call):
    set_state(call.message, STATE_TOPUP_AMOUNT)
    bot.answer_callback_query(call.id)
    bot.send_message(
        call.message.chat.id,
        "💳 Пополнение баланса\n"
        "Оплачивать любые товары в удобное время, вне зависимости от платежной системы.\n"
        "- Напишите в ответ сумму на которую хотите пополнить баланс:",
        reply_markup=kb_main()
    )


@bot.callback_query_handler(func=lambda c: c.data == "profile_referral")
def cb_profile_referral(call):
    bot.answer_callback_query(call.id)

    user_id = call.from_user.id
    ref_link = get_referral_link(user_id)

    text = (
        "👥 Реферальная программа\n\n"
        "💰 Сколько можно заработать?\n"
        "За реферала: 15%\n"
        "━━━━━━━━━━━━━━\n"
        "📊 Статистика\n"
        "Всего заработано: 0 RUB\n\n"
        "Средства от рефералов будут поступать на ваш баланс, "
        "их вы сможете вывести на свою карту или электронный кошелёк, "
        "а также купить любой товар в нашем боте.\n"
        "━━━━━━━━━━━━━━\n\n"
        "🔗 Ваша реферальная ссылка:\n"
        f"{ref_link}"
    )

    bot.send_message(
        call.message.chat.id,
        text,
        reply_markup=kb_main()  # главное меню остаётся
    )



@bot.callback_query_handler(func=lambda c: c.data == "profile_orders")
def cb_profile_orders(call):
    bot.answer_callback_query(call.id)
    show_orders(call.message, page=1)

@bot.callback_query_handler(func=lambda c: c.data == "profile_coupons")
def cb_profile_coupons(call):
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "🎟 Купоны (в разработке)", reply_markup=kb_main())

@bot.callback_query_handler(func=lambda c: c.data == "profile_withdraw")
def cb_profile_withdraw(call):
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "💸 Вывод баланса (в разработке)", reply_markup=kb_main())



@bot.callback_query_handler(func=lambda c: c.data.startswith(("order_ok:", "order_bad:")))
def handle_order_decision(call):
    if call.from_user.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "Нет прав")
        return

    action, order_num = call.data.split(":", 1)

    buyer_chat_id = pending_users.get(call.message.message_id)
    if not buyer_chat_id:
        bot.answer_callback_query(call.id, "Не найден пользователь")
        return

    if action == "order_ok":
        bot.send_message(buyer_chat_id, f"✅ Оплата подтверждена! Заказ #{order_num}")
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        bot.answer_callback_query(call.id, "Подтверждено")
    else:
        bot.send_message(buyer_chat_id, f"❌ Оплата отклонена. Заказ #{order_num}")
        bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        bot.answer_callback_query(call.id, "Отклонено")



import traceback
import time


TOPUP_TEXT = (
    "💳 Пополнение баланса\n"
    "Оплачивать любые товары в удобное время, вне зависимости от платежной системы.\n"
    "- Напишите в ответ сумму на которую хотите пополнить баланс:"
)

@bot.message_handler(func=lambda m: m.text == "Пополнить баланс")
def handle_topup_start(message):
    set_state(message, STATE_TOPUP_AMOUNT)
    bot.send_message(message.chat.id, TOPUP_TEXT, reply_markup=kb_main())  # меню не меняем

@bot.message_handler(func=lambda m: get_state(m) == STATE_TOPUP_AMOUNT, content_types=["text"])
def handle_topup_amount(message):
    t = (message.text or "").strip()

    # если нажали любые кнопки главного меню — НЕ реагируем (как ты просишь)
    if t in MAIN_BTNS:
        return

    # если хотят отменить текстом
    if t.lower() in ["отмена", "cancel", "❌ отмена"]:
        set_state(message, STATE_MAIN)
        pending_topup.pop(message.chat.id, None)
        bot.send_message(message.chat.id, "❌ Пополнение отменено.", reply_markup=kb_main())
        return


    # сумма
    if not t.isdigit():
        # тоже НЕ спамим бесконечно, но оставим 1 понятный ответ
        bot.send_message(message.chat.id, "❌ Введите число, например: 500")
        return

    amount = int(t)
    if amount < 50 or amount > 10_000_000:
        bot.send_message(message.chat.id, "❌ Сумма должна быть от 50 до 10 000 000")
        return

    pending_topup[message.chat.id] = {"amount": amount}
    set_state(message, STATE_TOPUP_CURRENCY)
    bot.send_message(
        message.chat.id,
        f"✅ Сумма {amount} принята.\n\nВыберите валюту:",
        reply_markup=ikb_topup_currencies()
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("topcur:"))
def handle_topup_currency(call):
    chat_id = call.message.chat.id
    currency = call.data.split(":", 1)[1]

    if chat_id not in pending_topup:
        bot.answer_callback_query(call.id, "Сначала введите сумму")
        return

    pending_topup[chat_id]["currency"] = currency

    if currency == "RUB":
        set_state(call.message, STATE_TOPUP_METHOD)
        bot.edit_message_text(
            "Выберите способ оплаты:",
            chat_id=chat_id,
            message_id=call.message.message_id,
            reply_markup=ikb_topup_methods_rub()
        )
    else:
        bot.edit_message_text(
            f"Валюта {currency} выбрана (подключим позже)",
            chat_id=chat_id,
            message_id=call.message.message_id
        )

    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda c: c.data == "topm:SBP_QR")
def handle_topup_sbp(call):
    chat_id = call.message.chat.id

    data = pending_topup.get(chat_id)
    if not data or "amount" not in data:
        bot.answer_callback_query(call.id, "Сначала введите сумму")
        return

    amount = data["amount"]

    # 🔧 ЗАГЛУШКА — тут позже подключим реальный платёжный сервис
    pay_url = f"https://example.com/pay?amount={amount}"

    bot.edit_message_text(
        f"💳 Оплата через СБП\n\n"
        f"Сумма: {amount} RUB\n\n"
        f"Нажмите кнопку ниже для перехода к оплате:",
        chat_id=chat_id,
        message_id=call.message.message_id,
        reply_markup=ikb_pay_link(pay_url)
    )

    bot.answer_callback_query(call.id)

# ===== FreeKassa WEBHOOK =====
from flask import Flask, request
import threading

app = Flask(__name__)

@app.route("/fk_result", methods=["GET", "POST"])
def fk_result():
    data = request.values

    merchant_id = data.get("MERCHANT_ID")
    amount = data.get("AMOUNT")
    order_id = data.get("MERCHANT_ORDER_ID")
    sign = data.get("SIGN")

    check = hashlib.md5(f"{merchant_id}:{amount}:{FK_SECRET2}:{order_id}".encode()).hexdigest()

    if sign != check:
        return "bad sign"

    # отмечаем заказ оплаченным
    conn = sqlite3.connect("database.db")
    cur = conn.cursor()
    cur.execute("UPDATE orders SET status=? WHERE order_num=?", ("Оплачен", int(order_id)))
    cur.execute("SELECT user_id FROM orders WHERE order_num=?", (int(order_id),))
    row = cur.fetchone()
    conn.commit()
    conn.close()

    if row:
        buyer_id = row[0]
        bot.send_message(buyer_id, f"✅ Оплата получена! Заказ #{order_id}")

    return "YES"
# =============================


if __name__ == "__main__":
    print("🤖 Бот запущен...")
    init_db()

    # запускаем сервер для FreeKassa
    threading.Thread(target=lambda: app.run("0.0.0.0", 5000), daemon=True).start()

    bot.remove_webhook()
    bot.infinity_polling(timeout=20, long_polling_timeout=20, skip_pending=True)