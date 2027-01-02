import os, json, collections
import page_backfill as BF

def build(base, recs, books, aa, kept, removed_short, excluded, idx, J, S, dump):
    shards = [{} for _ in range(64)]
    def add(nid, value, overwrite=False):
        nid = str(nid or "")
        if not nid.isdigit(): return
        shard = shards[int(nid) % 64]
        if overwrite or nid not in shard: shard[nid] = value

    by_sig = {}
    for b in books:
        by_sig[(S.nz(b[1]), S.nz(aa[b[3]][1]))] = str(b[0])
        add(b[0], {"a": str(aa[b[3]][0]), "c": int(b[19]) // 1000, "ok": 1}, True)

    def classify(nid, r):
        nid = str(nid)
        kind, hit = J.match_52(r.get("title_zh") or "", r.get("author") or "", idx)
        if kind in ("exact_title_author", "core_title_author", "title_only"):
            return {"missing": "Novel ini sudah ada di 52shuku dan tidak ditampilkan dalam koleksi JJWXC kami.", "url": hit["url"]}
        sig = (S.nz(r.get("title_zh")), S.nz(r.get("author")))
        if sig in by_sig:
            return {"alias": by_sig[sig]}
        typ = r.get("type_zh") or ""
        parts = typ.split("-")
        orient = r.get("orientation") or (parts[1] if len(parts) > 1 else "")
        if orient and orient != "百合":
            return {"missing": "Novel ini tidak ditampilkan karena koleksi kami hanya berisi novel GL."}
        if BF.pages(r) == 0:
            return {"missing": "Novel ini disembunyikan sementara karena jumlah halamannya belum diketahui. Data novel ini akan diambil ulang."}
        if BF.pages(r) < 50:
            return {"missing": "Novel ini disaring karena jumlah halamannya kurang dari 50."}
        return {"missing": "Novel ini tidak ditampilkan dalam koleksi kami."}

    unknown = []
    for nid, r in recs.items():
        nid = str(nid)
        if not nid.isdigit(): continue
        if str(nid) in shards[int(nid) % 64]: continue
        add(nid, classify(nid, r))
    for nid in removed_short:
        r = recs[nid]
        if BF.pages(r) == 0: unknown.append(nid)

    for path in sorted(__import__("glob").glob(base + "/jjwxc_gl/excluded_52_title_only*.jsonl")):
        for r in BF.rows(path):
            nid = str(r.get("novel_id") or "")
            if r.get("title_zh"):
                v = classify(nid, r)
                if r.get("match_52"):
                    v = {"missing": "Novel ini sudah ada di 52shuku dan tidak ditampilkan dalam koleksi JJWXC kami.", "url": r["match_52"]}
                add(nid, v)

    from author_compare import load
    import glob, re, html, unicodedata

    def extra(nid, r):
        nid = str(nid or "")
        if nid.isdigit() and nid not in shards[int(nid) % 64] and r.get("title_zh"):
            add(nid, classify(nid, r))

    for path in [base + "/jjwxc_gl/excluded_52_title_only_list.json", base + "/jjwxc-gl-build/excluded_52.json"]:
        data = load(path)
        if isinstance(data, dict): data = list(data.values())
        for r in data or []:
            if isinstance(r, dict): extra(r.get("novel_id"), r)

    for shard_path in sorted(glob.glob(base + "/jjwxc-gl/data/compare/*.json")):
        for author in (load(shard_path) or {}).values():
            for j, w, current in author.get("both", []):
                nid = str(j.get("id") or "")
                if not nid.isdigit(): continue
                url = w[1] if re.match(r"^https?://", w[1], re.I) else "https://www.52shuku.net/gl/" + (w[1][:-5] + "_2.html" if str(w[1]).endswith(".html") else w[1])
                add(nid, {"missing": "Novel ini sudah ada di 52shuku dan tidak ditampilkan dalam koleksi JJWXC kami.", "url": url})

    for path in [base + "/benzenbu-baihe-book/source/jjwxc_gl_special_shelf.json.gz", base + "/jjwxc_gl/details.jsonl"]:
        data = load(path)
        if isinstance(data, dict): data = data.get("novels", list(data.values()))
        for r in data or []:
            if isinstance(r, dict): extra(r.get("novel_id"), r)

    for repo in ("benzenbu-baihe-book", "charlesskidd-baihe-book"):
        for path in sorted(glob.glob(base + "/" + repo + "/data/rak/*.json")):
            data = load(path)
            if not isinstance(data, list): continue
            for b in data:
                if not isinstance(b, dict): continue
                m = re.search(r"jjwxc\.net/(?:book2/|onebook\.php\?novelid=)(\d+)", str(b.get("u") or ""))
                if not m: continue
                a = str(b.get("a") or "")
                am = re.search(r"\(([^()]+)\s*\)\s*$", a)
                extra(m.group(1), {"title_zh": str(b.get("o") or "").split(" · ")[0],
                                   "author": am.group(1) if am else a,
                                   "word_count": b.get("wc") or b.get("word_count") or 0})

    for path in sorted(glob.glob(J.RAW_LIST + "/*")):
        if not os.path.isfile(path): continue
        try:
            with open(path, "rb") as f: rows = J.parse_list(f.read())[1]
        except OSError: continue
        for r in rows: extra(r.get("novel_id"), r)

    for r in BF.rows(base + "/jjwxc_gl/excluded_short.jsonl"):
        nid = str(r.get("novel_id") or "")
        add(nid, {"missing": "Novel ini disaring karena jumlah halamannya kurang dari 50 atau belum diketahui."})

    confirmed = load(base + "/jjwxc-gl/scripts/confirmed_52_duplicates.json") or {}
    for nid, c in confirmed.items():
        add(nid, {"missing": "Novel ini sudah ada di 52shuku dan tidak ditampilkan dalam koleksi JJWXC kami.",
                  "url": c["shuku_url"]}, True)

    for i, shard in enumerate(shards):
        dump(f"data/jjlookup/{i:02d}.json", shard)
    BF.save_queue(recs, unknown)
