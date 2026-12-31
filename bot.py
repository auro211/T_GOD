import os, json, threading, telebot
from flask import Flask
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_TOKEN")
OWNERS = [int(x.strip()) for x in os.environ.get("OWNER_ID", "0").split(",") if x.strip()]
DB_FILE = os.environ.get("DB_FILE", "botdata.json")

app = Flask(__name__)

@app.route("/")
def home():
    return "T GOD BOT ALIVE"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

def load_db():
    if os.path.exists(DB_FILE):
        try:
            return json.load(open(DB_FILE, encoding="utf-8"))
        except Exception:
            pass
    return {"users": {}, "store": {"T GOD_DOC": [], "T GOD_FILE": [], "T GOD_TXT": ""}}

DB_DATA = load_db()

def save_db():
    try:
        json.dump(DB_DATA, open(DB_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception:
        pass

bot = telebot.TeleBot(BOT_TOKEN)
pending_media = {}

def ensure_user(uid):
    uid = str(uid)
    if uid not in DB_DATA["users"]:
        DB_DATA["users"][uid] = {"credits": 1, "uses": 0}
        save_db()
    return DB_DATA["users"][uid]

@bot.message_handler(commands=['start'])
def start(m):
    uid = m.from_user.id
    ensure_user(uid)
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("🖼 T GOD_DOC", callback_data="T GOD_DOC"),
        InlineKeyboardButton("📄 T GOD_FILE", callback_data="T GOD_FILE"),
        InlineKeyboardButton("📝 T GOD_TXT", callback_data="T GOD_TXT")
    )
    info = "Unlimited ♾️" if uid in OWNERS else f"{DB_DATA['users'][str(uid)]['credits']} credit(s)"
    bot.send_message(m.chat.id, f"🤖 T GOD BOT\nCredit: {info}\n\nSelect command:", reply_markup=kb)

@bot.message_handler(commands=['users'])
def list_users(m):
    if m.from_user.id not in OWNERS:
        return
    if not DB_DATA["users"]:
        return bot.reply_to(m, "Koi user nahi hai abhi.")
    lines = ["👥 Users & Credits:"]
    for uid, d in DB_DATA["users"].items():
        lines.append(f"`{uid}` → {d['credits']} credits | uses: {d['uses']}")
    bot.reply_to(m, "\n".join(lines), parse_mode="Markdown")

@bot.message_handler(commands=['give'])
def give_credit(m):
    if m.from_user.id not in OWNERS:
        return
    parts = m.text.split()
    if len(parts) != 3:
        return bot.reply_to(m, "Use: `/give <user_id> <amount>`", parse_mode="Markdown")
    uid, amt = parts[1], int(parts[2])
    ensure_user(uid)
    DB_DATA["users"][uid]["credits"] += amt
    save_db()
    bot.reply_to(m, f"✅ {uid} ko {amt} credit diye. Total: {DB_DATA['users'][uid]['credits']}")

@bot.message_handler(content_types=['photo', 'document'])
def upload_media(m):
    if m.from_user.id not in OWNERS:
        return
    cap = (m.caption or "").strip()
    fid = m.photo[-1].file_id if m.photo else m.document.file_id

    if cap in ("T GOD_DOC", "T GOD_FILE"):
        DB_DATA["store"][cap].append(fid)
        save_db()
        bot.reply_to(m, f"✅ Added to {cap}. Total: {len(DB_DATA['store'][cap])}")
        return

    pending_media.setdefault(m.from_user.id, []).append(fid)

@bot.message_handler(func=lambda m: m.text and m.text.startswith("T GOD_TXT "))
def upload_txt(m):
    if m.from_user.id not in OWNERS:
        return
    DB_DATA["store"]["T GOD_TXT"] = m.text[len("T GOD_TXT "):]
    save_db()
    bot.reply_to(m, "✅ Text saved.")

@bot.message_handler(func=lambda m: m.text and m.text.strip() in ("T GOD_DOC", "T GOD_FILE") and m.from_user.id in OWNERS)
def save_pending(m):
    cmd = m.text.strip()
    p = pending_media.pop(m.from_user.id, [])
    if not p:
        return bot.reply_to(m, "Pehle photo/file bhejo, phir ye likho.")
    DB_DATA["store"][cmd].extend(p)
    save_db()
    bot.reply_to(m, f"✅ {len(p)} files add ho gayi `{cmd}` me. Total: {len(DB_DATA['store'][cmd])}", parse_mode="Markdown")

def send_command(chat_id, uid, cmd):
    ensure_user(uid)
    if uid not in OWNERS:
        u = DB_DATA["users"][str(uid)]
        if u["credits"] <= 0:
            bot.send_message(chat_id, "❌ Credit khatam! Admin se baat karo.")
            return
        u["credits"] -= 1
    DB_DATA["users"][str(uid)]["uses"] += 1
    save_db()

    if cmd == "T GOD_TXT":
        if DB_DATA["store"].get("T GOD_TXT"):
            bot.send_message(chat_id, DB_DATA["store"]["T GOD_TXT"], protect_content=True)
        return

    files = DB_DATA["store"].get(cmd, [])
    if not files:
        bot.send_message(chat_id, "Abhi kuch upload nahi hua.")
        return

    for fid in files:
        try:
            if cmd == "T GOD_DOC":
                bot.send_photo(chat_id, fid, protect_content=True)
            else:
                bot.send_document(chat_id, fid, protect_content=True)
        except Exception:
            pass

@bot.callback_query_handler(func=lambda c: True)
def cb(call):
    bot.answer_callback_query(call.id)
    send_command(call.message.chat.id, call.from_user.id, call.data)

@bot.message_handler(func=lambda m: m.text == "T GOD_TXT")
def text_cmd(m):
    send_command(m.chat.id, m.from_user.id, "T GOD_TXT")

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    bot.infinity_polling()
