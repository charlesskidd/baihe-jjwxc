#!/usr/bin/env python3
"""Build the standalone jjwxc-gl GitHub Pages site (local only, no push).

Sources merged (all already collected; nothing is re-fetched here):
  - benzenbu source/jjwxc_gl_special_shelf.json.gz  (Rak Istimewa JJWXC GL, 23,223)
  - charlesskidd data/rak/jjwxc-*.json               (JJWXC shelves, extras not in benzenbu)
  - /workspace/baihe/jjwxc_gl/details.jsonl           (newly collected novels, desktop onebook.php)
Novels matching 52shuku (repo union + live list index when available) are excluded.
"""
import json, gzip, glob, re, os, shutil, collections, unicodedata, html

BASE = "/workspace/baihe"
SITE = BASE + "/jjwxc-gl"
BUILD = BASE + "/jjwxc-gl-build"
CHUNK = 1000

def nz(s):
    s = unicodedata.normalize("NFKC", s or "")
    return re.sub(r"[\s\u3000]", "", s).lower()

def core(s):
    s = nz(s)
    s = re.sub(r"[\(（\[［【〔].*?[\)）\]］】〕]", "", s)
    s = re.sub(r"(gl|百合|yuri)", "", s)
    return re.sub(r"[^\w\u4e00-\u9fff]", "", s)

def auth(s):
    m = re.search(r"\(([^)]+)\)\s*$", s or "")
    return nz(m.group(1) if m else (s or ""))

def load_52():
    items = []
    for x in json.load(gzip.open(BASE + "/benzenbu-baihe-book/source/novels.json.gz")):
        items.append((x["title_zh"], x["author_zh"]))
    for f in glob.glob(BASE + "/charlesskidd-baihe-book/data/rak/*.json"):
        for b in json.load(open(f)):
            if "52shuku" in b.get("u", ""):
                items.append(((b.get("o") or "").split(" · ")[0], b.get("a", "")))
    live = BASE + "/data52/shuku52_gl_index.json"
    live_n = 0
    if os.path.exists(live):
        for it in json.load(open(live))["items"]:
            items.append((it["title"], it["author"])); live_n += 1
    ta = set((core(t), auth(a)) for t, a in items)
    t_only = set(core(t) for t, a in items)
    return ta, t_only, len(items), live_n

TAGMAP = {}
def tag_id(tags_zh, tags_id):
    out = []
    for i, z in enumerate(tags_zh):
        v = tags_id[i] if tags_id and i < len(tags_id) else ""
        out.append(v or TAGMAP.get(z, ""))
    return out

