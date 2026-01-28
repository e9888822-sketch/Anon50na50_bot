import telebot
from telebot import types
from random import choice
from datetime import datetime, timedelta

TOKEN = "8564521798:AAH_XYO6HbvIYBGHMiKo2JFmR94mwX0wYvw"
bot = telebot.TeleBot(TOKEN)

# ------------------ БАЗА ДАННЫХ ------------------
users = {}          # {user_id: {gender, age, room, vip_until, referrer, rating, rated_by}}
referrals = {}      # {user_id: [рефералы]}
rooms = ["интим", "ролевые"]
waiting = {r: {"м": [], "ж": []} for r in rooms}

ADMIN_ID = 7345220192

# ------------------ ВСПОМОГАТЕЛЬНЫЕ ------------------
def vip_status(uid):
    u = users.get(uid)
    if not u: return False
    if u.get("vip_until") and datetime.now() < u["vip_until"]:
        return True
    return False

def add_vip(uid, minutes=10):
    u = users.get(uid)
    if not u: return
    if u.get("vip_until") and u["vip_until"] > datetime.now():
        u["vip_until"] += timedelta(minutes=minutes)
    else:
        u["vip_until"] = datetime.now() + timedelta(minutes=minutes)

def bottom_menu(uid):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("💬 Подбор", "📋 Комнаты")
    kb.row("🔗 Моя ссылка", "👤 Профиль")
    if uid == ADMIN_ID:
        kb.row("🔧 Админ-панель")
    return kb

# ------------------ НАЧАЛО ------------------
@bot.message_handler(commands=["start"])
def start(message):
    uid = message.from_user.id
    args = message.text.split()
    if len(args) > 1:
        ref_id = args[1]
        if ref_id.isdigit():
            ref_id = int(ref_id)
            if ref_id != uid:
                users[uid] = {"gender": None, "age": None, "room": None, "vip_until": None, "referrer": ref_id, "rating":0, "rated_by":[]}
                referrals.setdefault(ref_id, []).append(uid)
                add_vip(ref_id, 10)
    if uid not in users:
        bot.send_message(uid, "Привет! 👋\nДавай начнем регистрацию.\nВыберите пол:")
        kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
        kb.row("Мальчик", "Девочка")
        bot.send_message(uid, "Ваш пол:", reply_markup=kb)
        bot.register_next_step_handler_by_chat_id(uid, ask_age)
    else:
        description_text = ("Вы вернулись! 👋\n\n"
                            "🤖 Бот позволяет найти собеседника в чатах:\n"
                            "- Интим (только VIP, соединяет мальчика и девочку)\n"
                            "- Ролевые (только мальчик + девочка)\n"
                            "- Общий чат (рандомное соединение)\n\n"
                            "💎 VIP дает доступ к интим-комнате и бонусные функции.\n"
                            "🔗 Приглашайте друзей через реферальную ссылку и получайте VIP 10 минут за каждого приглашенного.")
        bot.send_message(uid, description_text, reply_markup=bottom_menu(uid))

def ask_age(message):
    uid = message.from_user.id
    gender = message.text.lower()
    if gender in ["мальчик", "м"]:
        gender = "м"
    elif gender in ["девочка", "ж"]:
        gender = "ж"
    else:
        bot.send_message(uid, "Неверный выбор. Попробуйте ещё раз.")
        return start(message)
    users[uid] = users.get(uid, {})
    users[uid]["gender"] = gender
    users[uid]["age"] = None
    users[uid]["room"] = None
    users[uid]["vip_until"] = None
    users[uid]["rating"] = 0
    users[uid]["rated_by"] = []
    bot.send_message(uid, "Введите ваш возраст (числом):", reply_markup=types.ReplyKeyboardRemove())
    bot.register_next_step_handler_by_chat_id(uid, save_age)

