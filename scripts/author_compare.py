import os, re, json, glob, gzip, collections, unicodedata, html

BUCKETS = 64

def norm_author(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s or ""))).lower()

def normalize(s):
    s = html.unescape(unicodedata.normalize("NFKC", str(s or ""))).lower()
    s = re.sub(r"[\[(【〔［{〈<][^\])】〕］}〉>]*[\])】〕］}〉>]", "", s)
    return "".join(c for c in s if unicodedata.category(c)[0] in ("L", "N"))

def loose(s):
    n = normalize(s)
    return re.sub(r"^(?:gl|yuri)(?=[\u3400-\u9fff])|(?<=[\u3400-\u9fff])(?:gl|yuri)$", "", n)

def bucket(key):
    # FNV-1a over UTF-16 code units; author keys are ASCII, with encoded fallback.
    h = 2166136261
    b = str(key).encode("utf-16-le")
    for i in range(0, len(b), 2):
        h ^= int.from_bytes(b[i:i+2], "little")
        h = (h * 16777619) & 0xffffffff
    return h % BUCKETS

def load(path):
    try:
        if path.endswith(".jsonl"):
            out = []
            with open(path, encoding="utf-8") as f:
                for line in f:
                    try: out.append(json.loads(line))
                    except ValueError: pass
            return out
        with (gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, encoding="utf-8")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return []

def number(v):
    try: return int(float(str(v or 0).replace(",", "")))
    except ValueError: return 0

def cover(u):
    u = html.unescape(str(u or "")).strip()
    if u.startswith("//"): u = "https:" + u
    return u if re.match(r"^https?://", u, re.I) else ""

