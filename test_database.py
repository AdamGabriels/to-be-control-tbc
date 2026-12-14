# File: test_database.py

import unittest
from unittest.mock import patch, MagicMock
import datetime
import pytz

# Mocking modul eksternal
with patch('pymongo.MongoClient'), patch('certifi.where'), patch('config.logger'):
    # Import modul database setelah mocking koneksi
    import database as db

class TestDatabaseFunctions(unittest.TestCase):

    # Set up Mock Collection sebelum setiap tes
    def setUp(self):
        # Membuat mock untuk users_collection dan logs_collection
        self.mock_users_collection = MagicMock()
        self.mock_logs_collection = MagicMock()
        db.users_collection = self.mock_users_collection
        db.logs_collection = self.mock_logs_collection

    def test_register_user_success(self):
        user_id = 123
        first_name = "TestUser"
        username = "tester"
        
        # Panggil fungsi
        db.register_user(user_id, first_name, username)
        
        # Assert bahwa update_one dipanggil sekali dengan argumen yang benar
        self.mock_users_collection.update_one.assert_called_once()
        args, kwargs = self.mock_users_collection.update_one.call_args
        
        self.assertEqual(args[0], {"user_id": user_id})
        self.assertIn("$set", args[1])
        self.assertIn("first_name", args[1]["$set"])
        self.assertIn("username", args[1]["$set"])
        self.assertTrue(kwargs["upsert"])

    def test_add_jadwal_new(self):
        user_id = 123
        jam = "07:00"
        obat = "Rifampisin"
        
        # Mock find_one untuk mengindikasikan tidak ada duplikat
        self.mock_users_collection.find_one.return_value = None
        
        result = db.add_jadwal(user_id, jam, obat)
        
        # Assert bahwa find_one dipanggil
        self.mock_users_collection.find_one.assert_called_once()
        # Assert bahwa update_one dipanggil untuk menambah jadwal
        self.mock_users_collection.update_one.assert_called_once_with(
            {"user_id": user_id},
            {"$push": {"jadwal_obat": {"jam": jam, "obat": obat}}}
        )
        self.assertTrue(result) # Harus sukses

    def test_add_jadwal_duplicate(self):
        user_id = 123
        jam = "07:00"
        obat = "Rifampisin"
        
        # Mock find_one untuk mengindikasikan ada duplikat
        self.mock_users_collection.find_one.return_value = {"_id": "mock_id"}
        
        result = db.add_jadwal(user_id, jam, obat)
        
        # Assert bahwa update_one tidak dipanggil
        self.mock_users_collection.update_one.assert_not_called()
        self.assertFalse(result) # Harus gagal

    def test_get_jadwal_found(self):
        user_id = 123
        mock_jadwal = [{"jam": "08:00", "obat": "ObatA"}]
        
        # Mock find_one untuk mengembalikan dokumen user
        self.mock_users_collection.find_one.return_value = {"user_id": user_id, "jadwal_obat": mock_jadwal}
        
        result = db.get_jadwal(user_id)
        
        self.mock_users_collection.find_one.assert_called_once()
        self.assertEqual(result, mock_jadwal)

    def test_get_jadwal_not_found(self):
        user_id = 999
        
        # Mock find_one untuk mengembalikan None (user tidak ada)
        self.mock_users_collection.find_one.return_value = None
        
        result = db.get_jadwal(user_id)
        
        self.mock_users_collection.find_one.assert_called_once()
        self.assertEqual(result, []) # Harus mengembalikan list kosong

    def test_delete_jadwal_with_obat(self):
        user_id = 123
        jam = "09:00"
        obat = "ObatB"
        
        # Mock modified_count dari update_one result
        mock_result = MagicMock()
        mock_result.modified_count = 1
        self.mock_users_collection.update_one.return_value = mock_result
        
        count = db.delete_jadwal(user_id, jam, obat)
        
        self.mock_users_collection.update_one.assert_called_once_with(
            {"user_id": user_id},
            {"$pull": {"jadwal_obat": {"jam": jam, "obat": obat}}}
        )
        self.assertEqual(count, 1)

    def test_log_minum_obat(self):
        user_id = 123
        obat = "ObatX"
        status = "tepat_waktu"
        
        # Mocking datetime.now untuk memastikan waktu dicatat
        with patch('datetime.datetime') as mock_dt:
            mock_dt.now.return_value = datetime.datetime(2025, 1, 1, 10, 0, 0)
            mock_dt.now.side_effect = lambda tz: mock_dt.now.return_value.replace(tzinfo=pytz.timezone("Asia/Jakarta")) if tz else mock_dt.now.return_value

            db.log_minum_obat(user_id, obat, status)
            
            self.mock_logs_collection.insert_one.assert_called_once()
            args, _ = self.mock_logs_collection.insert_one.call_args
            log_data = args[0]
            
            self.assertEqual(log_data["user_id"], user_id)
            self.assertEqual(log_data["obat"], obat)
            self.assertEqual(log_data["status"], status)
            # Waktu akan sulit diuji karena memakai pytz, cukup pastikan key ada
            self.assertIn("waktu", log_data)
            
    def test_get_total_logs(self):
        user_id = 123
        mock_count = 5
        
        self.mock_logs_collection.count_documents.return_value = mock_count
        
        total = db.get_total_logs(user_id)
        
        self.mock_logs_collection.count_documents.assert_called_once_with({"user_id": user_id})
        self.assertEqual(total, mock_count)

if __name__ == '__main__':
    unittest.main()