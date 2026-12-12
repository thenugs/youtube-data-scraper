# ⚠️ DEPRECATED / CONSOLIDATED — YouTube Data Scraper (Legacy Streamlit App)

> **Status**: **Consolidated into [`asisten-seo-youtube`](../asisten-seo-youtube)**  
> Seluruh fitur scraping YouTube Data API v3 (pencarian keyword/hashtag, scraper channel, filter views/durasi/upload window, multi-key rotation, riwayat, dan export CSV/JSON) kini telah **terintegrasi penuh** ke dalam repositori produksi **`asisten-seo-youtube`** (`Node.js 24.x`, zero-dependency) bersama Studio SEO AI.

---

## 🔄 Panduan Migrasi

Gunakan repositori utama **`../asisten-seo-youtube`** untuk seluruh riset kompetitor dan optimasi SEO YouTube:
- **Workspace Terpadu**: Buka tab **Riset Kompetitor YouTube** di dashboard `asisten-seo-youtube`, lalu gunakan tombol **🚀 Gunakan untuk Riset SEO** untuk langsung mengirim video kompetitor terpilih ke generator judul/deskripsi/tags AI.
- **Konfigurasi Key Aman**: API key YouTube Data API v3 disimpan di `localStorage` browser atau environment variable server (`YOUTUBE_API_KEY` / `YOUTUBE_API_KEYS`) — **tidak lagi ditulis sebagai plaintext `api_keys.json` di disk**.
- **Siap Serverless & Container**: Berjalan mulus di Docker (`node:24-alpine`), Render (`24.0.0`), dan Vercel tanpa dependensi Python/Streamlit/Pandas atau filesystem lokal.

---

## 🚨 Catatan Keamanan Aplikasi Legacy Ini

Aplikasi Streamlit legacy di repositori ini **tidak lagi direkomendasikan untuk produksi** karena keterbatasan berikut:
1. **Hardcoded Plaintext Password**: `app.py` mengandung password plaintext (`PASSWORD_RAHASIA = "smk"`) yang tertanam langsung di source code.
2. **Plaintext API Key di Disk**: Penyimpanan `api_keys.json` dan `history/*.json` secara lokal tidak aman untuk repositori publik dan tidak kompatibel dengan platform serverless/ephemeral.
3. **Duplikat Tidak Terlacak**: Folder saudara `../youtube_scraper` merupakan salinan duplikat tidak terlacak (*untracked duplicate*) dari repositori ini. Tidak ada penghapusan otomatis yang dilakukan — silakan arsipkan atau hapus secara manual jika sudah tidak diperlukan.

---

## 📌 Status Pengembangan

- Tidak ada fitur baru yang akan ditambahkan ke repositori ini.
- Seluruh pembaruan, pengujian otomatis (`npm test`), dan deployment dikelola di **`asisten-seo-youtube`**.
