# Uji Ketahanan Metode Forensik Citra terhadap Kompresi Aplikasi Chat

PoC Mini Riset FORESTY Lab 2026/2027, Level 1 (Digital Forensics).

Akhir-akhir ini banyak pelaku penipuan dengan dalih memberikan transaksi palsu dengan cara mengedit nominal pada screenshot bukti transfer lalu mengirimnya lewat chat.
Aplikasi chat mengecilkan dan mengompres ulang gambar, sehingga jejak edit kadang tidak nampak dan  menghilang.
Repository ini membandingkan kemampuan ELA, analisis metadata, dan analisis tipografi dalam mendeteksi bukti palsu, sebelum dan sesudah gambar dikirim lewat chat.

## Peringatan data

- Semua gambar adalah gambar **sintetis**, dibuat oleh skrip dari template bank fiktif "Bank Dummy Nusantara".
- Tidak ada aplikasi bank asli, aplikasi chat asli, data pribadi, atau rekening nyata.
- Kanal chat hanya disimulasikan secara lokal. Tidak ada gambar yang dikirim ke layanan mana pun.

## Alur

```
receipt.py -> channels.py -> methods.py -> run_eval.py -> make_figures.py
buat gambar -> simulasikan di chat -> 3 detektor berjalan -> hitung hasil -> buat grafik
```

| File | Fungsi |
|---|---|
| `receipt.py` | Membuat screenshot 1080x2340: asli (E0) dan palsu (E1 font sama, E2 tempelan, E3 font lain, E4 presisi). Penyimpanan pelaku: ceroboh (JPEG q90 + EXIF Software) atau hati-hati (PNG). |
| `channels.py` | C0 file asli; C1 chat (sisi panjang 1600 px, JPEG q75, metadata dibuang); C2 screenshot ulang lalu C1. |
| `methods.py` | M1 ELA (q90), M2 metadata (0-2), M3 tipografi nominal. |
| `run_eval.py` | Menjalankan eksperimen penuh. Ambang per kanal = kuantil 0,95 dari 50 gambar asli kalibrasi; FPR diukur pada 50 gambar asli lain. |
| `make_figures.py` | Membuat grafik di folder hasil. |
| `demo.py` | Demo singkat dengan 3 contoh (asli, palsu ceroboh, palsu presisi) di kanal C0 dan C1. |
| `compare_runs.py` | Membandingkan hasil run host dan run Docker. |
| `test_forensik.py` | 13 unit test untuk generator, kanal, dan metode. |
| `test_demo.py` | 2 test yang memastikan demo memberi skor dan ambang yang sama dengan eksperimen. |

## Hasil utama

TPR (persen bukti palsu E1-E3 yang tertangkap) di kanal C0 / C1 / C2:

| Metode | C0 | C1 | C2 |
|---|---|---|---|
| ELA | 87 | 48 | 39 |
| Metadata | 50 | 0 | 0 |
| Tipografi | 96 | 97 | 97 |
| Gabungan | 99 | 98 | 98 |

- Metadata hilang total setelah lewat chat (AUC 0,50 di C1).
- ELA turun tajam; pada tempelan (E2) dari 100% menjadi 43%.
- Tipografi bertahan, tetapi edit presisi (E4) hampir tidak tertangkap (3% di C1).
- Ambang dari C0 yang dipakai mentah di C1/C2 membuat ELA dan tipografi menuduh 100% bukti asli. Ambang harus dikalibrasi per kanal.

Angka lengkap ada di: `results/metrics.md`.

## Cara menjalankan

Kebutuhan: Python 3.12 atau lebih baru, dan font Segoe UI, Arial, serta Open Sans di `C:\Windows\Fonts`.
Font tidak disertakan di repo karena berlisensi. Lokasi font bisa diganti lewat variabel `FONT_DIR`.

```powershell
pip install -r requirements.txt
python run_eval.py data results
python make_figures.py data results
python demo.py
python test_forensik.py
python test_demo.py
```

Folder `data/` (sekitar 1.020 gambar, 90 MB) tidak diunggah. Perintah `run_eval.py` membuatnya ulang.

### Docker (lingkungan uji terisolasi, tanpa jaringan)

```powershell
docker build -t forensik-poc .
docker run --rm --network none -v "<path folder ini>:/work" -v "C:/Windows/Fonts:/fonts:ro" forensik-poc
python compare_runs.py results results_docker
```

Run Docker menulis ke `data_docker/` dan `results_docker/`. Hasil run host dan run Docker identik.

## Keterbatasan

- Yang digunakan untuk testing dalah satu template bank fiktif menggunakan skrip dan kanal chat yang disimulasikan, bukan aplikasi asli.
- Tidak mencakup bukti buatan model AI generatif, edit nama/rekening, atau metode deep learning.
- Edit presisi (E4) masih lolos dari ketiga metode yang sudah di lakukan.

## Deklarasi penggunaan AI

Menggunakan AI secara terbatas untuk brainstorming awal / cek tata bahasa 
Alat & bagiannya: Claude (Anthropic) melalui Claude Code, untuk: (1) brainstorming ide dan topik awal; (2) meringkas jurnal referensi; (3) merapikan tata bahasa Bab 1 dan 2; (4) review singkat seluruh isi dokumen untuk mengecek adanya typo atau duplikasi data dan kata).

## Penulis

Farel Gian Pratama, FORESTY Lab Open Recruitment 2026/2027.