def load_all():
    src = json.load(gzip.open(BASE + "/benzenbu-baihe-book/source/jjwxc_gl_special_shelf.json.gz"))["novels"]
    for x in src:
        if len(x["tags_zh"]) == len(x["tags_id"]):
            for a, b in zip(x["tags_zh"], x["tags_id"]):
                TAGMAP.setdefault(a, b)
    recs = {}
    for x in src:
        r = dict(x)
        r["origin_set"] = "benzenbu-istimewa"
        r["has_vip"] = None
        recs[str(x["novel_id"])] = r
    # charlesskidd extras
    ck = {}
    for f in glob.glob(BASE + "/charlesskidd-baihe-book/data/rak/jjwxc-*.json"):
        for b in json.load(open(f)):
            m = re.search(r"book2/(\d+)", b.get("u", ""))
            if m: ck[m.group(1)] = b
    extra = 0
    for nid, b in ck.items():
        if nid in recs: continue
        o = b.get("o") or ""
        zh = o.split(" · ")[0]
        a = b.get("a", "")
        m = re.search(r"\(([^)]+)\)\s*$", a)
        wc = int(b.get("wc") or 0)
        gtxt = b.get("g") or ""
        era_guess = {"Modern": "近代现代", "Kuno": "古色古香"}.get(gtxt, "")
        recs[nid] = {
            "novel_id": nid, "title_zh": zh, "title_id": b.get("t", ""), "author": m.group(1) if m else a,
            "author_id": "", "author_url": "", "url": "https://www.jjwxc.net/onebook.php?novelid=" + nid,
            "era": era_guess, "era_id": {"近代现代": "Modern", "古色古香": "Kuno"}.get(era_guess, gtxt or "Tidak ditentukan"),
            "category": "", "category_id": "", "origin": "", "origin_id": "", "viewpoint": "", "viewpoint_id": "",
            "type_zh": "", "status": b.get("s", ""), "status_zh": "", "word_count": wc, "chapter_count": 0,
            "page_estimate": round(wc / 3000), "score": int(b.get("sc") or 0), "favorites": int(b.get("cc") or 0),
            "tags_zh": [], "tags_id": b.get("gt") or b.get("tg") or [], "synopsis_zh": "", "synopsis_id": b.get("sy", ""),
            "synopsis_missing_on_source": False, "cover_url": b.get("cv") or b.get("cover_url") or b.get("cover") or b.get("img") or "", "is_favorite_author": False,
            "origin_set": "charlesskidd-jjwxc", "has_vip": None,
        }
        extra += 1
    # newly collected
    new = 0
    p = BASE + "/jjwxc_gl/details.jsonl"
    if os.path.exists(p):
        for ln in open(p):
            try: x = json.loads(ln)
            except Exception: continue
            if x.get("_unavailable") or x.get("orientation") != "百合":
                continue
            nid = str(x["novel_id"])
            if nid in recs:
                continue
            x = dict(x); x["origin_set"] = "baru"
            x["tags_id"] = tag_id(x.get("tags_zh") or [], x.get("tags_id") or [])
            recs[nid] = x
            new += 1
    return recs, extra, new

ERA_ID = {"近代现代": "Modern", "古色古香": "Kuno", "架空历史": "Sejarah fiktif", "幻想未来": "Fantasi & masa depan"}

