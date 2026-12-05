# ⏰ Pilopa Alarm

Aplikasi alarm desktop bergaya modern (dark UI) berbasis Python, [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), dan [pygame](https://www.pygame.org/). Setiap alarm bisa memakai lagu sendiri (MP3/WAV/OGG), keterangan, dan jadwal pengulangan per hari.

![Screenshot](docs/screenshot.png)

> Letakkan screenshot aplikasi di `docs/screenshot.png` agar gambar di atas tampil.

## ✨ Fitur

- **Jam digital & tanggal** berbahasa Indonesia, lengkap dengan info *alarm berikutnya* (mis. "dalam 2 jam 10 mnt").
- **Banyak alarm** dengan waktu, hari pengulangan, lagu, dan keterangan masing-masing.
- **Keterangan alarm**, misalnya *"Menyanyikan Indonesia Raya"*, tampil di kartu alarm dan di jendela saat alarm berbunyi.
- **Pengulangan fleksibel**: sekali, hari kerja, akhir pekan, setiap hari, atau pilih hari sendiri.
- **Pratinjau lagu** langsung dari daftar alarm maupun dari form editor.
- **Jendela alarm** dengan kontrol volume, tombol *Tunda 5 menit*, dan *Matikan*.
- **Lagu diputar sekali**: setelah lagu selesai, popup alarm menutup sendiri dan suara berhenti.
- **Alarm bertumpuk**: bila alarm berikutnya berbunyi, alarm sebelumnya otomatis dimatikan dan alarm baru yang diputar.
- **Popover bantuan** pada setiap tombol, switch, dan input.
- **Form modal selalu di atas** jendela utama dan berada di tengah layar.
- **Penyimpanan otomatis** ke `alarms.json`.

## 📋 Persyaratan

- Python 3.9 atau lebih baru
- Windows (utama), Linux/macOS (belum diuji menyeluruh)

## 🚀 Instalasi

```bash
git clone https://github.com/<username>/<nama-repo>.git
cd <nama-repo>
pip install -r requirements.txt
python alarm_app.py
```

Isi `requirements.txt`:

```
customtkinter
pygame
```

## 🕹️ Cara Pakai

1. Klik **+ Tambah Alarm**.
2. Atur **jam** dan **menit**.
3. Pilih hari pada bagian **Ulangi**. Kosongkan semua hari untuk alarm sekali. Tersedia preset *Kerja*, *Akhir Pekan*, *Semua*, dan *Reset*.
4. Klik **Pilih File Lagu** lalu pilih file audio. Tombol ▶ untuk pratinjau.
5. Isi **Keterangan** (opsional).
6. Klik **Simpan Alarm**.

Pada kartu alarm tersedia tombol ▶ pratinjau, ✏ edit, 🗑 hapus, dan switch untuk mengaktifkan atau menonaktifkan alarm.

### Perilaku alarm

| Situasi | Perilaku |
|---|---|
| Alarm tanpa hari pengulangan | Berbunyi sekali, lalu otomatis nonaktif |
| Alarm dengan hari pengulangan | Berbunyi setiap hari yang dipilih |
| Tombol **Tunda 5 mnt** | Membuat alarm sementara 5 menit lagi (dihapus otomatis setelah berbunyi) |
| Lagu selesai diputar | Popup tertutup sendiri dan suara berhenti |
| Alarm lain berbunyi saat alarm sebelumnya masih berjalan | Alarm lama dimatikan, alarm baru diputar |
| File lagu hilang/rusak | Popup tetap tampil dengan pesan error dan bunyi bel sistem |

## 💾 Data

Alarm disimpan di `alarms.json` pada folder yang sama dengan aplikasi. File ini dibuat otomatis saat alarm pertama disimpan. Path lagu disimpan apa adanya, jadi jangan memindahkan file lagu setelah alarm dibuat.

## 📦 Membuat file .exe

```bash
pip install pyinstaller
pyinstaller --noconsole --onefile --name AuroraAlarm --icon=icon.ico --collect-all customtkinter --add-data "icon.ico;." alarm_app.py
```

Hasilnya ada di `dist/AuroraAlarm.exe`.

Catatan:
- Opsi `--collect-all customtkinter` wajib agar tema CustomTkinter ikut terbungkus.
- Untuk mode `--onefile`, pastikan `alarms.json` disimpan di folder tempat `.exe` berada, bukan di folder sementara PyInstaller.
- Bila antivirus memberi peringatan palsu, coba bangun ulang dengan `--onedir`.

## 🗂️ Struktur Proyek

```
.
├── alarm_app.py       # kode utama aplikasi
├── alarms.json        # data alarm (dibuat otomatis)
├── icon.ico           # icon aplikasi (opsional)
├── requirements.txt
└── README.md
```

## 🛠️ Teknologi

- [Python](https://www.python.org/)
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) untuk antarmuka
- [pygame](https://www.pygame.org/) untuk pemutaran audio

## 📝 Catatan Penggunaan

- Aplikasi harus **tetap berjalan** agar alarm bisa berbunyi. Alarm tidak berbunyi jika aplikasi ditutup.
- Komputer yang sedang *sleep* atau *hibernate* tidak akan membunyikan alarm.
- Pastikan volume sistem tidak dalam keadaan mute.

## 📄 Lisensi

Tentukan lisensi proyek Anda (mis. [MIT](https://choosealicense.com/licenses/mit/)) dan tambahkan file `LICENSE`.
