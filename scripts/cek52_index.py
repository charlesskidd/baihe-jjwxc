#!/usr/bin/env python3
"""Build compact 52shuku synopsis-check index for baihe-jjwxc."""
import os, json, glob, re, collections, unicodedata

STOP_NAME = {
    "Setelah","Sebelum","Ketika","Karena","Namun","Tetapi","Tapi","Dan","Yang","Dia","Aku","Saya",
    "Mereka","Kita","Ini","Itu","Jika","Kalau","Untuk","Dengan","Dari","Pada","Dalam","Sebagai",
    "Alpha","Omega","Beta","Modern","Sinopsis","Cerita","Novel","Bab","Tamat","Penulis","Judul",
    "Bos","Tuan","Nyonya","Nona","Kakak","Adik","Ibu","Ayah","Paman","Bibi","Putri","Pangeran",
    "Kemudian","Lalu","Akhirnya","Bahkan","Meskipun","Walaupun","Sehingga","Agar","Supaya",
    "Apakah","Mengapa","Kenapa","Bagaimana","Siapa","Dimana","Saat","Ketika","Hari","Malam",
    "Shura","Field","Sistem","Transmigrasi","Quick","Wear","CEO","VIP","GL","ABO",
    "The","And","For","With","From","This","That","When","After","Before",
    "Satu","Dua","Tiga","Semua","Setiap","Banyak","Sedikit","Sangat","Lebih","Paling",
    "Tidak","Bukan","Belum","Sudah","Akan","Bisa","Dapat","Harus","Masih","Juga","Hanya",
    "Orang","Wanita","Pria","Gadis","Anak","Keluarga","Rumah","Dunia","Hidup","Cinta",
    "Melihat","Mendengar","Berpikir","Merasa","Menjadi","Datang","Pergi","Kembali",
    "Pertama","Kedua","Ketiga","Lain","Lainnya","Sendiri","Bersama","Antara",
}

ID_STOP = set("""yang dan di ke dari untuk dengan pada adalah itu ini atau juga tidak akan sudah karena dalam
sebagai oleh ada saya kamu dia mereka kita kami aku para saat setelah sebelum lebih sangat bisa dapat
hanya masih telah belum seperti agar supaya kalau jika maka tetapi tapi namun bahwa tentang antara
sampai hingga ketika waktu hari orang seorang sebuah jadi lagi pun lah kah si sang the a of to in
adalah ialah yaitu yakni serta maupun ataupun bagi terhadap mengenai secara para""".split())

def names_of(text, limit=10):
    out, seen = [], set()
    for m in re.finditer(r"\b[A-Z][A-Za-z'’-]{1,20}(?:\s+[A-Z][A-Za-z'’-]{1,20}){1,2}\b", text or ""):
        parts = m.group(0).split()
        while parts and parts[0] in STOP_NAME:
            parts = parts[1:]
        while parts and parts[-1] in STOP_NAME:
            parts = parts[:-1]
        if len(parts) < 2:
            continue
        if any(p in STOP_NAME for p in parts):
            continue
        name = " ".join(parts)
        key = name.lower()
        if key not in seen:
            seen.add(key)
            out.append(name)
        if len(out) >= limit:
            break
    return out

def id_tokens(text):
    return [w for w in re.findall(r"[a-z]+", (text or "").lower()) if len(w) > 3 and w not in ID_STOP]

def zh_only(text):
    return "".join(re.findall(r"[\u3400-\u9fff]", text or ""))

def build(base, site, dump):
    galeri_path = os.path.join(base, "footer-repos/baihe-book/data/galeri.json")
    syn_dir = os.path.join(base, "footer-repos/baihe-book/data/galeri-syn")
    idx_path = os.path.join(base, "data52/shuku52_gl_index.json")
    galeri = json.load(open(galeri_path, encoding="utf-8"))
    books = galeri["books"]
    syn = {}
    for fn in glob.glob(os.path.join(syn_dir, "*.json")):
        syn.update(json.load(open(fn, encoding="utf-8")))
    zh_by_url = {}
    if os.path.exists(idx_path):
        idx = json.load(open(idx_path, encoding="utf-8"))
        for it in idx.get("items", []):
            zh_by_url[it.get("url")] = it.get("note") or ""

    meta, names, snippets, zhnotes = [], [], [], []
    docs = []
    df = collections.Counter()
    for b in books:
        text = syn.get(b[0], "") or ""
        toks = set(id_tokens(text + " " + str(b[1] or "") + " " + str(b[2] or "")))
        docs.append(toks)
        df.update(toks)
        url = str(b[9] or "")
        path = url.replace("https://www.52shuku.net/gl/", "").replace("http://www.52shuku.net/gl/", "")
        zh_title = str(b[2] or "").split(" · ")[0]
        meta.append([b[1] or "", zh_title, b[3] or "", path, b[5] or 0])
        names.append(names_of(text))
        snippets.append(re.sub(r"\s+", " ", text).strip()[:700])
        zhnotes.append(zh_only(zh_by_url.get(url, ""))[:160])

    vocab = sorted(w for w, c in df.items() if 2 <= c <= 700)
    vid = {w: i for i, w in enumerate(vocab)}
    posts = [[] for _ in vocab]
    for i, toks in enumerate(docs):
        for w in toks:
            j = vid.get(w)
            if j is not None:
                posts[j].append(i)
    enc = []
    for p in posts:
        deltas, prev = [], 0
        for x in p:
            deltas.append(x - prev)
            prev = x
        enc.append(deltas)

    dump("data/cek52/meta.json", {"n": len(meta), "b": meta, "nm": names})
    dump("data/cek52/terms.json", {"v": vocab, "p": enc})
    dump("data/cek52/zh.json", zhnotes)
    shard = 400
    for s in range(0, len(snippets), shard):
        dump(f"data/cek52/syn/{s // shard:02d}.json", {"s": s, "t": snippets[s:s + shard]})
    return {"n": len(meta), "vocab": len(vocab), "syn": sum(1 for b in books if syn.get(b[0]))}
