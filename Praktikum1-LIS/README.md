# Tugas Praktikum 1 – Largest Monotonically Increasing Subsequence

## Soal

Implementasikan program untuk menyelesaikan *Largest Monotonically Increasing Subsequence* (TG 02 Tree, hal. 3), dengan contoh urutan:

```
4, 1, 13, 7, 0, 2, 8, 11, 3
```

## Pendekatan: Tree

1. Buat **root** virtual di level 0.
2. Proses bilangan satu per satu dari kiri. Setiap bilangan `a[i]` menjadi vertex baru yang dipasang sebagai **child** dari vertex `a[j]` (`j < i`, `a[j] < a[i]`) dengan **level paling dalam**. Kalau tidak ada yang memenuhi, `a[i]` menjadi child root.
3. Setiap vertex hanya punya satu parent dan tidak ada cycle, jadi hasilnya adalah **tree** (connected acyclic graph) dengan `e = v − 1`, sesuai **Teorema 2-2**.
4. Level sebuah vertex sama dengan panjang subsequence naik terpanjang yang berakhir di vertex itu.
5. **Path dari root ke vertex terdalam adalah LIS-nya.** Path ini unik menurut **Teorema 2-1**.

Kompleksitas pembentukan tree adalah O(n²). Panjang LIS lalu **diverifikasi ulang** dengan algoritma *patience sorting* O(n log n), dan program menampilkan apakah kedua hasil cocok.

Untuk menampilkan **semua** LIS, program menelusuri DAG `j → i` (dengan `j < i` dan `a[j] < a[i]`) secara mundur dari setiap vertex yang levelnya maksimum.

### Contoh tree dari soal

```
(root)  level 0
├── 4 [idx 0, level 1] *
│   ├── 13 [idx 2, level 2]
│   └── 7 [idx 3, level 2] *
│       └── 8 [idx 6, level 3] *
│           └── 11 [idx 7, level 4] *
├── 1 [idx 1, level 1]
│   └── 2 [idx 5, level 2]
│       └── 3 [idx 8, level 3]
└── 0 [idx 4, level 1]
```

Panjang LIS = **4**. Semua LIS-nya:
`4 7 8 11`, `1 7 8 11`, `1 2 8 11`, `0 2 8 11`.

## GUI interaktif (`gui.py`)

```bash
pip install pygame
python gui.py
```

### Prinsip desain

Tampilannya sengaja dibuat minimal, mengacu pada tiga referensi:

- **Visualisasi yang bercerita sendiri** ([Mike Bostock, *Visualizing Algorithms*](https://bost.ocks.org/mike/algorithms/)). Peran tiap bilangan ditunjukkan lewat warna, bukan kalimat panjang. Teks di layar hanya satu baris status, misalnya `8 → anak dari 7 · level 3`.
- **Satu bar kontrol ala media player** (seperti [VisuAlgo](https://visualgo.net/)): awal, mundur, play/pause, maju, akhir, dan slider progres.
- **Progressive disclosure** ([Nielsen Norman Group](https://www.nngroup.com/articles/progressive-disclosure/)). Opsi yang jarang dipakai disembunyikan di menu ⚙, sehingga layar utama hanya berisi input, urutan, tree, dan kontrol.

### Tata letak

| Bagian | Isi |
|--------|-----|
| Atas | kotak input, tombol *Contoh slide*, ikon dadu (urutan acak) |
| Baris urutan | bilangan berwarna sesuai perannya; klik untuk lompat ke langkah itu |
| Panggung | tree yang tumbuh beranimasi (atau grafik batang) |
| Status | satu kalimat pendek; di akhir: `Panjang LIS = 4` + chip semua LIS |
| Bawah | kontrol ⏮ ◀ ▶ ▶ ⏭, slider langkah, ⚙ pengaturan |

Arti warna: **ungu** = bilangan yang sedang masuk, **hijau** = kandidat parent, **oranye** = parent terpilih (level terdalam), **emas** = LIS.

Klik chip LIS untuk menyorot path-nya. Kalau LIS itu bukan path di tree (karena setiap vertex hanya punya satu parent), sambungannya digambar **putus-putus**. Artinya ada parent lain dengan level sama yang juga menghasilkan LIS.

Menu ⚙ berisi: arah naik/turun, `<` atau `<=`, tampilan tree/batang, kecepatan, jumlah angka acak, verifikasi O(n log n), dan simpan PNG.

Interaksi lain: scroll untuk zoom, drag untuk menggeser tree, arahkan kursor ke ikon untuk melihat tooltip.
Keyboard: `Space` play/pause, `←/→` langkah, `Home/End` awal/akhir, `Esc` tutup menu atau keluar.

## Fitur versi CLI (`main.py`)

- Menu interaktif. Cukup jalankan `python main.py` tanpa argumen.
- Sumber input: contoh dari slide, ketik manual, file, atau angka acak (bisa diberi seed).
- Input menerima pemisah spasi, koma, titik koma, atau baris baru, dan juga bilangan desimal/negatif.
- Tree ditampilkan dengan tanda `*` pada vertex yang termasuk LIS.
- Menampilkan semua LIS yang berbeda.
- Opsi **non-strict** (`<=`) dan subsequence **menurun**.
- Verifikasi otomatis dengan algoritma kedua.
- Input yang tidak valid ditangani dengan pesan error, program tidak crash.

## Cara menjalankan

```bash
python main.py                                  # menu interaktif
python main.py --example --all                  # contoh slide + semua LIS
python main.py --seq "4 1 13 7 0 2 8 11 3"
python main.py --file contoh_input.txt
python main.py --random 15 --seed 7 --all
python main.py --seq "5 5 3 3 1" --decreasing --non-strict
python main.py --help
```