SHELVES = [
    # slug, name, description, predicate
    ("modern", "Modern", "Berlatar modern (近代现代).", lambda r: r["era"] == "近代现代"),
    ("kuno", "Kuno", "Berlatar kuno klasik (古色古香).", lambda r: r["era"] == "古色古香"),
    ("sejarah-fiktif", "Sejarah Fiktif", "Berlatar sejarah fiktif / kerajaan rekaan (架空历史).", lambda r: r["era"] == "架空历史"),
    ("fantasi-masa-depan", "Fantasi & Masa Depan", "Berlatar fantasi atau masa depan (幻想未来).", lambda r: r["era"] == "幻想未来"),
    ("xianxia", "Xianxia & Kultivasi", "仙侠修真, dunia persilatan, dan kultivasi.", lambda r: has(r, "仙侠修真", "江湖", "武侠") or r.get("category") in ("仙侠", "武侠")),
    ("kampus", "Kampus & Sekolah", "Cerita kampus, sekolah, dan masa muda.", lambda r: has(r, "校园", "学霸")),
    ("hiburan", "Dunia Hiburan", "娱乐圈, variety show, live streaming.", lambda r: has(r, "娱乐圈", "综艺", "直播")),
    ("transmigrasi", "Transmigrasi", "穿越时空, 穿书, lintas dunia.", lambda r: has(r, "穿越时空", "穿书", "古穿今")),
    ("quick-transmigration", "Quick Transmigration", "快穿: berpindah dari satu dunia ke dunia lain.", lambda r: has(r, "快穿")),
    ("reinkarnasi", "Reinkarnasi & Kelahiran Kembali", "重生, 转生, 前世今生.", lambda r: has(r, "重生", "转生", "前世今生")),
    ("abo", "ABO", "Dunia ABO / omegaverse.", lambda r: has(r, "ABO", "哨向")),
    ("manis", "Cerita Manis", "甜文: romansa manis.", lambda r: has(r, "甜文")),
    ("angst", "Angst", "虐文: romansa penuh luka.", lambda r: has(r, "虐文")),
    ("apokaliptik", "Apokaliptik & Kiamat", "末世, 废土, bertahan hidup.", lambda r: has(r, "末世", "废土")),
    ("pertanian", "Pertanian & Membangun", "种田文, 田园, 基建.", lambda r: has(r, "种田文", "田园", "基建")),
    ("sistem", "Sistem", "Tokoh dengan sistem.", lambda r: has(r, "系统")),
    ("infinite-flow", "Infinite Flow", "无限流 dan dunia permainan.", lambda r: has(r, "无限流")),
    ("misteri-horor", "Misteri & Horor", "悬疑推理, 惊悚, 灵异神怪.", lambda r: has(r, "悬疑推理", "惊悚", "灵异神怪", "规则怪谈") or r.get("category") in ("悬疑", "惊悚")),
    ("scifi", "Fiksi Ilmiah & Antariksa", "科幻, 星际, 机甲.", lambda r: has(r, "科幻", "星际", "机甲") or r.get("category") == "科幻"),
    ("fantasi", "Fantasi", "魔幻, 西幻, 东方玄幻, dunia fantasi.", lambda r: has(r, "魔幻", "西幻", "东方玄幻", "古代幻想", "异世大陆")),
    ("urban", "Urban & Kehidupan Kota", "都市, 职场, 豪门世家.", lambda r: has(r, "都市", "职场", "豪门世家")),
    ("istana", "Istana & Bangsawan", "宫廷侯爵, 宫斗, 朝堂.", lambda r: has(r, "宫廷侯爵", "宫斗", "朝堂", "宅斗")),
    ("harem-kuat", "Tokoh Sama-sama Kuat", "强强, 女强.", lambda r: has(r, "强强", "女强")),
    ("game", "Game & Esports", "游戏网游, 电竞.", lambda r: has(r, "游戏网游", "电竞") or r.get("category") == "游戏"),
    ("turunan", "Karya Turunan (Fanfiksi)", "衍生: karya berdasarkan karya lain.", lambda r: r.get("origin") == "衍生"),
]

def has(r, *tags):
    tz = r.get("tags_zh") or []
    return any(t in tz for t in tags)

def pop_key(r):
    return (-int(r.get("favorites") or 0), -int(r.get("score") or 0), str(r["novel_id"]))

def card(r, d):
    return {
        "i": str(r["novel_id"]), "z": r.get("title_zh", ""), "t": r.get("title_id", ""),
        "a": r.get("author", ""), "aid": str(r.get("author_id") or ""),
        "u": "https://www.jjwxc.net/onebook.php?novelid=" + str(r["novel_id"]),
        "w": int(r.get("word_count") or 0), "c": int(r.get("chapter_count") or 0),
        "p": int(r.get("page_estimate") or 0),
        "s": r.get("status", ""), "e": r.get("era_id") or ERA_ID.get(r.get("era", ""), "Tidak ditentukan"),
        "k": r.get("category", ""), "o": r.get("origin", ""),
        "gz": r.get("tags_zh") or [], "g": r.get("tags_id") or [],
        "f": int(r.get("favorites") or 0), "sc": int(r.get("score") or 0),
        "vip": r.get("has_vip"), "vc": r.get("vip_chapter_count"), "fc": r.get("free_chapter_count"),
        "cv": r.get("cover_url", ""), "src": r.get("origin_set"), "d": d,
    }

def detail(r):
    return {"i": str(r["novel_id"]), "sz": r.get("synopsis_zh", ""), "si": r.get("synopsis_id", ""),
            "sm": bool(r.get("synopsis_missing_on_source")), "v": r.get("viewpoint_id") or r.get("viewpoint", ""),
            "ol": r.get("one_line_intro", ""), "se": r.get("series", "")}

