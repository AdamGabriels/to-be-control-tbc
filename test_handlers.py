# File: test_handlers.py

import unittest
import asyncio
from unittest.mock import patch, MagicMock
from telegram import Update, Message, User, Chat, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from urllib.parse import quote_plus

# Kita harus melakukan mocking dari modul lain
with patch('database.register_user'), \
     patch('database.add_jadwal'), \
     patch('database.get_jadwal'), \
     patch('database.delete_jadwal'), \
     patch('database.get_total_logs'), \
     patch('database.log_minum_obat'), \
     patch('ai_service.get_ai_response'), \
     patch('database.users_collection'):
    import handlers as h
    import database as db
    import ai_service as ai

class TestHandlers(unittest.IsolatedAsyncioTestCase):

    # Membuat objek simulasi dasar untuk setiap tes
    def setUp(self):
        self.mock_user = User(id=123, first_name="TestUser", is_bot=False)
        self.mock_chat = Chat(id=456, type='private')
        self.mock_message = Message(
            message_id=789, 
            date=asyncio.Future(), # Mock tanggal
            chat=self.mock_chat, 
            text="/start", 
            from_user=self.mock_user
        )
        self.mock_update = Update(update_id=1, message=self.mock_message)
        self.mock_context = MagicMock(spec=ContextTypes.DEFAULT_TYPE)
        
        # Mock reply_text agar bisa diperiksa panggilannya
        self.mock_message.reply_text = MagicMock(return_value=asyncio.Future())
        self.mock_message.reply_text.return_value.set_result(None) # Agar tidak memblokir async

        # Reset semua mock fungsi db/ai sebelum setiap tes
        db.register_user.reset_mock()
        db.add_jadwal.reset_mock()
        db.get_jadwal.reset_mock()
        db.delete_jadwal.reset_mock()
        db.get_total_logs.reset_mock()
        ai.get_ai_response.reset_mock()

    async def test_start_command(self):
        await h.start(self.mock_update, self.mock_context)
        
        # Assert: register_user dipanggil dengan data user yang benar
        db.register_user.assert_called_once_with(
            self.mock_user.id, 
            self.mock_user.first_name, 
            self.mock_user.username
        )
        
        # Assert: reply_text dipanggil
        self.mock_message.reply_text.assert_called_once()
        args, _ = self.mock_message.reply_text.call_args
        self.assertIn("Halo TestUser! 👋", args[0])

    async def test_set_reminder_success(self):
        self.mock_context.args = ["08:30", "INH"]
        db.add_jadwal.return_value = True
        
        await h.set_reminder(self.mock_update, self.mock_context)
        
        # Assert: add_jadwal dipanggil
        db.add_jadwal.assert_called_once_with(self.mock_user.id, "08:30", "INH")
        
        # Assert: pesan sukses dikirim
        self.mock_message.reply_text.assert_called_once()
        args, _ = self.mock_message.reply_text.call_args
        self.assertIn("✅ Pengingat INH jam 08:30 disimpan.", args[0])

    async def test_set_reminder_invalid_time(self):
        self.mock_context.args = ["25:00", "Obat"] # Jam tidak valid
        
        await h.set_reminder(self.mock_update, self.mock_context)
        
        # Assert: add_jadwal TIDAK dipanggil
        db.add_jadwal.assert_not_called()
        
        # Assert: pesan error jam dikirim
        self.mock_message.reply_text.assert_called_once()
        args, _ = self.mock_message.reply_text.call_args
        self.assertIn("Jam salah. Gunakan HH:MM", args[0])

    async def test_list_jadwal_found(self):
        mock_jadwal = [
            {"jam": "12:00", "obat": "B"},
            {"jam": "08:00", "obat": "A"}
        ]
        db.get_jadwal.return_value = mock_jadwal
        
        await h.list_jadwal(self.mock_update, self.mock_context)
        
        # Assert: get_jadwal dipanggil
        db.get_jadwal.assert_called_once_with(self.mock_user.id)
        
        # Assert: pesan list terurut dikirim (08:00 dulu)
        self.mock_message.reply_text.assert_called_once()
        args, _ = self.mock_message.reply_text.call_args
        self.assertIn("⏰ 08:00 - A\n⏰ 12:00 - B", args[0])

    async def test_hapus_jadwal_success(self):
        self.mock_context.args = ["09:00"]
        db.delete_jadwal.return_value = 1 # 1 dokumen dimodifikasi
        
        await h.hapus_jadwal(self.mock_update, self.mock_context)
        
        # Assert: delete_jadwal dipanggil
        db.delete_jadwal.assert_called_once_with(self.mock_user.id, "09:00")
        
        # Assert: pesan sukses dikirim
        self.mock_message.reply_text.assert_called_once()
        args, _ = self.mock_message.reply_text.call_args
        self.assertIn("🗑️ Jadwal jam 09:00 dihapus.", args[0])

    async def test_show_stats(self):
        db.get_total_logs.return_value = 42
        
        await h.show_stats(self.mock_update, self.mock_context)
        
        # Assert: get_total_logs dipanggil
        db.get_total_logs.assert_called_once_with(self.mock_user.id)
        
        # Assert: pesan statistik dikirim
        self.mock_message.reply_text.assert_called_once()
        args, _ = self.mock_message.reply_text.call_args
        self.assertIn("📊 Kamu sudah minum obat 42 kali. Mantap!", args[0])

    async def test_chat_ai_response(self):
        self.mock_message.text = "Gimana kabarku hari ini?"
        ai.get_ai_response.return_value = "Jawabannya baik."
        
        await h.chat_ai(self.mock_update, self.mock_context)
        
        # Assert: get_ai_response dipanggil
        ai.get_ai_response.assert_called_once_with("Gimana kabarku hari ini?")
        
        # Assert: reply_text dikirim dengan jawaban AI
        self.mock_message.reply_text.assert_called_once_with("Jawabannya baik.")

    async def test_button_handler_minum(self):
        obat_nama = "ObatKeras"
        safe_obat = quote_plus(obat_nama)
        
        # Membuat mock CallbackQuery
        mock_query = MagicMock()
        mock_query.data = f"minum|{safe_obat}"
        mock_query.from_user = self.mock_user
        mock_query.answer = MagicMock(return_value=asyncio.Future())
        mock_query.answer.return_value.set_result(None)
        mock_query.edit_message_text = MagicMock(return_value=asyncio.Future())
        mock_query.edit_message_text.return_value.set_result(None)
        
        mock_update = Update(update_id=1, callback_query=mock_query)
        
        await h.button_handler(mock_update, self.mock_context)
        
        # Assert: query dijawab
        mock_query.answer.assert_called_once()
        
        # Assert: log_minum_obat dipanggil
        db.log_minum_obat.assert_called_once_with(self.mock_user.id, obat_nama, "tepat_waktu")
        
        # Assert: pesan di-edit
        mock_query.edit_message_text.assert_called_once_with(f"✅ {obat_nama} sudah diminum. Tercatat!")