def save_age(message):
    uid = message.from_user.id
    try:
        age = int(message.text)
        users[uid]["age"] = age
        description_text = ("Регистрация завершена! 🎉\n\n"
                            "🤖 Бот позволяет найти собеседника в чатах:\n"
                            "- Интим (только VIP, соединяет мальчика и девочку)\n"
                            "- Ролевые (только мальчик + девочка)\n"
                            "- Общий чат (рандомное соединение)\n\n"
                            "💎 VIP дает доступ к интим-комнате и бонусные функции.\n"
                            "🔗 Приглашайте друзей через реферальную ссылку и получайте VIP 10 минут за каждого приглашенного.")
        bot.send_message(uid, description_text, reply_markup=bottom_menu(uid))
    except:
        bot.send_message(uid, "Неверный возраст. Введите число.")
        bot.register_next_step_handler_by_chat_id(uid, save_age)

# ------------------ ПРОФИЛЬ ------------------
@bot.message_handler(func=lambda m: m.text == "👤 Профиль")
def profile(message):
    uid = message.from_user.id
    u = users.get(uid)
    if not u:
        start(message)
        return
    vip_text = "Да" if vip_status(uid) else "Нет"
    bot.send_message(uid,
                     f"👤 Профиль:\nПол: {u['gender']}\nВозраст: {u['age']}\nVIP: {vip_text}\nКомната: {u['room']}\nРейтинг: {u['rating']}",
                     reply_markup=bottom_menu(uid))

# ------------------ РЕФЕРАЛКА ------------------
@bot.message_handler(func=lambda m: m.text == "🔗 Моя ссылка")
def my_ref(message):
    uid = message.from_user.id
    bot.send_message(uid,
                     f"Ваша реферальная ссылка:\nhttps://t.me/Anonim50na50_bot?start={uid}\n\n"
                     f"Приглашая друзей, вы получаете VIP 10 минут за каждого!",
                     reply_markup=bottom_menu(uid))

# ------------------ КОМНАТЫ ------------------
@bot.message_handler(func=lambda m: m.text == "📋 Комнаты")
def show_rooms(message):
    uid = message.from_user.id
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for r in rooms:
        if r == "интим" and not vip_status(uid):
            kb.row(f"{r.title()} 🔒 VIP")
        else:
            kb.row(r.title())
    kb.row("🔙 Главное меню")
    bot.send_message(uid, "Выберите комнату:", reply_markup=kb)

@bot.message_handler(func=lambda m: m.text.lower() in rooms)
def choose_room(message):
    uid = message.from_user.id
    room = message.text.lower()
    if room == "интим" and not vip_status(uid):
        bot.send_message(uid, "❌ Эта комната доступна только VIP пользователям!", reply_markup=bottom_menu(uid))
        return
    users[uid]["room"] = room
    bot.send_message(uid, f"Вы выбрали комнату: {room}", reply_markup=bottom_menu(uid))
    start_match(message)

# ------------------ ПОДБОР ------------------
@bot.message_handler(func=lambda m: m.text == "💬 Подбор")
def start_match(message):
    uid = message.from_user.id
    room = users[uid]["room"] or "общий"
    gender = users[uid]["gender"]
    opposite = "ж" if gender == "м" else "м"

    if room == "интим" and not vip_status(uid):
        bot.send_message(uid, "❌ VIP комната! Получите VIP для входа.", reply_markup=bottom_menu(uid))
        return

    if room != "общий":
        waiting[room][gender].append(uid)
        if waiting[room][opposite]:
            partner_id = waiting[room][opposite].pop(0)
            waiting[room][gender].remove(uid)
            bot.send_message(uid, f"✅ Мы нашли собеседника! ID: {partner_id}", reply_markup=bottom_menu(uid))
            bot.send_message(partner_id, f"✅ Мы нашли собеседника! ID: {uid}", reply_markup=bottom_menu(partner_id))
        else:
            bot.send_message(uid, "⏳ Ждем подходящего собеседника...", reply_markup=bottom_menu(uid))
    else:  # Общий чат
        bot.send_message(uid, "🔄 Вы в общем чате, соединение происходит рандомно.", reply_markup=bottom_menu(uid))

# ------------------ АДМИН-ПАНЕЛЬ ------------------
@bot.message_handler(func=lambda m: m.text == "🔧 Админ-панель" and m.from_user.id == ADMIN_ID)
def admin_panel(message):
    uid = message.from_user.id
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("📊 Статистика", "👥 Пользователи")
    kb.row("🚫 Бан", "✅ Разбан", "✉️ Рассылка")
    kb.row("🔙 Главное меню")
    bot.send_message(uid, "🔹 Админ-панель:", reply_markup=kb)