HEAD = """<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{title}</title>
<link rel="stylesheet" href="{root}assets/style.css">
</head>
<body>
<header class="top"><a class="brand" href="{root}index.html"><span class="logo">GL</span><span>Rak JJWXC GL</span></a>
<nav><a href="{root}index.html">Beranda</a><a href="{root}semua.html">Semua Novel</a><a href="{root}penulis.html">Penulis Favorit</a></nav></header>
<main>
"""
FOOT = """</main>
<footer>Rak JJWXC GL · novel GL dari JJWXC yang tidak ada di 52shuku · arsip pribadi (noindex, nofollow)</footer>
<script>window.SITE={cfg};</script>
<script src="{root}assets/app.js"></script>
</body>
</html>
"""

def page(path, title, body, cfg, root=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    h = HEAD.format(title=html.escape(title), root=root) + body + FOOT.replace("{cfg}", json.dumps(cfg, ensure_ascii=False)).replace("{root}", root)
    assert '<meta name="robots" content="noindex, nofollow">' in h
    open(path, "w").write(h)

FILTERS = """
<section class="filters" id="filters">
  <input id="q" type="search" placeholder="Cari judul, penulis, atau tag (mis. apokaliptik, abo, pertanian, kampus)…" autocomplete="off">
  <div class="frow">
    <label>Status <select id="f-status"><option value="">Semua</option><option>Tamat</option><option>Berlanjut</option><option>Ditunda</option></select></label>
    <label>VIP <select id="f-vip"><option value="">Semua</option><option value="vip">Ada bab VIP</option><option value="free">Tanpa bab VIP</option><option value="unknown">Belum diketahui</option></select></label>
    <label>Jumlah bab <select id="f-chap"><option value="">Semua</option><option value="0-99">&lt; 100 bab</option><option value="100-200">100–200 bab</option><option value="201-300">201–300 bab</option><option value="301-">&gt; 300 bab</option></select></label>
    <label>Jumlah kata <select id="f-words"><option value="">Semua</option><option value="0-99999">&lt; 100 ribu</option><option value="100000-299999">100–300 ribu</option><option value="300000-599999">300–600 ribu</option><option value="600000-999999">600 ribu–1 juta</option><option value="1000000-">≥ 1 juta</option></select></label>
    <label>Urutkan <select id="f-sort"><option value="fav">Favorit terbanyak</option><option value="score">Skor tertinggi</option><option value="words">Terpanjang</option><option value="chap">Bab terbanyak</option></select></label>
    <button type="button" id="f-reset" class="btn">Reset</button>
  </div>
  <details class="tagbox"><summary>Filter tag <span id="tag-count"></span></summary><div id="tag-chips" class="chips"></div></details>
  <p class="info" id="info"></p>
</section>
<div id="grid" class="grid"></div>
<div id="more" class="more"></div>
<dialog id="dlg"><div class="dlg-in"><button class="dlg-x" id="dlg-x" aria-label="Tutup">×</button><div id="dlg-body"></div></div></dialog>
"""

def main():
    ta52, t52, n52, live_n = load_52()
    recs, extra, new = load_all()
    kept, drop52, drop_title = [], 0, 0
    for r in recs.values():
        key = (core(r.get("title_zh", "")), auth(r.get("author", "")))
        if r.get("origin_set") != "baru" and False:
            pass
        if key in ta52:
            drop52 += 1
            continue
        kept.append(r)
    kept.sort(key=pop_key)
    # dedupe same title+author
    seen = set(); uniq = []
    for r in kept:
        k = (nz(r.get("title_zh", "")), nz(r.get("author", "")))
        if k in seen: continue
        seen.add(k); uniq.append(r)
    kept = uniq

    if os.path.exists(SITE):
        for sub in ("data", "rak", "penulis"):
            shutil.rmtree(os.path.join(SITE, sub), ignore_errors=True)
    os.makedirs(SITE + "/data/rak", exist_ok=True)
    os.makedirs(SITE + "/data/detail", exist_ok=True)
    os.makedirs(SITE + "/assets", exist_ok=True)

    cards = []
    details = collections.defaultdict(dict)
    for idx, r in enumerate(kept):
        d = idx // 200
        cards.append(card(r, d))
        details[d][str(r["novel_id"])] = detail(r)
    for d, obj in details.items():
        json.dump(obj, open(f"{SITE}/data/detail/{d:04d}.json", "w"), ensure_ascii=False, separators=(",", ":"))

    # main chunks (popularity order)
    nchunks = (len(cards) + CHUNK - 1) // CHUNK
    for c in range(nchunks):
        json.dump(cards[c*CHUNK:(c+1)*CHUNK], open(f"{SITE}/data/rak/semua-{c+1}.json", "w"), ensure_ascii=False, separators=(",", ":"))

    shelves_meta = []
    byid = {c["i"]: c for c in cards}
    for slug, name, desc, pred in SHELVES:
        ids = [str(r["novel_id"]) for r in kept if pred(r)]
        parts = (len(ids) + CHUNK - 1) // CHUNK
        files = []
        for c in range(max(parts, 1)):
            fn = f"{slug}.json" if parts <= 1 else f"{slug}-{c+1}.json"
            json.dump(ids[c*CHUNK:(c+1)*CHUNK], open(f"{SITE}/data/rak/{fn}", "w"), ensure_ascii=False, separators=(",", ":"))
            files.append("data/rak/" + fn)
        shelves_meta.append({"slug": slug, "name": name, "desc": desc, "n": len(ids), "files": files})
        body = f"""<p class="crumb"><a href="../index.html">Beranda</a> · Rak Genre</p>
<h1>{html.escape(name)}</h1><p class="lead">{html.escape(desc)} · {len(ids):,} novel, urut dari favorit terbanyak.</p>
""".replace(f"{len(ids):,}", f"{len(ids):,}".replace(",", ".")) + FILTERS
        page(f"{SITE}/rak/{slug}.html", f"{name} · Rak JJWXC GL", body, {"mode": "shelf", "root": "../", "ids": files, "chunks": nchunks}, root="../")

    # authors
    au = collections.defaultdict(lambda: {"n": 0, "f": 0, "sc": 0, "ids": [], "name": "", "aid": ""})
    for c in cards:
        k = c["aid"] or ("name:" + c["a"])
        a = au[k]; a["n"] += 1; a["f"] += c["f"]; a["sc"] += c["sc"]; a["ids"].append(c["i"]); a["name"] = c["a"]; a["aid"] = c["aid"]
    authors = sorted(au.items(), key=lambda kv: (-kv[1]["f"], -kv[1]["sc"]))
    alist = [{"k": k, "a": v["name"], "aid": v["aid"], "n": v["n"], "f": v["f"], "sc": v["sc"]} for k, v in authors]
    json.dump(alist, open(SITE + "/data/penulis.json", "w"), ensure_ascii=False, separators=(",", ":"))
    os.makedirs(SITE + "/data/penulis", exist_ok=True)
    for k, v in authors:
        if v["n"] < 2: continue
        fn = re.sub(r"[^\w-]", "_", k)
        json.dump(v["ids"], open(f"{SITE}/data/penulis/{fn}.json", "w"), ensure_ascii=False, separators=(",", ":"))

    aliases = json.load(open(BUILD + "/aliases_src.json"))
    # add Indonesian tag labels from existing dataset as aliases
    for z, i in TAGMAP.items():
        if i:
            aliases["tags"].setdefault(z, [])
            if i.lower() not in [x.lower() for x in aliases["tags"][z]]:
                aliases["tags"][z].append(i)
    json.dump(aliases, open(SITE + "/data/aliases.json", "w"), ensure_ascii=False, separators=(",", ":"))

    manifest = {"n": len(cards), "chunks": nchunks, "chunk_size": CHUNK, "shelves": shelves_meta,
                "sources": collections.Counter(c["src"] for c in cards), "detail_bucket": 200}
    json.dump(manifest, open(SITE + "/data/manifest.json", "w"), ensure_ascii=False, indent=1)

    # index
    groups = [("Latar / Era", ["modern", "kuno", "sejarah-fiktif", "fantasi-masa-depan"]),
              ("Genre & Tema", [s[0] for s in SHELVES[4:]])]
    smap = {s["slug"]: s for s in shelves_meta}
    body = f"""<section class="hero"><p class="kicker">Koleksi JJWXC · GL / 百合</p><h1>Rak JJWXC GL</h1>
<p class="lead">Novel GL dari JJWXC yang tidak ada di 52shuku, diurutkan dari yang paling banyak difavoritkan. Ketuk sampul untuk membaca sinopsis.</p>
<div class="stats"><div><b>{len(cards):,}</b><span>novel</span></div><div><b>{len(shelves_meta)}</b><span>rak genre</span></div><div><b>{sum(1 for a in alist if a['n']>=2):,}</b><span>penulis (2+ novel)</span></div></div>
<p class="cta"><a class="btn primary" href="semua.html">Buka semua novel</a> <a class="btn" href="penulis.html">Penulis Favorit</a></p></section>
<section class="features"><a class="feature" href="penulis.html"><b>✍ Penulis Favorit</b><span>Penulis GL JJWXC diurutkan dari total favorit karyanya.</span></a>
<a class="feature" href="semua.html"><b>⌕ Cari &amp; Filter</b><span>Cari dengan kata Indonesia/Inggris, filter VIP, jumlah bab, kata, status, dan tag.</span></a></section>
"""
    for gname, slugs in groups:
        body += f'<section class="shelfgroup"><h2>{gname}</h2><div class="shelves">'
        for s in slugs:
            m = smap[s]
            body += f'<a class="shelf" href="rak/{s}.html"><b>{html.escape(m["name"])}</b><span>{html.escape(m["desc"])}</span><em>{m["n"]:,} novel</em></a>'
        body += "</div></section>"
    body = body.replace(",", ".") if False else body
    page(SITE + "/index.html", "Rak JJWXC GL", body, {"mode": "home", "root": ""})

    body = f"""<p class="crumb"><a href="index.html">Beranda</a></p><h1>Semua Novel</h1>
<p class="lead">{len(cards)} novel, urut dari favorit terbanyak.</p>""" + FILTERS
    page(SITE + "/semua.html", "Semua Novel · Rak JJWXC GL", body, {"mode": "all", "root": "", "chunks": nchunks})

    body = """<p class="crumb"><a href="index.html">Beranda</a></p><h1>Penulis Favorit</h1>
<p class="lead">Penulis diurutkan dari total favorit karya GL mereka di rak ini. Ketuk nama untuk melihat semua novelnya.</p>
<input id="aq" type="search" placeholder="Cari nama penulis…" autocomplete="off">
<ol id="authors" class="authors"></ol>"""
    page(SITE + "/penulis.html", "Penulis Favorit · Rak JJWXC GL", body, {"mode": "authors", "root": ""})

    open(SITE + "/robots.txt", "w").write("User-agent: *\nDisallow: /\n")
    open(SITE + "/.nojekyll", "w").write("")
    stats = {"novels": len(cards), "dropped_in_52": drop52, "ck_extra": extra, "new": new, "n52_items": n52, "live52": live_n,
             "shelves": {s["slug"]: s["n"] for s in shelves_meta}, "authors": len(alist),
             "vip_known": sum(1 for c in cards if c["vip"] is not None)}
    json.dump(stats, open(BUILD + "/build_stats.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in stats.items() if k != "shelves"}, ensure_ascii=False))
    print(json.dumps(stats["shelves"], ensure_ascii=False))

if __name__ == "__main__":
    main()
