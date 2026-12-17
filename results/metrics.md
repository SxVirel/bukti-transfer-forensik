# Hasil eksperimen bukti transfer palsu

Data: 100 asli (50 kalibrasi, 50 uji), 60 palsu per jenis edit, kanal C0/C1/C2.
Ambang utama dikalibrasi per kanal pada bukti asli set kalibrasi (FPR <= 5%).

## TPR (tingkat deteksi) per metode, edit, kanal - kalibrasi per kanal

| Metode | Kanal | E1 font sama | E2 tempelan | E3 font lain | Semua E1-E3 | E4 presisi (eksplorasi) | FPR asli |
|---|---|---|---|---|---|---|---|
| ELA | C0 | 82% | 100% | 78% | 87% | 58% | 14% |
| ELA | C1 | 50% | 43% | 50% | 48% | 12% | 6% |
| ELA | C2 | 47% | 33% | 38% | 39% | 8% | 6% |
| Metadata | C0 | 50% | 50% | 50% | 50% | 50% | 0% |
| Metadata | C1 | 0% | 0% | 0% | 0% | 0% | 0% |
| Metadata | C2 | 0% | 0% | 0% | 0% | 0% | 0% |
| Tipografi | C0 | 95% | 97% | 97% | 96% | 5% | 6% |
| Tipografi | C1 | 98% | 93% | 100% | 97% | 3% | 4% |
| Tipografi | C2 | 97% | 95% | 100% | 97% | 3% | 4% |
| Gabungan | C0 | 98% | 100% | 100% | 99% | 60% | 20% |
| Gabungan | C1 | 100% | 93% | 100% | 98% | 13% | 10% |
| Gabungan | C2 | 98% | 95% | 100% | 98% | 10% | 10% |

## AUC per metode, edit, kanal

| Metode | Kanal | E1 | E2 | E3 | Semua E1-E3 | E4 |
|---|---|---|---|---|---|---|
| ELA | C0 | 0.92 | 1.00 | 0.90 | 0.94 | 0.78 |
| ELA | C1 | 0.84 | 0.82 | 0.87 | 0.84 | 0.59 |
| ELA | C2 | 0.86 | 0.80 | 0.82 | 0.83 | 0.58 |
| Metadata | C0 | 0.75 | 0.75 | 0.75 | 0.75 | 0.75 |
| Metadata | C1 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 |
| Metadata | C2 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 |
| Tipografi | C0 | 0.99 | 1.00 | 1.00 | 1.00 | 0.49 |
| Tipografi | C1 | 0.96 | 0.96 | 0.97 | 0.97 | 0.48 |
| Tipografi | C2 | 0.96 | 0.96 | 0.97 | 0.97 | 0.46 |

## Metadata menurut tipe penyerang (TPR)

| Kanal | Ceroboh (JPEG q90 + tag editor) | Hati-hati (PNG tanpa metadata) |
|---|---|---|
| C0 | 100% | 0% |
| C1 | 0% | 0% |
| C2 | 0% | 0% |

## ELA dan Tipografi menurut tipe penyerang (TPR, per edit)

| Metode | Kanal | Tipe | E1 | E2 | E3 | E4 (eksplorasi) |
|---|---|---|---|---|---|---|
| ELA | C0 | ceroboh | 100% | 100% | 100% | 100% |
| ELA | C0 | hati-hati | 63% | 100% | 57% | 17% |
| ELA | C1 | ceroboh | 57% | 33% | 47% | 10% |
| ELA | C1 | hati-hati | 43% | 53% | 53% | 13% |
| ELA | C2 | ceroboh | 53% | 30% | 37% | 7% |
| ELA | C2 | hati-hati | 40% | 37% | 40% | 10% |
| Tipografi | C0 | ceroboh | 97% | 100% | 93% | 3% |
| Tipografi | C0 | hati-hati | 93% | 93% | 100% | 7% |
| Tipografi | C1 | ceroboh | 97% | 93% | 100% | 3% |
| Tipografi | C1 | hati-hati | 100% | 93% | 100% | 3% |
| Tipografi | C2 | ceroboh | 93% | 93% | 100% | 3% |
| Tipografi | C2 | hati-hati | 100% | 97% | 100% | 3% |

## Kalibrasi naif (profil dan ambang dari C0 dipakai di C1/C2)

| Metode | Kanal | TPR semua palsu | FPR asli |
|---|---|---|---|
| ELA | C0 | 87% | 14% |
| ELA | C1 | 100% | 100% |
| ELA | C2 | 100% | 100% |
| Metadata | C0 | 50% | 0% |
| Metadata | C1 | 0% | 0% |
| Metadata | C2 | 0% | 0% |
| Tipografi | C0 | 96% | 6% |
| Tipografi | C1 | 100% | 100% |
| Tipografi | C2 | 100% | 100% |

## Hipotesis

```
{
  "H1": {
    "turun_pp": 56.7,
    "didukung": true
  },
  "H2": {
    "auc_C1_C2": [
      0.5,
      0.5
    ],
    "didukung": true
  },
  "H3a_tahan_kompresi_E3": {
    "turun_pp_C1_C2": [
      -3.3,
      -3.3
    ],
    "m3_terbaik_di_E3": true,
    "didukung": true
  },
  "H3b_lemah_di_E1": {
    "tpr_M3_E1": [
      95.0,
      98.3,
      96.7
    ],
    "didukung": false
  },
  "Eksplorasi_E4_presisi": {
    "M1|C0": 58.3,
    "M1|C1": 11.7,
    "M1|C2": 8.3,
    "M2|C0": 50.0,
    "M2|C1": 0.0,
    "M2|C2": 0.0,
    "M3|C0": 5.0,
    "M3|C1": 3.3,
    "M3|C2": 3.3,
    "ANY|C0": 60.0,
    "ANY|C1": 13.3,
    "ANY|C2": 10.0
  }
}
```

## Ambang utama

```
{
  "C0": {
    "M1": 1.2797351056948414,
    "M2": 0.0,
    "M3": 2.7872418531600167
  },
  "C1": {
    "M1": 1.3411331275103293,
    "M2": 0.0,
    "M3": 2.944528178809994
  },
  "C2": {
    "M1": 1.3790858961947967,
    "M2": 0.0,
    "M3": 2.944528178809994
  }
}
```
