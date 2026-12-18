import os
import sqlite3
from datetime import date

import telebot
from telebot import types

TOKEN = os.getenv("9055515675:AAEBb81-z5sXrWosvQF7xAKbhcAVwjEjtes")
bot = telebot.TeleBot(TOKEN)
DB = "calorie.db"

# ---------------------------------------------------------------
# Ovqatlar bazasi (100 gramm uchun kkal)
# ---------------------------------------------------------------
FOODS = {
    "🍲 Milliy taomlar": {
        "Osh (palov)": 190, "Lag'mon": 120, "Manti": 210, "Somsa": 300,
        "Shashlik": 230, "Sho'rva": 70, "Mastava": 90, "Chuchvara": 200,
        "Dimlama": 130,
    },
    "🍞 Non va unli": {
        "Non": 265, "Lavash": 275, "Patir": 290, "Makaron (pishgan)": 158,
        "Guruch (pishgan)": 130, "Grechka (pishgan)": 110, "Ovsyanka": 88,
    },
    "🍖 Go'sht va baliq": {
        "Tovuq ko'kragi": 165, "Mol go'shti": 250, "Qo'y go'shti": 294,
        "Baliq": 140, "Kolbasa": 300, "Tuxum (1 ta ~ 60g)": 157,
    },
    "🥛 Sut mahsulotlari": {
        "Sut": 60, "Qatiq": 60, "Tvorog": 150, "Pishloq": 350,
        "Smetana": 200, "Sariyog'": 717,
    },
    "🍎 Meva va sabzavot": {
        "Olma": 52, "Banan": 96, "Uzum": 70, "Anor": 83, "Qovun": 35,
        "Tarvuz": 30, "Pomidor": 20, "Bodring": 15, "Kartoshka": 77,
        "Sabzi": 35,
    },
    "🍰 Shirinlik va ichimlik": {
        "Shokolad": 540, "Tort": 350, "Pechenye": 450, "Shakar": 387,
        "Asal": 304, "Coca-Cola": 42, "Choy (shakarsiz)": 1, "Yong'oq": 600,
    },
}
CATS = list(FOODS.keys())

# ---------------------------------------------------------------
# Menyu tugmalari
# ---------------------------------------------------------------
BTN_ADD = "🍽 Ovqat qo'shish"
BTN_TODAY = "📊 Bugungi hisobot"
BTN_NORM = "🎯 Kunlik norma"
BTN_HISTORY = "📅 Tarix"
BTN_CLEAR = "🗑 Bugunni tozalash"
BTN_HELP = "ℹ️ Yordam"
MENU_BUTTONS = {BTN_ADD, BTN_TODAY, BTN_NORM, BTN_HISTORY, BTN_CLEAR, BTN_HELP}


def main_menu():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(BTN_ADD, BTN_TODAY)
    kb.add(BTN_NORM, BTN_HISTORY)
    kb.add(BTN_CLEAR, BTN_HELP)
    return kb


# ---------------------------------------------------------------
# Ma'lumotlar bazasi
# ---------------------------------------------------------------
def db():
    return sqlite3.connect(DB)


def init_db():
    with db() as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "user_id INTEGER PRIMARY KEY, norm INTEGER DEFAULT 2000)"
        )
        con.execute(
            "CREATE TABLE IF NOT EXISTS log ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, "
            "day TEXT, name TEXT, grams REAL, kcal REAL)"
        )


def get_norm(uid):
    with db() as con:
        row = con.execute("SELECT norm FROM users WHERE user_id=?", (uid,)).fetchone()
    return row[0] if row else 2000


def set_norm(uid, norm):
    with db() as con:
        con.execute(
            "INSERT INTO users(user_id, norm) VALUES(?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET norm=excluded.norm",
            (uid, norm),
        )


def add_log(uid, name, grams, kcal):
    with db() as con:
        con.execute(
            "INSERT INTO log(user_id, day, name, grams, kcal) VALUES(?,?,?,?,?)",
            (uid, date.today().isoformat(), name, grams, kcal),
        )


def get_today(uid):
    with db() as con:
        return con.execute(
            "SELECT name, grams, kcal FROM log WHERE user_id=? AND day=?",
            (uid, date.today().isoformat()),
        ).fetchall()


def clear_today(uid):
    with db() as con:
        con.execute(
            "DELETE FROM log WHERE user_id=? AND day=?",
            (uid, date.today().isoformat()),
        )


