# Aplikasi GUI Toko Sederhana (Python + Tkinter + CSV)

Aplikasi kasir (POS) dan manajemen toko sederhana menggunakan pustaka standar Python (`tkinter`, `ttk`, `csv`, `hashlib`) tanpa library eksternal.

## Cara Menjalankan

```bash
python main.py
```

## Akun Bawaan (Otomatis Dibuat Saat Pertama Dijalankan)

| Peran | Username | Password |
| :--- | :--- | :--- |
| Admin | `admin` | `admin123` |
| Kasir | `kasir1` | `kasir123` |

> **Catatan:** Saat aplikasi dibuka, halaman **Kasir** langsung tampil dan transaksi bisa langsung dilakukan dengan kasir default (`Kasir`). Jika ingin mencatat nama kasir tertentu di struk dan riwayat, gunakan tombol **Login / Ganti Kasir**.

## Fitur Utama

1. **Kasir (POS)**
   - Pencarian barang cepat berdasarkan kode atau nama.
   - Keranjang belanja (tambah, ubah qty, hapus item, kosongkan) dengan validasi stok otomatis.
   - Hitung total & kembalian otomatis + tombol nominal cepat (`Uang Pas`, `+10.000`, `+50.000`, `+100.000`).
   - Stok barang otomatis berkurang setelah pembayaran berhasil.
   - Jendela **Preview Struk** dengan tombol **Simpan ke `.txt`**.
2. **Panel Admin** *(dilindungi login Admin)*
   - **Barang & Stok:** tambah, ubah, hapus barang, dan tambah/kurangi stok cepat.
   - **Akun Kasir & Admin:** tambah akun kasir/admin baru, edit nama, reset password, hapus akun.
   - **Riwayat & Export CSV:** filter berdasarkan tanggal atau kata kunci, lihat detail item & preview ulang struk, serta export **Ringkasan Transaksi** atau **Detail Item** ke file `.csv`.

## Struktur Data CSV (`data/`)
Akan otomatis di-create ketika dijalankan pertama kali
- `data/produk.csv` — daftar barang dan stok
- `data/users.csv` — daftar akun Admin & Kasir (password terenkripsi hash SHA-256 + salt)
- `data/transaksi.csv` — ringkasan transaksi
- `data/transaksi_detail.csv` — rincian item per transaksi
