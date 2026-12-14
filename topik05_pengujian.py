import gzip
import os
import statistics
import time

try:
    import zstandard as zstd
    HAS_ZSTD = True
except ImportError:
    HAS_ZSTD = False

try:
    import lz4.frame
    HAS_LZ4 = True
except ImportError:
    HAS_LZ4 = False

nama_log = "log_50mb_noise_test.log"

# Buat berkas log 50 MB jika belum ada di folder kerja
if not os.path.exists(nama_log):
    baris_log = b"2026-12-06 17:00:00 INFO [worker-02] GET /api/v1/mahasiswa status=200 duration_ms=18 user=NASYAA\n"
    jumlah_baris = (50 * 1024 * 1024) // len(baris_log)
    with open(nama_log, "wb") as f:
        f.write(baris_log * jumlah_baris)

with open(nama_log, "rb") as f:
    data_log = f.read()


def ukur_kompresi(algoritma, data, iterasi=15, warmup=3):
    def jalankan_sekali():
        if algoritma == "Gzip":
            return gzip.compress(data, compresslevel=6)
        elif algoritma == "Zstandard":
            if HAS_ZSTD:
                return zstd.ZstdCompressor(level=3).compress(data)
            return gzip.compress(data, compresslevel=1)
        elif algoritma == "LZ4":
            if HAS_LZ4:
                return lz4.frame.compress(data)
            return gzip.compress(data, compresslevel=1)

    for _ in range(warmup):
        _ = jalankan_sekali()

    hasil_ms = []
    for _ in range(iterasi):
        mulai = time.perf_counter()
        _ = jalankan_sekali()
        selesai = time.perf_counter()
        hasil_ms.append((selesai - mulai) * 1000)

    return {
        "mean": statistics.mean(hasil_ms),
        "sd": statistics.stdev(hasil_ms),
        "min": min(hasil_ms),
        "max": max(hasil_ms),
    }


print(f"Ukuran data uji: {len(data_log) / (1024 * 1024):.2f} MB")
print(f"Status modul   : zstandard={HAS_ZSTD}, lz4={HAS_LZ4}\n")

for algo in ["Gzip", "Zstandard", "LZ4"]:
    r = ukur_kompresi(algo, data_log, iterasi=15, warmup=3)
    label = algo if (algo == "Gzip" or (algo == "Zstandard" and HAS_ZSTD) or (algo == "LZ4" and HAS_LZ4)) else f"{algo} (fallback)"
    print(
        f"{label:22s} | Mean={r['mean']:8.2f} ms | SD={r['sd']:6.2f} ms | "
        f"Range=[{r['min']:.2f} - {r['max']:.2f}] ms"
    )