def build(base, books, aa, dump, J, removed_short=(), comparison_records=()):
    root = os.path.join(base, "jjwxc-gl")
    sf = os.path.join(root, "assets", "s52_authors.json")
    source = load(sf)
    if not isinstance(source, dict): source = {}
    by_name = {norm_author(a[1]): i for i, a in enumerate(aa)}
    by_id = {str(a[0]): i for i, a in enumerate(aa)}
    records = collections.defaultdict(dict)

    def add(x, override=False):
        nid = str(x.get("novel_id") or x.get("id") or "")
        title = str(x.get("title_zh") or x.get("title") or "").strip()
        if not nid.isdigit() or not title: return
        author = norm_author(x.get("author"))
        aid = str(x.get("author_id") or "")
        ai = by_id.get(aid) if aid else None
        if ai is None:
            ai = by_name.get(author)
            if ai is not None and aid and str(aa[ai][0]).isdigit() and aid != str(aa[ai][0]):
                # A different JJWXC author with the same name must not be merged.
                return
        if ai is None: return
        old = records[ai].get(nid, {})
        new = {
            "id": nid, "z": title,
            "t": str(x.get("title_id") or ""),
            "cv": cover(x.get("cover_url") or x.get("cv") or x.get("cover")),
            "f": x.get("favorites"),
            "sc": number(x.get("score")),
            "w": number(x.get("word_count")),
            "p": number(x.get("page_estimate")),
            "s": str(x.get("status") or {"完结":"Tamat", "连载":"Berlanjut", "暂停":"Ditunda"}.get(x.get("status_zh"), "")),
        }
        for k, v in new.items():
            if v not in (None, "", 0) or k not in old:
                if override or old.get(k) in (None, "", 0):
                    old[k] = v
        records[ai][nid] = old

    # Lowest priority: cached public listing pages.
    listings = sorted(glob.glob(base + "/raw/bookbase/*")) + sorted(glob.glob(base + "/probe/**/*.html", recursive=True))
    for path in listings:
        if not os.path.isfile(path) or "/backup_dedup/" in path: continue
        try:
            with open(path, "rb") as f: data = f.read()
            for x in J.parse_list(data)[1]: add(x)
        except OSError: pass
    for path in sorted(glob.glob(base + "/probe/bb_fav/top1000*.json")):
        for x in load(path) or []:
            if isinstance(x, dict): add(x)

    # Previously collected JJWXC books on the companion sites.
    for repo in ("benzenbu-baihe-book", "charlesskidd-baihe-book"):
        for path in sorted(glob.glob(base + "/" + repo + "/data/rak/*.json")):
            data = load(path)
            if not isinstance(data, list): continue
            for b in data:
                if not isinstance(b, dict): continue
                m = re.search(r"jjwxc\.net/(?:book2/|onebook\.php\?novelid=)(\d+)", str(b.get("u") or ""))
                if not m: continue
                a = str(b.get("a") or "")
                am = re.search(r"\(([^()]+)\)\s*$", a)
                add({"novel_id":m.group(1), "title_zh":str(b.get("o") or "").split(" · ")[0],
                     "title_id":b.get("t") or "", "author":am.group(1) if am else a,
                     "cover_url":b.get("cv") or b.get("cover_url") or b.get("cover") or b.get("img") or "",
                     "favorites":b.get("cc"), "word_count":b.get("wc"), "score":b.get("sc"), "status":b.get("s")})

    special = load(base + "/benzenbu-baihe-book/source/jjwxc_gl_special_shelf.json.gz")
    if isinstance(special, dict):
        for x in special.get("novels", []): add(x, True)

    paths = sorted(glob.glob(base + "/jjwxc_gl/excluded_52_title_only*")) + sorted(glob.glob(base + "/jjwxc-gl-build/excluded_52*.json"))
    paths += [base + "/jjwxc_gl/details.jsonl"]
    for path in paths:
        if not os.path.isfile(path): continue
        data = load(path)
        if isinstance(data, dict): data = list(data.values())
        for x in data:
            if isinstance(x, dict): add(x, True)

    current = collections.defaultdict(list)
    for b in books:
        current[b[3]].append(b)
        add({"novel_id":str(b[0]), "title_zh":b[1], "title_id":b[2],
             "author":aa[b[3]][1], "author_id":aa[b[3]][0] if str(aa[b[3]][0]).isdigit() else "",
             "cover_url":b[21], "favorites":b[8], "score":b[9], "word_count":b[4],
             "page_estimate":b[22], "status":b[6]}, True)

    confirmed_path = os.path.join(base, "jjwxc-gl", "scripts", "confirmed_52_duplicates.json")
    confirmed = load(confirmed_path) or {}
    comparison_by_author = collections.defaultdict(dict)
    for item in comparison_records:
        ai = item["author_index"]
        x = item["record"]
        nid = str(x["novel_id"])
        a = aa[ai]
        # Insert directly into the resolved author, preserving the catalog's identity.
        records[ai][nid] = {
            "id":nid, "z":x["title_zh"], "t":x["title_id"], "cv":cover(x["cover_url"]),
            "f":x["favorites"], "sc":number(x["score"]), "w":number(x["word_count"]),
            "p":number(x["page_estimate"]), "s":x["status"]}
        comparison_by_author[ai][nid] = confirmed[nid]

    aliases = collections.defaultdict(list)
    live = load(base + "/data52/shuku52_gl_index.json")
    if isinstance(live, dict):
        for it in live.get("items", []):
            note = str(it.get("note") or "")
            m = re.search(r"《([^《》]{1,120})》", note[:160])
            if m and "/" in m.group(1) and re.match(r"\s*作者", note[m.end():]):
                parts = [p.strip() for p in m.group(1).split("/") if p.strip()]
                if loose(it.get("title")) in [loose(p) for p in parts]:
                    aliases[str(it.get("url") or "")] = parts

    translations = {}
    try:
        COMPARE_TITLES = load(base + "/jjwxc-gl-build/text_overrides.json").get("compare", {})
    except Exception:
        COMPARE_TITLES = {}
    for x in load(base + "/translations/cache.jsonl") or []:
        if isinstance(x, dict) and "k" in x and "v" in x:
            translations[x["k"]] = x["v"]

    backfill = load(base + "/jjwxc_gl/covers_backfill.json")
    extra = load(base + "/jjwxc-gl-build/compare_covers.json")
    covers = {}
    for d in (backfill, extra):
        if isinstance(d, dict):
            covers.update({k:cover(v) for k,v in d.items() if isinstance(v,str) and cover(v)})

    result = {}
    for ai, a in enumerate(aa):
        names = a[10] if len(a)>10 and a[10] else ([a[1]] if len(a)>9 and a[9] else [])
        works = []
        for name in names: works.extend(source.get(name, []))
        used = set()
        pairs = {}
        index = [collections.defaultdict(list), collections.defaultdict(list)]
        current_ids = {str(b[0]) for b in current[ai]}
        displayed = {str(b[0]): (number(b[22]) if b[22] is not None else (max(1, int(b[4]/3000+0.5)) if b[4] else 0)) for b in current[ai]}
        for nid, r in records[ai].items():
            if nid in displayed:
                r["p"] = displayed[nid]
            pages = number(r.get("p")) or (round(number(r.get("w"))/3000) if number(r.get("w")) else 0)
            # Unmatched 52shuku works remain visible as 52shuku-only rows.
            if pages < 50 or (nid in removed_short and nid not in displayed):
                continue
            for idx, fn in enumerate((normalize, loose)):
                k = fn(r["z"])
                if k: idx and None
                if k: index[idx][k].append(nid)

        def find(keys, fn, idx):
            for k in keys:
                k = fn(k)
                if not k: continue
                candidates = [nid for nid in index[idx].get(k, []) if nid not in used]
                if candidates:
                    candidates.sort(key=lambda nid:(nid not in current_ids, -(number(records[ai][nid].get("sc")))))
                    return candidates[0]
            return None

        def url(w):
            return w[1] if re.match(r"^https?://", w[1], re.I) else "https://www.52shuku.net/gl/" + re.sub(r"\.html$", "_2.html", w[1])

        # Explicit confirmed pairs take precedence over automatic title matching.
        for nid, c in comparison_by_author[ai].items():
            if number(records[ai][nid]["p"]) < 50: continue
            target = c["shuku_url"]
            wi = next((i for i,w in enumerate(works) if url(w) == target), None)
            if wi is None:
                works.append([c["shuku_title_zh"], target, c["shuku_title_id"]])
                wi = len(works)-1
            if wi not in pairs and nid not in used:
                pairs[wi] = nid
                used.add(nid)

        for mode in range(3):
            for wi, w in enumerate(works):
                if wi in pairs: continue
                if mode == 0: nid = find([w[0]], normalize, 0)
                elif mode == 1: nid = find([w[0]], loose, 1)
                else: nid = find(aliases.get(url(w), []), loose, 1)
                if nid:
                    pairs[wi] = nid
                    used.add(nid)

        def enriched(nid):
            r = dict(records[ai][nid])
            nid = r["id"]
            if not r.get("cv"): r["cv"] = covers.get(nid, "")
            if not r.get("cv"):
                p = os.path.join(J.RAW_BOOK, nid + ".html")
                if os.path.exists(p):
                    with open(p, "rb") as f: r["cv"] = J.extract_cover(f.read())
            t = r.get("t") or translations.get(r["z"]) or ""
            t = COMPARE_TITLES.get(str(r["z"]).strip(), t)
            if not isinstance(t, str) or re.search(r"[\u3400-\u9fff]", t): t = ""
            return {"id":nid, "z":r["z"], "t":t, "cv":r.get("cv") or "",
                    "f":number(r["f"]) if r.get("f") not in (None, "") else None,
                    "sc":number(r.get("sc")), "p":number(r.get("p")) or (round(number(r.get("w"))/3000) if number(r.get("w")) else 0),
                    "s":r.get("s") or ""}

        both = []
        only52 = []
        for wi, w in enumerate(works):
            entry = list(w[:3])
            if str(entry[0]).strip() in COMPARE_TITLES:
                while len(entry) < 3: entry.append("")
                entry[2] = COMPARE_TITLES[str(entry[0]).strip()]
            if wi in pairs:
                nid = pairs[wi]
                both.append([enriched(nid), entry, 1 if nid in current_ids else 0])
            else: only52.append(entry)
        both.sort(key=lambda x:(-(x[0]["f"] or 0), -x[0]["sc"]))
        result[str(a[0])] = {"both":both, "only52":only52}
    shards = [{} for _ in range(BUCKETS)]
    for k, v in result.items(): shards[bucket(k)][k] = v
    for i, shard in enumerate(shards): dump(f"data/compare/{i:02d}.json", shard)
    return result

if __name__ == "__main__":
    import sys, time
    sys.path.insert(0, "/workspace/baihe/scripts")
    import jjwxc_collect as J
    base="/workspace/baihe"
    root=base+"/jjwxc-gl"
    m=load(root+"/data/manifest.json")
    books=[b for c in m["chunks"] for b in load(root+"/"+c)]
    aa=load(root+"/data/authors.json")
    files={}
    start=time.time()
    res=build(base,books,aa,lambda p,o:files.__setitem__(p,o),J)
    with open("/tmp/compare-result.json","w") as f:json.dump(res,f,ensure_ascii=False)
    print("seconds",round(time.time()-start,2),"both",sum(len(x["both"]) for x in res.values()),
          "only52",sum(len(x["only52"]) for x in res.values()),
          "missing covers",sum(not b[0]["cv"] for x in res.values() for b in x["both"]),
          "size",sum(len(json.dumps(x,ensure_ascii=False).encode()) for x in files.values()))
    print(json.dumps(res.get("6757233"),ensure_ascii=False))