# Tambahkan patch untuk 'datetime.datetime' dan 'pytz.timezone' 
# saat menguji check_reminders untuk mengontrol waktu
@patch('handlers.datetime')
@patch('handlers.pytz')
@patch('database.users_collection')
class TestScheduler(unittest.IsolatedAsyncioTestCase):
    
    def setUp(self):
        # Mock Context.bot
        self.mock_bot = MagicMock()
        self.mock_context = MagicMock()
        self.mock_context.bot = self.mock_bot
        self.mock_bot.send_message = MagicMock(return_value=asyncio.Future())
        self.mock_bot.send_message.return_value.set_result(None)

    async def test_check_reminders_sends_message(self, mock_users_collection, mock_pytz, mock_dt):
        
        # 1. Setup waktu (palsu)
        mock_dt.now.return_value.strftime.return_value = "07:00"
        
        # 2. Setup hasil find dari MongoDB
        mock_cursor = MagicMock()
        mock_cursor.__iter__.return_value = iter([
            {"user_id": 123, "jadwal_obat": [{"jam": "07:00", "obat": "Rifampisin"}, {"jam": "08:00", "obat": "ObatX"}]},
            {"user_id": 456, "jadwal_obat": [{"jam": "07:00", "obat": "INH"}]},
        ])
        mock_users_collection.find.return_value = mock_cursor
        
        # 3. Jalankan fungsi
        await h.check_reminders(self.mock_context)
        
        # 4. Assert: find dipanggil
        mock_users_collection.find.assert_called_once_with({"jadwal_obat.jam": "07:00"})
        
        # 5. Assert: send_message dipanggil 3 kali (Rifampisin, INH)
        self.assertEqual(self.mock_bot.send_message.call_count, 2)
        
        # Verifikasi panggilan untuk user 123 (Rifampisin)
        args_1 = self.mock_bot.send_message.call_args_list[0][1]
        self.assertEqual(args_1['chat_id'], 123)
        self.assertIn("Rifampisin", args_1['text'])

        # Verifikasi panggilan untuk user 456 (INH)
        args_2 = self.mock_bot.send_message.call_args_list[1][1]
        self.assertEqual(args_2['chat_id'], 456)
        self.assertIn("INH", args_2['text'])

    async def test_check_reminders_no_reminders(self, mock_users_collection, mock_pytz, mock_dt):
        mock_dt.now.return_value.strftime.return_value = "10:00"
        
        # Setup hasil find: cursor kosong
        mock_cursor = MagicMock()
        mock_cursor.__iter__.return_value = iter([])
        mock_users_collection.find.return_value = mock_cursor
        
        await h.check_reminders(self.mock_context)
        
        # Assert: send_message TIDAK dipanggil
        self.mock_bot.send_message.assert_not_called()

if __name__ == '__main__':
    # Pastikan file-file database, ai_service, dan config berada di direktori yang sama 
    # saat menjalankan tests ini.
    unittest.main(argv=['first-arg-is-ignored'], exit=False)