def get_history(uid, days=7):
    with db() as con:
        return con.execute(
            "SELECT day, SUM(kcal) FROM log WHERE user_id=? "
            "GROUP BY day ORDER BY day DESC LIMIT ?",
            (uid, days),
        ).fetchall()


# ---------------------------------------------------------------
# /start va yordam
# ---------------------------------------------------------------
@bot.message_handler(commands=["start"])
def start(message):
    init_db()
    name = message.from_user.first_name or "do'stim"
    bot.send_message(
        message.chat.id,
        f"Salom, {name}! 👋\n\n"
        "Men kaloriya hisoblovchi botman 🥗\n"
        "Yeyilgan ovqatlarni qo'shing, men kunlik kaloriyangizni hisoblab beraman.\n\n"
        "Quyidagi menyudan tanlang 👇",
        reply_markup=main_menu(),
    )


@bot.message_handler(func=lambda m: m.text == BTN_HELP)
def help_(message):
    bot.send_message(
        message.chat.id,
        "ℹ️ *Qanday ishlaydi?*\n\n"
        "1️⃣ «🎯 Kunlik norma» orqali o'zingizning kunlik kaloriya normangizni hisoblang.\n"
        "2️⃣ «🍽 Ovqat qo'shish» orqali yegan ovqatingizni tanlang va gramm kiriting.\n"
        "3️⃣ «📊 Bugungi hisobot» da bugun qancha kaloriya olganingizni ko'ring.\n"
        "4️⃣ «📅 Tarix» da oxirgi 7 kunlik natijalar bor.",
        parse_mode="Markdown",
    )


# ---------------------------------------------------------------
# Ovqat qo'shish
# ---------------------------------------------------------------
@bot.message_handler(func=lambda m: m.text == BTN_ADD)
def add_food(message):
    kb = types.InlineKeyboardMarkup(row_width=2)
    for i, cat in enumerate(CATS):
        kb.add(types.InlineKeyboardButton(cat, callback_data=f"c:{i}"))
    kb.add(types.InlineKeyboardButton("✏️ O'zim kiritaman", callback_data="custom"))
    bot.send_message(message.chat.id, "Kategoriyani tanlang:", reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data.startswith("c:"))
def choose_category(call):
    ci = int(call.data.split(":")[1])
    kb = types.InlineKeyboardMarkup(row_width=2)
    for fi, (food, kcal) in enumerate(FOODS[CATS[ci]].items()):
        kb.add(types.InlineKeyboardButton(f"{food} ({kcal})", callback_data=f"f:{ci}:{fi}"))
    kb.add(types.InlineKeyboardButton("⬅️ Orqaga", callback_data="back"))
    bot.edit_message_text(
        f"{CATS[ci]}\n(kkal / 100 g)",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=kb,
    )


@bot.callback_query_handler(func=lambda c: c.data == "back")
def back(call):
    kb = types.InlineKeyboardMarkup(row_width=2)
    for i, cat in enumerate(CATS):
        kb.add(types.InlineKeyboardButton(cat, callback_data=f"c:{i}"))
    kb.add(types.InlineKeyboardButton("✏️ O'zim kiritaman", callback_data="custom"))
    bot.edit_message_text(
        "Kategoriyani tanlang:",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=kb,
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("f:"))
def choose_food(call):
    _, ci, fi = call.data.split(":")
    food, kcal = list(FOODS[CATS[int(ci)]].items())[int(fi)]
    bot.answer_callback_query(call.id)
    msg = bot.send_message(
        call.message.chat.id,
        f"✅ {food} — {kcal} kkal/100 g\n\nNecha gramm yedingiz? (masalan: 150)",
    )
    bot.register_next_step_handler(msg, save_food, food, kcal)


def save_food(message, food, kcal_100):
    if message.text in MENU_BUTTONS:
        return handle_menu_during_step(message)
    try:
        grams = float(message.text.replace(",", "."))
        if grams <= 0 or grams > 5000:
            raise ValueError
    except (ValueError, AttributeError):
        msg = bot.send_message(message.chat.id, "❗ Iltimos, to'g'ri gramm kiriting (masalan: 150)")
        return bot.register_next_step_handler(msg, save_food, food, kcal_100)

    kcal = round(kcal_100 * grams / 100)
    add_log(message.from_user.id, food, grams, kcal)
    total = sum(r[2] for r in get_today(message.from_user.id))
    bot.send_message(
        message.chat.id,
        f"➕ {food}: {grams:g} g = *{kcal} kkal*\n"
        f"Bugun jami: *{round(total)}* / {get_norm(message.from_user.id)} kkal",
        parse_mode="Markdown",
        reply_markup=main_menu(),
    )


