# Silangit Flight Monitor

Dashboard Streamlit ini menggunakan SerpApi Google Flights untuk mencari jadwal dan harga penerbangan satu arah pada beberapa tanggal. Pilihan bandara saat ini adalah Jakarta (CGK), Bandung (BDO), Medan (KNO), dan Silangit (DTB).

## Yang dilakukan aplikasi

- Memungkinkan pemilihan rentang tanggal keberangkatan hingga maksimal 9 hari.
- Mengirim satu pencarian SerpApi untuk setiap tanggal yang dipilih. Maksimal tiga pencarian dijalankan bersamaan.
- Menampilkan jumlah jadwal, jumlah tanggal yang memiliki harga, dan harga terendah.
- Menyaring hasil agar hanya jadwal langsung antara bandara yang dipilih yang ditampilkan.
- Menyediakan tautan untuk memeriksa jadwal lebih lanjut di Traveloka.

Rentang tanggal dipilih langsung di dashboard. Default awal dimulai pada 19 Desember 2026 (atau hari ini jika tanggal tersebut sudah lewat), dengan rentang 9 hari. Pilihan tanggal sebelum hari ini tidak tersedia.

## Persiapan

1. Pastikan Python dan pip tersedia.
2. Buat API key di akun SerpApi.
3. Isi file `.env` di folder proyek:

   ```dotenv
   SERPAPI_API_KEY=isi_api_key_serpapi_anda
   ```

   Jangan masukkan API key ke kode atau commit file `.env`. File tersebut sudah dikecualikan oleh `.gitignore`.
4. Instal dependensi:

   ```powershell
   python -m pip install -r requirements.txt
   ```

## Menjalankan dashboard

Dari folder proyek, jalankan:

```powershell
streamlit run app.py
```

Streamlit akan menampilkan alamat lokal untuk membuka dashboard di browser. Jika muncul pesan API key tidak ditemukan, periksa nama variabel `SERPAPI_API_KEY` dan pastikan `.env` berada di folder yang sama dengan `app.py`.

## Deploy ke Streamlit Community Cloud

Hubungkan repositori GitHub ke Streamlit Community Cloud dan deploy `app.py`. Koneksi GitHub hanya menyediakan kode aplikasi; API key tetap harus ditambahkan secara terpisah di **App settings → Secrets**. Masukkan:

```toml
SERPAPI_API_KEY = "isi_api_key_serpapi_anda"
```

Simpan perubahan Secrets lalu restart aplikasi. Jangan menaruh API key di kode, commit ke GitHub, atau mengirimkannya melalui chat. Aplikasi membaca key dari Streamlit Secrets saat deploy dan dari `.env` saat dijalankan secara lokal.

## Menguji satu pencarian API

Skrip `test_api.py` mengirim satu pencarian untuk tanggal 19 Desember 2026 dan mencetak status API, jumlah hasil, maskapai, nomor penerbangan, serta informasi keberangkatan dan kedatangan.

```powershell
python test_api.py
```

Skrip uji juga memerlukan `SERPAPI_API_KEY` di `.env`.

## Parameter pencarian

Dashboard mengirim permintaan ke endpoint SerpApi `https://serpapi.com/search.json` dengan parameter utama berikut:

| Parameter | Fungsi |
| --- | --- |
| `engine=google_flights` | Memilih mesin pencarian Google Flights di SerpApi. |
| `departure_id` | Kode bandara keberangkatan yang dipilih: CGK, BDO, KNO, atau DTB. |
| `arrival_id` | Kode bandara tujuan yang dipilih: CGK, BDO, KNO, atau DTB. |
| `outbound_date` | Tanggal keberangkatan yang sedang diperiksa. |
| `type=2` | Pencarian satu arah. |
| `stops=1` | Membatasi pencarian API; aplikasi kemudian hanya menampilkan hasil dengan satu segmen penerbangan. |
| `adults=1` | Satu penumpang dewasa. |
| `travel_class=1` | Kelas ekonomi. |
| `currency=IDR` | Meminta harga dalam Rupiah. |

Respons jadwal dibaca dari `best_flights` dan `other_flights`. Hasil tanpa harga tetap dapat berupa jadwal yang terdeteksi, tetapi dashboard tidak menghitungnya sebagai tanggal dengan harga.

## Memahami hasil

Data berasal dari hasil pencarian Google Flights melalui SerpApi. Jadwal atau harga yang ditampilkan bukan jaminan inventaris tiket masih tersedia atau harga akhir; ketersediaan dapat berubah. Konfirmasikan detail dan harga akhir melalui maskapai atau agen penjualan sebelum memesan.

Setiap tanggal memicu permintaan API tersendiri. Periksa kuota dan batas penggunaan pada akun SerpApi, terutama saat memperluas rentang tanggal.