# ------------------ АДМИН-ФУНКЦИИ ------------------
@bot.message_handler(func=lambda m: m.text == "📊 Статистика" and m.from_user.id == ADMIN_ID)
def stats(message):
    uid = message.from_user.id
    total_users = len(users)
    active_in_rooms = sum(1 for u in users.values() if u['room'])
    total_referrals = sum(len(v) for v in referrals.values())
    bot.send_message(uid,
                     f"📈 Статистика бота:\n👤 Всего пользователей: {total_users}\n"
                     f"💬 Активных в комнатах: {active_in_rooms}\n🔗 Всего рефералов: {total_referrals}",
                     reply_markup=bottom_menu(uid))

@bot.message_handler(func=lambda m: m.text == "👥 Пользователи" and m.from_user.id == ADMIN_ID)
def show_users(message):
    uid = message.from_user.id
    text = "📋 Список пользователей:\n"
    for u_id, u in users.items():
        vip_text = "Да" if vip_status(u_id) else "Нет"
        text += f"{u_id} | Пол: {u['gender']} | Возраст: {u['age']} | VIP: {vip_text} | Комната: {u['room']} | Рейтинг: {u['rating']}\n"
    bot.send_message(uid, text if text else "Нет пользователей.", reply_markup=bottom_menu(uid))

# Бан / Разбан / Рассылка
@bot.message_handler(func=lambda m: m.text == "🚫 Бан" and m.from_user.id == ADMIN_ID)
def ban_user(message):
    uid = message.from_user.id
    msg = bot.send_message(uid, "Введите ID пользователя для бана:")
    bot.register_next_step_handler(msg, perform_ban)

def perform_ban(message):
    uid = message.from_user.id
    try:
        target_id = int(message.text)
        if target_id in users:
            users.pop(target_id)
            bot.send_message(uid, f"✅ Пользователь {target_id} забанен.", reply_markup=bottom_menu(uid))
            bot.send_message(target_id, "🚫 Вы были забанены администратором.")
        else:
            bot.send_message(uid, "❌ Пользователь не найден.", reply_markup=bottom_menu(uid))
    except:
        bot.send_message(uid, "❌ Некорректный ID.", reply_markup=bottom_menu(uid))

@bot.message_handler(func=lambda m: m.text == "✅ Разбан" and m.from_user.id == ADMIN_ID)
def unban_user(message):
    uid = message.from_user.id
    msg = bot.send_message(uid, "Введите ID пользователя для разбана:")
    bot.register_next_step_handler(msg, perform_unban)

def perform_unban(message):
    uid = message.from_user.id
    try:
        target_id = int(message.text)
        if target_id not in users:
            users[target_id] = {"gender": None, "age": None, "room": None, "vip_until": None, "referrer": None, "rating":0, "rated_by":[]}
            bot.send_message(uid, f"✅ Пользователь {target_id} разбанен.", reply_markup=bottom_menu(uid))
        else:
            bot.send_message(uid, "❌ Пользователь уже в системе.", reply_markup=bottom_menu(uid))
    except:
        bot.send_message(uid, "❌ Некорректный ID.", reply_markup=bottom_menu(uid))

@bot.message_handler(func=lambda m: m.text == "✉️ Рассылка" and m.from_user.id == ADMIN_ID)
def broadcast(message):
    uid = message.from_user.id
    msg = bot.send_message(uid, "Введите сообщение для рассылки всем пользователям:")
    bot.register_next_step_handler(msg, perform_broadcast)

def perform_broadcast(message):
    uid = message.from_user.id
    text = message.text
    for u_id in users.keys():
        try:
            bot.send_message(u_id, f"📢 Рассылка от администратора:\n\n{text}")
        except:
            continue
    bot.send_message(uid, "✅ Рассылка завершена.", reply_markup=bottom_menu(uid))

# ------------------ ЗАПУСК ------------------
bot.infinity_polling()