# --- O'zim kiritaman ---
@bot.callback_query_handler(func=lambda c: c.data == "custom")
def custom(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(
        call.message.chat.id,
        "✏️ Quyidagi formatda yozing:\n\n"
        "`Nomi, kkal(100g uchun), gramm`\n\n"
        "Masalan: `Hot-dog, 290, 120`",
        parse_mode="Markdown",
    )
    bot.register_next_step_handler(msg, save_custom)


def save_custom(message):
    if message.text in MENU_BUTTONS:
        return handle_menu_during_step(message)
    try:
        name, kcal_100, grams = [x.strip() for x in message.text.split(",")]
        kcal_100 = float(kcal_100.replace(",", "."))
        grams = float(grams.replace(",", "."))
    except (ValueError, AttributeError):
        msg = bot.send_message(message.chat.id, "❗ Format noto'g'ri. Masalan: Hot-dog, 290, 120")
        return bot.register_next_step_handler(msg, save_custom)

    kcal = round(kcal_100 * grams / 100)
    add_log(message.from_user.id, name, grams, kcal)
    bot.send_message(
        message.chat.id,
        f"➕ {name}: {grams:g} g = *{kcal} kkal*",
        parse_mode="Markdown",
        reply_markup=main_menu(),
    )


# ---------------------------------------------------------------
# Bugungi hisobot
# ---------------------------------------------------------------
@bot.message_handler(func=lambda m: m.text == BTN_TODAY)
def today(message):
    uid = message.from_user.id
    rows = get_today(uid)
    if not rows:
        return bot.send_message(message.chat.id, "Bugun hali hech narsa qo'shilmagan 🍽")

    norm = get_norm(uid)
    total = sum(r[2] for r in rows)
    text = "📊 *Bugungi hisobot*\n\n"
    for i, (name, grams, kcal) in enumerate(rows, 1):
        text += f"{i}. {name} — {grams:g} g — {round(kcal)} kkal\n"

    percent = min(int(total / norm * 100), 100) if norm else 0
    bar = "🟩" * (percent // 10) + "⬜" * (10 - percent // 10)
    left = norm - total
    text += f"\n{bar} {percent}%\n"
    text += f"🔥 Jami: *{round(total)}* kkal\n🎯 Norma: *{norm}* kkal\n"
    text += f"✅ Qoldi: *{round(left)}* kkal" if left >= 0 else f"⚠️ Normadan *{round(-left)}* kkal oshdi"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")


# ---------------------------------------------------------------
# Tarix va tozalash
# ---------------------------------------------------------------
@bot.message_handler(func=lambda m: m.text == BTN_HISTORY)
def history(message):
    rows = get_history(message.from_user.id)
    if not rows:
        return bot.send_message(message.chat.id, "Tarix hozircha bo'sh 📭")
    text = "📅 *Oxirgi kunlar:*\n\n"
    for day, kcal in rows:
        text += f"{day} — {round(kcal)} kkal\n"
    bot.send_message(message.chat.id, text, parse_mode="Markdown")


@bot.message_handler(func=lambda m: m.text == BTN_CLEAR)
def clear(message):
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("Ha, tozalash", callback_data="clear_yes"),
        types.InlineKeyboardButton("Bekor qilish", callback_data="clear_no"),
    )
    bot.send_message(message.chat.id, "Bugungi barcha yozuvlar o'chirilsinmi?", reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data in ("clear_yes", "clear_no"))
def clear_confirm(call):
    if call.data == "clear_yes":
        clear_today(call.from_user.id)
        text = "🗑 Bugungi yozuvlar tozalandi."
    else:
        text = "Bekor qilindi."
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id)


# ---------------------------------------------------------------
# Kunlik norma hisoblash (Mifflin-St Jeor formulasi)
# ---------------------------------------------------------------
@bot.message_handler(func=lambda m: m.text == BTN_NORM)
def norm_menu(message):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("🧮 Hisoblab berish", callback_data="norm_calc"))
    kb.add(types.InlineKeyboardButton("✍️ O'zim kiritaman", callback_data="norm_manual"))
    bot.send_message(
        message.chat.id,
        f"🎯 Hozirgi kunlik normangiz: *{get_norm(message.from_user.id)}* kkal",
        parse_mode="Markdown",
        reply_markup=kb,
    )


