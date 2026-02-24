import sqlite3
import secrets
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ================= CONFIG =================

BOT_TOKEN = "8584180320:AAE53pqpIp_CN-PNd5ux7StEkRtaFuiANjA"
BOT_USERNAME = "AllViralVideoShare_bot"

SUPER_ADMINS = [1951918141, 6233233791]

# ================= DATABASE =================

conn = sqlite3.connect("bot.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS admins (
    user_id INTEGER PRIMARY KEY
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS videos (
    token TEXT PRIMARY KEY,
    file_id TEXT,
    caption TEXT
)
""")

conn.commit()

# ensure super admins exist
for admin in SUPER_ADMINS:
    cur.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (admin,))
conn.commit()

# ================= HELPERS =================

def is_admin(user_id: int) -> bool:
    cur.execute("SELECT 1 FROM admins WHERE user_id=?", (user_id,))
    return cur.fetchone() is not None

def is_super_admin(user_id: int) -> bool:
    return user_id in SUPER_ADMINS

# ================= VIDEO UPLOAD =================

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not is_admin(user_id):
        return

    file_id = update.message.video.file_id
    caption = update.message.caption or ""

    token = secrets.token_urlsafe(8)

    cur.execute(
        "INSERT INTO videos (token, file_id, caption) VALUES (?, ?, ?)",
        (token, file_id, caption),
    )
    conn.commit()

    link = f"https://t.me/{BOT_USERNAME}?start={token}"

    await update.message.reply_text(link)

# ================= START LINK =================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args:
        token = context.args[0]

        cur.execute("SELECT file_id, caption FROM videos WHERE token=?", (token,))
        row = cur.fetchone()

        if not row:
            await update.message.reply_text("Invalid or expired link")
            return

        file_id, caption = row

        await update.message.reply_video(
            file_id,
            caption=caption,
            protect_content=True,
        )

# ================= ADD ADMIN =================

async def add_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not is_super_admin(user_id):
        return

    if not context.args:
        return

    new_admin = int(context.args[0])

    cur.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (new_admin,))
    conn.commit()

# ================= REMOVE ADMIN =================

async def remove_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not is_super_admin(user_id):
        return

    if not context.args:
        return

    rem_admin = int(context.args[0])

    if rem_admin in SUPER_ADMINS:
        return

    cur.execute("DELETE FROM admins WHERE user_id=?", (rem_admin,))
    conn.commit()

# ================= ADMIN LIST =================

async def admin_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if not is_super_admin(user_id):
        return

    cur.execute("SELECT user_id FROM admins")
    admins = [row[0] for row in cur.fetchall()]

    normal_admins = [a for a in admins if a not in SUPER_ADMINS]

    text = "Super Admin List:\n"
    for a in SUPER_ADMINS:
        text += f"- {a}\n"

    text += "\nAdmin List:\n"
    if normal_admins:
        for a in normal_admins:
            text += f"- {a}\n"
    else:
        text += "No Admins"

    await update.message.reply_text(text)

# ================= APP =================

app = ApplicationBuilder().token(BOT_TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("addadmin", add_admin))
app.add_handler(CommandHandler("removeadmin", remove_admin))
app.add_handler(CommandHandler("admins", admin_list))
app.add_handler(MessageHandler(filters.VIDEO, handle_video))

print("Bot running...")
app.run_polling()