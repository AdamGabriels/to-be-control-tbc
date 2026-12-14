# 💊 To Be Control — Sistem Pemantauan & Asisten Kepatuhan Obat TBC

**To Be Control** adalah aplikasi layanan berbasis Python yang dirancang untuk membantu pemantauan kepatuhan konsumsi obat pasien tuberkulosis (TBC) serta menyediakan dukungan informasi berbasis kecerdasan buatan (AI).

---

### ✨ Fitur & Arsitektur Sistem
- **`main.py` & `handlers.py`**: Menangani alur interaksi utama pengguna, perintah sistem, dan pencatatan laporan kepatuhan minum obat.
- **`ai_service.py`**: Integrasi layanan kecerdasan buatan (AI) untuk menjawab pertanyaan dan memberikan edukasi terkait pengobatan TBC secara responsif.
- **`database.py` & `mongo.py`**: Pengelolaan penyimpanan data pasien, riwayat kepatuhan, dan log interaksi menggunakan basis data MongoDB.
- **`config.py`**: Manajemen konfigurasi sistem berbasis *environment variables*.

---

### 🛠️ Teknologi yang Digunakan
- **Bahasa Pemrograman:** Python 3.11+
- **Basis Data:** MongoDB
- **Integrasi:** AI Service API & Environment Configuration (`python-dotenv`)

---

### 🚀 Cara Menjalankan di Komputer Lokal
1. **Clone repositori ini:**
   ```bash
   git clone [https://github.com/AdamGabriels/ToBeControlProject.git](https://github.com/AdamGabriels/ToBeControlProject.git)
   cd ToBeControlProject
