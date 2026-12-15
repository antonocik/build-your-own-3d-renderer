# build-your-own-3d-renderer

Skill [OpenHands](https://docs.openhands.dev/overview/skills) untuk membangun 3D renderer
dari nol — tanpa OpenGL, tanpa three.js, tanpa library grafis. Semua tahap pipeline ditulis
tangan.

![Hasil render referensi](preview.png)

Gambar di atas dihasilkan oleh [`assets/minimal-rasterizer.py`](.agents/skills/build-your-own-3d-renderer/assets/minimal-rasterizer.py)
di repo ini: kubus dengan depth buffer, backface culling, shading Blinn-Phong, dan output PPM,
tanpa satu pun dependensi eksternal.

**Read this in:** [English](README.en.md)

## Apa ini

Daftar tutorialnya diambil dari bagian **3D Renderer** pada
[codecrafters-io/build-your-own-x](https://github.com/codecrafters-io/build-your-own-x#build-your-own-3d-renderer)
(CC0). Daftar itu bagus untuk menemukan tutorial, tapi tidak menjawab tiga hal yang biasanya
membuat proyek renderer mandek: urutan pengerjaan yang benar, konvensi mana yang harus dipilih,
dan cara membuktikan hasil render benar tanpa hanya mengandalkan mata. Skill ini mengisi
tiga hal itu.

Skill aktif otomatis saat Anda meminta hal seperti "buat 3D renderer dari nol",
"tulis software rasterizer", "bikin ray tracer sendiri", atau "render 3D tanpa library grafis".

## Isi

```
.agents/skills/build-your-own-3d-renderer/
├── SKILL.md                       inti skill: pemilihan jalur, milestone, verifikasi
├── references/
│   ├── tutorial-catalog.md        12 tutorial, dianotasi per bahasa dan jalur
│   ├── math-primer.md             vektor, matriks, lookAt, proyeksi, barycentric
│   ├── rasterizer-pipeline.md     pipeline software rasterizer, tahap per tahap
│   ├── raytracer-pipeline.md      ray generation, interseksi, shadow, refraksi, BVH
│   └── pitfalls.md                tabel symptom → cause → fix
├── assets/
│   └── minimal-rasterizer.py      rasterizer referensi, ~400 baris, tanpa dependensi
└── scripts/
    └── check_render.py            validator hasil render, bisa dipakai sebagai gate build
```

| File | Untuk apa |
|---|---|
| `SKILL.md` | Tabel pemilihan jalur (rasterizer / ray tracer / raycaster / PBRT), milestone M0–M7 dengan acceptance check, strategi verifikasi, daftar bug yang muncul berurutan |
| `tutorial-catalog.md` | 12 tutorial dengan catatan: apa yang paling diajarkan masing-masing, kapan dipakai, dan batasannya |
| `math-primer.md` | Turunan `lookAt` dan matriks proyeksi, edge function, interpolasi perspective-correct, sRGB, plus 8 self-test numerik |
| `rasterizer-pipeline.md` | Framebuffer, clipping, triangle fill, depth test, fill rule, shading, tekstur, anti-aliasing |
| `raytracer-pipeline.md` | Kamera, interseksi sphere/plane/triangle/AABB, shadow ray, refleksi, refraksi, sampling, BVH |
| `pitfalls.md` | Gejala → penyebab → perbaikan, termasuk empat jebakan konvensi (layout matriks, handedness, winding, depth range) |
| `minimal-rasterizer.py` | Implementasi acuan yang benar dan bisa dijalankan: dipakai sebagai target milestone, oracle saat kode sendiri bermasalah, dan baseline diff |
| `check_render.py` | Mengubah "kelihatannya sudah benar" menjadi lulus/gagal: ukuran, jumlah warna, cakupan konten, bounding box, deteksi gambar kosong |

## Cara pakai

Salin skill ke repo Anda:

```bash
git clone https://github.com/antonocik/build-your-own-3d-renderer.git
mkdir -p .agents/skills
cp -r build-your-own-3d-renderer/.agents/skills/build-your-own-3d-renderer .agents/skills/
```

Setelah itu minta agent Anda, misalnya: _"buat software rasterizer di Python, render kubus
dengan depth buffer dan shading"_. Skill akan memilih jalur, memecah pekerjaan jadi milestone,
dan memverifikasi tiap tahap.

Jalankan tanpa agent juga bisa:

```bash
cd .agents/skills/build-your-own-3d-renderer

# cek matematika + uji invariansi urutan gambar
python3 assets/minimal-rasterizer.py --selftest

# render kubus 800x600 dengan 4x supersampling
python3 assets/minimal-rasterizer.py --out cube.ppm --width 800 --height 600 --ss 2

# validasi hasilnya
python3 scripts/check_render.py cube.ppm --expect-size 800x600 --min-colors 64 --save-png cube.png
```

Contoh output validator:

```console
$ python3 assets/minimal-rasterizer.py --out preview.ppm --width 640 --height 480 --ss 2
wrote preview.ppm (640x480)
$ python3 scripts/check_render.py preview.ppm
file      preview.ppm
size      640x480
colors    239 (dominant (159, 112, 118) at 12.9%)
background 100 color(s) [border], 70.0% of pixels
content   30.0%, bbox [162, 86, 520, 438]
luminance mean 111.83, stddev 36.63
PASS
```

`check_render.py` keluar dengan kode non-zero saat gambar kosong, ukurannya salah, atau
kontennya tidak sesuai harapan — jadi bisa langsung dipakai sebagai gate di CI.

## Milestone

| Tahap | Target | Check |
|---|---|---|
| M0 | Framebuffer dan output PPM | ukuran benar, gradien halus |
| M1 | Garis (DDA / Bresenham) | diagonal mencapai keempat sudut, tanpa celah |
| M2 | Fill segitiga (edge function) | dua segitiga menutup layar, tiap piksel di-shade tepat sekali |
| M3 | Rantai transform + backface culling | proyeksi satu vertex cocok dengan hitungan tangan |
| M4 | Depth buffer (`1/w`) | urutan gambar ditukar, hasilnya identik byte per byte |
| M5 | Shading Blinn-Phong | falloff halus, tidak ada face yang hitam total |
| M6 | Interpolasi perspective-correct | garis lurus pada tekstur tetap lurus |
| M7 | Near-plane clipping, sRGB, supersampling, OBJ | kamera masuk ke dalam kubus tanpa artefak |

## Tutorial yang dikurasi

| Bahasa | Tutorial | Paling cocok untuk |
|---|---|---|
| JS / pseudocode | [Computer Graphics from Scratch](https://www.gabrielgambetta.com/computer-graphics-from-scratch/00-introduction.html) | Titik awal terbaik, mencakup raytracing dan rasterization |
| C++ | [tinyrenderer](https://github.com/ssloy/tinyrenderer/wiki) | Paling cepat sampai gambar pertama |
| Java / JS | [Build your own 3D renderer](https://avik-das.github.io/build-your-own-raytracer/) | Ray tracer dengan commit referensi per pelajaran |
| C++ | [Ray Tracing in One Weekend](https://raytracing.github.io/books/RayTracingInOneWeekend.html) | Ray tracer yang hasilnya benar-benar bagus |
| C++ | [Physically Based Rendering](https://www.pbr-book.org/) | Referensi teori light transport |
| C++ | [Introduction to Ray Tracing](https://www.scratchapixel.com/lessons/3d-basic-rendering/introduction-to-ray-tracing/how-does-it-work) | Penjelasan teori dengan turunan |
| C++ | [Rasterization: a Practical Implementation](https://www.scratchapixel.com/lessons/3d-basic-rendering/rasterization-practical-implementation/overview-rasterization-algorithm) | Alasan di balik tiap langkah rasterizer |
| C++ | [Raycasting engine of Wolfenstein 3D](http://lodev.org/cgtutor/raycasting.html) | Hasil terlihat paling cepat, koridor bertekstur |
| C# / TS / JS | [3D soft engine from scratch](https://www.davrous.com/2013/06/13/tutorial-series-learning-how-to-write-a-3d-soft-engine-from-scratch-in-c-typescript-or-javascript/) | Satu engine, tiga bahasa |
| Python | [A 3D Modeller](http://aosabook.org/en/500L/a-3d-modeller.html) | Scene graph dan interaksi, bukan rasterization |
| C++ (video) | [Code-It-Yourself! 3D Graphics Engine](https://www.youtube.com/watch?v=ih20l3pJoeU) | Belajar dari video, langkah per langkah |
| Java | [Simple 3D render engine in pure Java](http://blog.rogach.org/2015/08/how-to-create-your-own-simple-3d-render-engine.html) | Versi ringkas untuk Java |

Detail tiap tutorial, termasuk batasannya, ada di
[`tutorial-catalog.md`](.agents/skills/build-your-own-3d-renderer/references/tutorial-catalog.md).

## Status

Semua 12 tautan tutorial sudah diverifikasi aktif. `minimal-rasterizer.py --selftest` lulus
9 dari 9 pemeriksaan numerik, render 800×600 selesai sekitar 1 detik (sekitar 5 detik dengan
supersampling 4x), dan hasilnya identik byte per byte antar run.

## Lisensi

Dirilis di bawah [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/), sama seperti
repo sumbernya. Daftar tutorial berasal dari `codecrafters-io/build-your-own-x`; anotasi,
kode, dan alat verifikasi di sini adalah tambahan.
