from datetime import datetime
import pytz
from urllib.parse import quote_plus, unquote_plus
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

# Import modul buatan kita sendiri
import database as db
import ai_service as ai
from config import logger

# --- Helper Kecil ---
def validate_time(t):
    try:
        datetime.strptime(t, "%H:%M")
        return True
    except:
        return False

# --- Command Handlers ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.register_user(user.id, user.first_name, user.username)
    await update.message.reply_text(
        f"Halo {user.first_name}! 👋\n\n"
        "Saya bot pengingat TBC Modular.\n"
        "• /set HH:MM NamaObat\n"
        "• /list\n"
        "• /hapus HH:MM\n"
        "• /stats"
    )

async def set_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if len(args) < 2:
        return await update.message.reply_text("Format: /set 07:00 NamaObat")
    
    jam = args[0]
    obat = " ".join(args[1:])
    
    if not validate_time(jam):
        return await update.message.reply_text("Jam salah. Gunakan HH:MM (Contoh: 07:00)")
    
    success = db.add_jadwal(update.effective_user.id, jam, obat)
    if success:
        await update.message.reply_text(f"✅ Pengingat {obat} jam {jam} disimpan.")
    else:
        await update.message.reply_text("⚠️ Gagal. Mungkin jadwal sudah ada.")

async def list_jadwal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    jadwal = db.get_jadwal(update.effective_user.id)
    if not jadwal:
        return await update.message.reply_text("Belum ada jadwal.")
    
    # Urutkan berdasarkan jam
    jadwal.sort(key=lambda x: x.get("jam", "00:00"))
    
    msg = "📋 **Jadwal Obat:**\n"
    for item in jadwal:
        msg += f"⏰ {item['jam']} - {item['obat']}\n"
    await update.message.reply_text(msg)

async def hapus_jadwal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        return await update.message.reply_text("Format: /hapus 07:00")
    
    jam = context.args[0]
    count = db.delete_jadwal(update.effective_user.id, jam)
    if count > 0:
        await update.message.reply_text(f"🗑️ Jadwal jam {jam} dihapus.")
    else:
        await update.message.reply_text("Jadwal tidak ditemukan.")

async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    total = db.get_total_logs(update.effective_user.id)
    await update.message.reply_text(f"📊 Kamu sudah minum obat {total} kali. Mantap!")

# --- Callback & AI ---

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    
    data = q.data.split("|")
    if data[0] == "minum":
        obat_name = unquote_plus(data[1])
        db.log_minum_obat(q.from_user.id, obat_name, "tepat_waktu")
        await q.edit_message_text(f"✅ {obat_name} sudah diminum. Tercatat!")

async def chat_ai(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private": return
    reply = ai.get_ai_response(update.message.text)
    await update.message.reply_text(reply)

# --- Scheduler Logic ---

async def check_reminders(context: ContextTypes.DEFAULT_TYPE):
    """Fungsi pengecek jadwal otomatis"""
    tz = pytz.timezone("Asia/Jakarta")
    now_str = datetime.now(tz).strftime("%H:%M")
    
    # Perlu akses collection langsung untuk query pencarian massal
    # Kita import collection dari database.py
    from database import users_collection
    
    if users_collection is None: return

    try:
        # Cari semua user yang punya jadwal di jam sekarang
        cursor = users_collection.find({"jadwal_obat.jam": now_str})
        
        for user in cursor:
            user_id = user["user_id"]
            obat_list = [o["obat"] for o in user["jadwal_obat"] if o["jam"] == now_str]
            
            for obat in obat_list:
                safe_obat = quote_plus(obat)
                kb = [[InlineKeyboardButton("✅ Sudah Minum", callback_data=f"minum|{safe_obat}")]]
                
                try:
                    await context.bot.send_message(
                        chat_id=user_id,
                        text=f"⏰ **Waktunya Minum Obat!**\n💊 {obat}",
                        reply_markup=InlineKeyboardMarkup(kb)
                    )
                    logger.info(f"Reminder sent to {user_id}")
                except Exception:
                    pass # User mungkin ngeblokir bot
    except Exception as e:
        logger.error(f"Scheduler Error: {e}")