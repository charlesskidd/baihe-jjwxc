# Rak JJWXC GL

Situs statis katalog novel GL JJWXC. Semua halaman memakai noindex, nofollow.

## Membangun ulang

Setelah data koleksi bertambah, jalankan dari root repo:

    python3 build.py

Default sumber lokal: /workspace/baihe. Skrip hanya membaca data lokal; tidak mengambil data baru atau mengunggah perubahan.

Pratinjau:

    python3 -m http.server 8765 --directory /workspace/baihe/jjwxc-gl