@bot.callback_query_handler(func=lambda c: c.data == "norm_manual")
def norm_manual(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "Kunlik normani kiriting (masalan: 2200):")
    bot.register_next_step_handler(msg, save_manual_norm)


def save_manual_norm(message):
    if message.text in MENU_BUTTONS:
        return handle_menu_during_step(message)
    try:
        norm = int(message.text)
        if not 800 <= norm <= 6000:
            raise ValueError
    except (ValueError, TypeError):
        msg = bot.send_message(message.chat.id, "❗ 800 dan 6000 gacha son kiriting.")
        return bot.register_next_step_handler(msg, save_manual_norm)
    set_norm(message.from_user.id, norm)
    bot.send_message(message.chat.id, f"✅ Norma saqlandi: {norm} kkal", reply_markup=main_menu())


@bot.callback_query_handler(func=lambda c: c.data == "norm_calc")
def norm_calc(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(
        call.message.chat.id,
        "Ma'lumotlarni bitta qatorda yozing:\n\n"
        "`jins yosh vazn(kg) bo'y(sm)`\n\n"
        "Masalan: `e 25 70 175` (e — erkak, a — ayol)",
        parse_mode="Markdown",
    )
    bot.register_next_step_handler(msg, norm_data)


def norm_data(message):
    if message.text in MENU_BUTTONS:
        return handle_menu_during_step(message)
    try:
        g, age, weight, height = message.text.split()
        g = g.lower()
        if g not in ("e", "a"):
            raise ValueError
        age, weight, height = float(age), float(weight), float(height)
    except (ValueError, AttributeError):
        msg = bot.send_message(message.chat.id, "❗ Format noto'g'ri. Masalan: e 25 70 175")
        return bot.register_next_step_handler(msg, norm_data)

    bmr = 10 * weight + 6.25 * height - 5 * age + (5 if g == "e" else -161)
    kb = types.InlineKeyboardMarkup()
    levels = [
        ("🛋 Kam harakat", 1.2),
        ("🚶 Yengil (haftada 1-3 mashq)", 1.375),
        ("🏃 O'rtacha (haftada 3-5 mashq)", 1.55),
        ("🏋️ Yuqori (har kuni mashq)", 1.725),
    ]
    for label, k in levels:
        kb.add(types.InlineKeyboardButton(label, callback_data=f"act:{int(bmr)}:{k}"))
    bot.send_message(message.chat.id, "Faollik darajangizni tanlang:", reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data.startswith("act:"))
def activity(call):
    _, bmr, k = call.data.split(":")
    norm = round(int(bmr) * float(k))
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        types.InlineKeyboardButton(f"⚖️ Vaznni saqlash — {norm}", callback_data=f"setn:{norm}"),
        types.InlineKeyboardButton(f"📉 Ozish — {norm - 500}", callback_data=f"setn:{norm - 500}"),
        types.InlineKeyboardButton(f"📈 Semirish — {norm + 500}", callback_data=f"setn:{norm + 500}"),
    )
    bot.edit_message_text(
        "Maqsadingizni tanlang (kkal/kun):",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=kb,
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("setn:"))
def set_goal(call):
    norm = int(call.data.split(":")[1])
    set_norm(call.from_user.id, norm)
    bot.edit_message_text(
        f"✅ Kunlik normangiz saqlandi: *{norm}* kkal",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
    )


# ---------------------------------------------------------------
# Kiritish vaqtida menyu tugmasi bosilsa
# ---------------------------------------------------------------
def handle_menu_during_step(message):
    handlers = {
        BTN_ADD: add_food, BTN_TODAY: today, BTN_NORM: norm_menu,
        BTN_HISTORY: history, BTN_CLEAR: clear, BTN_HELP: help_,
    }
    handlers[message.text](message)


# ---------------------------------------------------------------
# Boshqa xabarlar
# ---------------------------------------------------------------
@bot.message_handler(func=lambda m: True)
def other(message):
    bot.send_message(message.chat.id, "Iltimos, menyudagi tugmalardan foydalaning 👇", reply_markup=main_menu())


if __name__ == "__main__":
    init_db()
    print("Bot ishga tushdi...")
    bot.infinity_polling()
