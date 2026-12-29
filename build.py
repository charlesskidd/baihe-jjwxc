#!/usr/bin/env python3
"""Rebuild local static JJWXC GL site from collected data. No network requests."""
import os, sys, json, re, glob, collections, datetime, hashlib, html
from urllib.parse import quote
sys.dont_write_bytecode = True
SITE = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get("BAIHE_BASE", "/workspace/baihe")
sys.path.insert(0, SITE + "/scripts")
sys.path.insert(1, BASE + "/scripts")
import source_data as S
import jjwxc_collect as J
import run_pipeline as P

CHUNK = 1000
E = lambda x: html.escape(str(x if x is not None else ""), quote=True)
F = lambda n: f"{int(n or 0):,}".replace(",", ".")
N = S.nz

from taxonomy import GROUPS
DEFS=[]
GROUP_OF={}
for group_i,(group_name,group_items) in enumerate(GROUPS):
    for slug,name,desc,keys in group_items:
        visible_keys=[k for k in keys if not k.startswith("@")]
        zh=visible_keys[0].lstrip("=") if visible_keys else ""
        DEFS.append((slug,name,zh,keys,desc))
        GROUP_OF[slug]=(group_i,group_name)

def rule_matches(k,r,hay,lower_tags):
    if k.startswith("@era:"): return (r.get("era") or "")==k[5:]
    if k.startswith("@cat:"): return (r.get("category") or "")==k[5:]
    if k.startswith("@origin:"): return (r.get("origin") or "")==k[8:]
    if k.startswith("@word:"): return any(re.search(r"(?<![a-z])"+re.escape(k[6:])+r"(?![a-z])",t) for t in lower_tags)
    if k.startswith("="): return k[1:].lower() in lower_tags
    if k.startswith("@"): return False
    return k.lower() in hay

def genres(r):
    tags=[str(t) for t in (r.get("tags_zh") or [])]
    cat=r.get("category") or ""
    hay=" | ".join(tags+[cat,r.get("era") or "",r.get("type_zh") or ""]).lower()
    lower_tags=[t.lower() for t in tags]
    out=[]
    for i,(slug,name,zh,keys,_) in enumerate(DEFS):
        if slug=="sorotan-terpopuler":
            hit=bool(r.get("_popular"))
        else:
            hit=any(rule_matches(k,r,hay,lower_tags) for k in keys)
        if hit:out.append(i)
    if not out:
        fallback="@fallback:*"
        out=[i for i,d in enumerate(DEFS) if fallback in d[3]]
    return out

CATEGORY_ID={"爱情":"Romansa","东方衍生":"Fanfiksi Timur","轻小说":"Light Novel","惊悚":"Horor","科幻":"Fiksi Ilmiah","悬疑":"Misteri","武侠":"Wuxia","奇幻":"Fantasi","游戏":"Permainan","剧情":"Drama","仙侠":"Xianxia","传奇":"Legenda","童话":"Dongeng","古典衍生":"Fanfiksi Klasik","其他衍生":"Fanfiksi Lainnya","西方衍生":"Fanfiksi Barat"}

def write(path,text):
    p=os.path.join(SITE,path)
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with open(p+".tmp","w",encoding="utf-8") as f: f.write(text)
    os.replace(p+".tmp",p)

generated=set()
def dump(path,obj):
    generated.add(path)
    write(path,json.dumps(obj,ensure_ascii=False,separators=(",",":")))

def num(v):
    try: return int(float(str(v or 0).replace(",","")))
    except (ValueError,TypeError): return 0

FILTERS = """
<section class="filters" id="filters" aria-label="Pencarian dan filter">
 <label class="search-main"><span>Cari novel</span><span class="clearwrap"><input id="q" type="search" placeholder="Judul, penulis, atau tag…" autocomplete="off"><button type="button" id="q-clear" class="clear" aria-label="Hapus pencarian" hidden>×</button></span></label>
 <div class="chiprows">
  <div class="chiprow"><span class="chiplabel">SARING</span><div class="chipscroll" id="quick-status"></div></div>
  <div class="chiprow"><span class="chiplabel">URUTAN</span><div class="chipscroll" id="sort-chips"></div></div>
  <div class="chiprow"><span class="chiplabel">TAG</span><div class="chipscroll" id="quick-chips"></div></div>
  <div class="chiprow"><span class="chiplabel">GENRE</span><div class="chipscroll" id="genre-chips"></div></div>
  <div class="chiprow"><span class="chiplabel">TAG LAIN</span><div class="chipscroll" id="popular-tags"></div></div>
 </div>
 <div class="exclude">
  <label for="exclude-input">Tanpa Tag / Kata</label>
  <div class="exclude-input"><input id="exclude-input" type="text" placeholder="Kecualikan, mis. angst, ABO, 末世" autocomplete="off"><button type="button" class="btn smallbtn" id="exclude-add">Tambah</button></div>
  <div id="exclude-chips" class="chips"></div>
 </div>
 <div class="shuffle-row"><button type="button" class="btn primary" id="shuffle">⤨ Kocok Sampul</button><span id="shuffle-note" class="small"></span></div>
 <details id="filter-details"><summary>Filter dan urutan</summary>
 <div class="frow">
  <label>Akses bab<select id="f-vip"><option value="">Semua akses</option><option value="vip">Ada bab VIP berbayar</option><option value="free">Semua bab gratis</option><option value="unknown">VIP belum diketahui</option></select></label>
  <label>Jumlah bab<select id="f-chap"><option value="">Semua jumlah bab</option><option value="1-99">Kurang dari 100 bab</option><option value="100-199">100–199 bab</option><option value="200-299">200–299 bab</option><option value="300-">300+ bab</option><option value="unknown">Belum diketahui</option></select></label>
  <label>Jumlah kata<select id="f-words"><option value="">Semua jumlah kata</option><option value="1-99999">Kurang dari 100 ribu</option><option value="100000-299999">100–300 ribu</option><option value="300000-599999">300–600 ribu</option><option value="600000-999999">600 ribu–1 juta</option><option value="1000000-">1 juta+</option></select></label>
  <label>Status<select id="f-status"><option value="">Semua status</option><option>Tamat</option><option>Berlanjut</option><option>Ditunda</option></select></label>
  <label>Genre<select id="f-genre"><option value="">Semua genre</option>{genres}</select></label>
  <label>Urutkan<select id="f-sort"><option value="fav">Terpopuler</option><option value="new">Terbaru</option><option value="title">Judul A–Z</option><option value="random">Acak</option><option value="score">Skor tertinggi</option><option value="words">Terpanjang (kata)</option><option value="chap">Bab terbanyak</option><option value="short">Terpendek (kata)</option></select></label>
  <label>Koleksi<select id="f-source"><option value="">Semua koleksi</option><option value="new">Baru dikumpulkan</option><option value="old">Koleksi sebelumnya</option></select></label>
 </div>
 <details class="tagbox" id="tagbox"><summary>Filter berdasarkan tag <span id="tag-count"></span></summary>
  <div class="tagtools"><input id="tag-search" type="search" aria-label="Cari tag" placeholder="Cari tag: apokaliptik, ABO, pertanian…" autocomplete="off">
  <label class="inline">Gabungkan tag<select id="f-match"><option value="all">Semua tag terpilih (DAN)</option><option value="any">Salah satu tag (ATAU)</option></select></label></div>
  <div id="tag-chips" class="tagoptions"></div><p class="small" id="tag-more"></p>
 </details>
 <div class="filter-end"><span class="small">{vipnote}</span><button type="button" id="f-reset" class="btn smallbtn">Reset filter</button></div>
 </details>
</section>
<div class="saring-baris"><label for="f-pages">Ketebalan</label><select id="f-pages"><option value="">Semua ketebalan</option><option value="1-100">1 - 100 halaman</option><option value="101-200">100 - 200 halaman</option><option value="201-300">200 - 300 halaman</option><option value="301-">300 - 500+ halaman</option></select></div>
<div class="resultbar"><p id="info" role="status" aria-live="polite">Memuat novel…</p></div>
<div id="selected" class="chips"></div>
<div id="grid" class="grid"></div><nav id="more" class="more" aria-label="Halaman hasil"></nav>
"""


COLLECTION_FOOTER = '<footer class="dp-xfoot" data-dp-xfoot="2"><style>.dp-xfoot{box-sizing:border-box;width:calc(100% - 28px);margin:10px auto 18px;padding:12px 16px 13px;border:1px solid var(--line,#e5ecef);border-radius:20px;background:linear-gradient(135deg,var(--paper,#ffffff) 0%,var(--teal-soft,#f0fdfa) 100%);box-shadow:none;text-align:center;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Noto Sans",sans-serif;font-size:13px;line-height:1.3;color:var(--muted,#5b6d70);-webkit-text-size-adjust:100%}body.gy-shelf .dp-xfoot{max-width:1052px}body:not(.gy-shelf) .dp-xfoot{max-width:732px}.dp-xfoot *{box-sizing:border-box}.dp-xfoot-links{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:2px 18px;max-width:760px;margin:0 auto;padding:0}.dp-xfoot-links a,.dp-xfoot-links span{display:inline-flex;align-items:center;gap:6px;min-height:32px;padding:3px 0;border:0;background:none;color:var(--accent,#0f766e);font-size:13px;font-weight:600;line-height:1.2;text-decoration:none;white-space:nowrap}.dp-xfoot-links svg{flex:none;display:block}.dp-xfoot-links a:hover,.dp-xfoot-links a:focus-visible{color:var(--dark,#0f766e);text-decoration:underline;text-underline-offset:3px}.dp-xfoot-links span[aria-current=page]{color:var(--dark,#0f766e);font-weight:800;cursor:default}.dp-xfoot-links span[aria-current=page] span{color:inherit;font-weight:inherit;min-height:0;padding:0;box-shadow:inset 0 -1.5px 0 var(--accent,#0f766e)}.dp-xfoot-rule{display:block;width:min(220px,60%);height:1px;margin:7px auto 6px;background:var(--line,#e5ecef);border:0}.dp-xfoot-note{display:block;margin:0;font-size:11px;font-weight:500;letter-spacing:.06em;color:var(--muted,#5b6d70)}</style><nav class="dp-xfoot-links" aria-label="Daftar pustaka"><a href="https://charlesskidd.github.io/baihe-book/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M2 4.5h6a4 4 0 0 1 4 4V20a3 3 0 0 0-3-3H2z"/><path d="M22 4.5h-6a4 4 0 0 0-4 4V20a3 3 0 0 1 3-3h7z"/></svg><span>Baihe Book</span></a><a href="https://charlesskidd.github.io/baihe-new-book/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z"/><path d="M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/><path d="M12 6.5l.9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9z"/></svg><span>Baihe New Book</span></a><a href="https://charlesskidd.github.io/baihe-arsip/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="3" y="4" width="18" height="4.5" rx="1"/><path d="M5 8.5V19a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 19V8.5"/><path d="M10 12.5h4"/></svg><span>Baihe Arsip</span></a><a href="https://charlesskidd.github.io/52shuku-arsip/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M6.5 3h11a1 1 0 0 1 1 1v17l-6.5-4.2L5.5 21V4a1 1 0 0 1 1-1z"/></svg><span>52shuku Arsip</span></a><a href="https://charlesskidd.github.io/grokbotarsip/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M12 3l9 4.8-9 4.8-9-4.8z"/><path d="M3 12.4l9 4.8 9-4.8"/><path d="M3 16.8l9 4.8 9-4.8"/></svg><span>Daftar Pustaka Utama</span></a><a href="https://charlesskidd.github.io/arsipgrokbot/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9"/><path d="M15.6 8.4l-2.1 5.1-5.1 2.1 2.1-5.1z"/></svg><span>Arsip Grok Bot</span></a><span aria-current="page"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="5" y="2" width="14" height="20" rx="2"/><path d="M12 18h.01"/><path d="M9 7h6M9 11h6"/></svg><span>Baihe JJWXC</span></span><a href="https://benzenbu.github.io/baihe-bingo/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M3 9h18M3 15h18M9 3v18M15 3v18"/></svg><span>Baihe Bingo</span></a></nav><span class="dp-xfoot-rule" aria-hidden="true"></span><span class="dp-xfoot-note">Koleksi Pustaka</span></footer>'

def main():
    recs,extra,new=S.load_all()
    items,live=P.shuku52_items()
    idx=J.build_52_index(items)
    aliases=json.load(open(SITE+"/scripts/aliases.json",encoding="utf-8"))
    for z,v in S.TAGMAP.items():
        if v:
            aliases["tags"].setdefault(z,[])
            if v not in aliases["tags"][z]: aliases["tags"][z].append(v)

    reverse={}
    for z,vs in aliases["tags"].items():
        for v in vs: reverse.setdefault(N(v),z)
    reverse.update({N(k):v for k,v in {
        "Romantis Manis":"甜文","Masuk Novel":"穿书","Masuk ke Novel":"穿书","Masuk ke Dalam Buku":"穿书",
        "Kelahiran Kembali":"重生","Transmigrasi Cepat":"快穿","Sistem & Dunia Misi":"系统",
        "Kuno & Istana":"宫廷侯爵","Intrik Istana":"宫斗","Fantasi Klasik":"魔幻","Horor":"惊悚",
        "Modern Kampus":"校园","ABO Kampus":"ABO","Historis Istana":"宫廷侯爵","Sejarah":"架空历史",
        "Ringan":"轻松","Drama Serius":"正剧","Slice of Life":"日常","Kiamat":"末世"
    }.items()})

    excluded=[]; kept=[]
    for nid,r in recs.items():
        typ=r.get("type_zh") or ""
        parts=typ.split("-")
        if typ and (len(parts)<2 or parts[1]!="百合"): continue
        if r.get("origin_set")=="baru" and r.get("orientation")!="百合": continue
        if not typ and r.get("origin_set")!="charlesskidd-jjwxc": continue
        kind,hit=J.match_52(r.get("title_zh",""),r.get("author",""),idx)
        if kind in P.EXCLUDED_MATCHES:
            excluded.append({"novel_id":nid,"title_zh":r.get("title_zh",""),"author":r.get("author",""),"match_52":hit["url"],"kind":kind})
            continue
        r=dict(r)
        if not nid.isdigit(): continue
        if r.get("origin_set")=="charlesskidd-jjwxc":
            mapped=[]
            for t in (r.get("tags_id") or [])+[r.get("era_id") or ""]:
                z=reverse.get(N(t))
                if z and z not in mapped: mapped.append(z)
            if "ABO" in (r.get("era_id") or "") and "ABO" not in mapped: mapped.append("ABO")
            r["tags_zh"]=mapped
            if (r.get("era_id") or "").startswith("Modern"): r["era"]="近代现代"
            if r.get("status")=="Berseri · Naskah Tamat": r["status"]="Berlanjut"
        r["tags_zh"]=list(dict.fromkeys(r.get("tags_zh") or []))
        kept.append(r)

    # Covers, existing Indonesian titles, and cached machine translations.
    def valid_cover(u):
        u=html.unescape(str(u or "")).strip()
        if u.startswith("//"):u="https:"+u
        return u if re.match(r"^https?://",u,re.I) else ""
    def chinese(v):return bool(re.search(r"[\u3400-\u9fff\uf900-\ufaff]",str(v or "")))
    translations={}
    cache_path=BASE+"/translations/cache.jsonl"
    if os.path.exists(cache_path):
        with open(cache_path,encoding="utf-8") as f:
            for line in f:
                try:
                    x=json.loads(line);translations[x["k"]]=x["v"]
                except (ValueError,KeyError):pass
    titles_by_zh={}
    for r in kept:
        t=str(r.get("title_id") or "").strip()
        if t and not chinese(t):
            titles_by_zh.setdefault(N(r.get("title_zh")),t)
    extra_covers={}
    for fn in glob.glob(BASE+"/charlesskidd-baihe-book/data/rak/jjwxc-*.json"):
        for b in json.load(open(fn,encoding="utf-8")):
            m=re.search(r"book2/(\d+)",b.get("u",""))
            u=valid_cover(b.get("cv") or b.get("cover_url") or b.get("cover") or b.get("img"))
            if m and u:extra_covers.setdefault(m.group(1),u)
    for r in kept:
        nid=str(r["novel_id"])
        cover=valid_cover(r.get("cover_url")) or extra_covers.get(nid,"")
        raw=os.path.join(J.RAW_BOOK,nid+".html")
        if not cover and os.path.exists(raw):
            with open(raw,"rb") as f:cover=J.extract_cover(f.read())
        r["cover_url"]=cover
        original=str(r.get("title_zh") or "").strip()
        title=str(r.get("title_id") or "").strip()
        if not title or chinese(title):
            title=titles_by_zh.get(N(original)) or translations.get(re.sub(r"\s+"," ",original)) or ""
        if not title and original and not chinese(original):title=original
        r["title_id"]=title
        w=num(r.get("word_count"))
        r["_pages"]=num(r.get("page_estimate")) or (max(1,round(w/3000)) if w else 0)
        for field,source in [("synopsis_id","synopsis_zh"),("one_line_id","one_line_intro")]:
            original_text=str(r.get(source) or "").strip()
            value=str(r.get(field) or "").strip()
            r[field]=(value if value and not chinese(value) else "") or translations.get(original_text) or ""
            if not r[field] and original_text and not chinese(original_text):r[field]=original_text

    kept.sort(key=lambda r:(-num(r.get("favorites")),-num(r.get("score")),str(r["novel_id"])))
    seen={}; unique=[]
    for r in kept:
        key=(N(r.get("title_zh")),N(r.get("author")))
        if key not in seen:
            seen[key]=r; unique.append(r)
        else:
            for field in ["cover_url","title_id","synopsis_id","page_estimate"]:
                if not seen[key].get(field) and r.get(field):seen[key][field]=r[field]
    kept=unique

    name_ids=collections.defaultdict(collections.Counter)
    for r in kept:
        if r.get("author_id"): name_ids[N(r.get("author"))][str(r["author_id"])]+=1
    authors=[]; author_map={}
    counts=collections.Counter(t for r in kept for t in r["tags_zh"])
    tags=sorted(counts,key=lambda t:(-counts[t],t))
    ti={t:i for i,t in enumerate(tags)}
    tagdata=[]
    for t in tags:
        als=list(dict.fromkeys(a for a in aliases["tags"].get(t,[]) if a))
        tagdata.append([t,S.TAGMAP.get(t) or (als[0] if als else "") or translations.get(t,"") or ("" if chinese(t) else t),als])

    for row in tagdata:
        if chinese(row[1]):row[1]=translations.get(row[0],"")
    queue={"titles":[],"tags":[],"synopses":[]}
    qseen={k:set() for k in queue}
    def enqueue(k,v):
        v=str(v or "").strip()
        if k=="titles":v=re.sub(r"\s+"," ",v)
        if v and chinese(v) and v not in translations and v not in qseen[k]:
            qseen[k].add(v);queue[k].append(v)
    for r in kept:
        if not r.get("title_id"):enqueue("titles",r.get("title_zh"))
        if not r.get("synopsis_id"):enqueue("synopses",r.get("synopsis_zh"))
        if not r.get("viewpoint_id") and r.get("viewpoint"):enqueue("tags",r.get("viewpoint"))
        if r.get("category") and chinese(r["category"]) and r["category"] not in CATEGORY_ID:enqueue("tags",r["category"])
    for row in tagdata:
        if not row[1]:enqueue("tags",row[0])
    for r in kept:
        if r.get("viewpoint_id") and chinese(r.get("viewpoint_id")):enqueue("tags",r.get("viewpoint") or r.get("viewpoint_id"))
        if not r.get("one_line_id"):enqueue("synopses",r.get("one_line_intro"))
    os.makedirs(BASE+"/jjwxc-gl-build",exist_ok=True)
    qp=BASE+"/jjwxc-gl-build/translation_queue.json"
    with open(qp+".tmp","w",encoding="utf-8") as f:json.dump(queue,f,ensure_ascii=False,separators=(",",":"))
    os.replace(qp+".tmp",qp)

    published={}
    for fn in glob.glob(J.RAW_LIST+"/*.html"):
        _,rows=J.parse_list(open(fn,"rb").read())
        for row in rows:
            pub=str(row.get("published") or "")
            if re.match(r"\d{4}-\d{2}-\d{2}",pub):
                published[str(row["novel_id"])]=pub[:19]
    months_ck={"jan":1,"feb":2,"mar":3,"apr":4,"mei":5,"jun":6,"jul":7,"agu":8,"ags":8,"sep":9,"okt":10,"nov":11,"des":12}
    for fn in glob.glob(BASE+"/charlesskidd-baihe-book/data/rak/jjwxc-*.json"):
        for b in json.load(open(fn)):
            m=re.search(r"book2/(\d+)",b.get("u",""))
            d=re.match(r"(\d{1,2})\s+(\w+)\s+(\d{4})",str(b.get("d") or ""))
            if m and d and d.group(2).lower()[:3] in months_ck:
                published.setdefault(m.group(1),f"{int(d.group(3)):04d}-{months_ck[d.group(2).lower()[:3]]:02d}-{int(d.group(1)):02d}")

    popular={str(r["novel_id"]) for r in sorted(kept,key=lambda r:(-num(r.get("score")),-num(r.get("favorites"))))[:150]}
    books=[]; details=collections.defaultdict(dict)
    for i,r in enumerate(kept):
        r["_popular"]=str(r["novel_id"]) in popular
        aid=str(r.get("author_id") or "")
        name=r.get("author") or "Penulis tidak diketahui"
        if not aid and name_ids.get(N(name)): aid=name_ids[N(name)].most_common(1)[0][0]
        key=aid or "name:"+N(name)
        if key not in author_map:
            author_map[key]=len(authors)
            authors.append({"k":key,"a":name,"n":0,"f":0,"sc":0})
        ai=author_map[key]; a=authors[ai]
        a["n"]+=1; a["f"]+=num(r.get("favorites")); a["sc"]+=num(r.get("score"))
        nid=str(r["novel_id"])
        vip=r.get("has_vip")
        vip=1 if vip is True else (0 if vip is False else None)
        if vip==0 and not num(r.get("chapter_count")): vip=None
        d=i//300
        books.append([nid,r.get("title_zh") or "",r.get("title_id") or "",ai,num(r.get("word_count")),num(r.get("chapter_count")),
                      r.get("status") or "",[ti[t] for t in r["tags_zh"]],num(r.get("favorites")),num(r.get("score")),
                      genres(r),vip,
                      r.get("vip_chapter_count") if vip is not None else None,
                      r.get("free_chapter_count") if vip is not None else None,
                      d,r.get("era_id") or "",CATEGORY_ID.get(r.get("category") or "") or translations.get(r.get("category") or "") or r.get("category") or "",1 if r.get("origin_set")=="baru" else 0,published.get(nid,""),i,1 if nid in popular else 0,
                      r.get("cover_url") or "",r["_pages"]])
        details[d][nid]={"z":r.get("synopsis_zh") or "","i":r.get("synopsis_id") or "",
                         "v":(r.get("viewpoint_id") if r.get("viewpoint_id") and not chinese(r.get("viewpoint_id")) else translations.get(str(r.get("viewpoint") or r.get("viewpoint_id") or "").strip(),"") or r.get("viewpoint_id") or ""),
                         "o":r.get("one_line_id") or r.get("one_line_intro") or ""}

    chunks=[]
    for c in range(0,len(books),CHUNK):
        fn=f"data/novels-{c//CHUNK+1:03d}.json"
        dump(fn,books[c:c+CHUNK]); chunks.append(fn)
    for d,obj in details.items(): dump(f"data/detail/{d:04d}.json",obj)

    shelves=[]
    for g,(slug,name,zh,keys,als) in enumerate(DEFS):
        subset=[b for b in books if g in b[10]]
        files=[]
        for c in range(0,len(subset),CHUNK):
            fn=f"data/genre/{slug}-{c//CHUNK+1:03d}.json"
            dump(fn,subset[c:c+CHUNK]); files.append(fn)
        aliases_g=[name]
        # Search aliases: full genre name plus aliases associated with its principal tag.
        principal=keys[0].lstrip("=") if keys else ""
        aliases_g=[name,zh,*aliases["tags"].get(principal,[])]
        extra_aliases={
            "apokaliptik":["apokaliptik","apocalypse","kiamat","zombie"],
            "pertanian":["pertanian","farming","bertani"],
            "abo":["abo","omegaverse"],"kampus":["kampus","sekolah","campus","school"],
            "masa-depan":["masa depan","future"],"fantasi":["fantasi","fantasy"],
            "transmigrasi":["transmigrasi","transmigration"],"xianxia":["xianxia","kultivasi","cultivation"],
            "kuno":["kuno","ancient"],"modern":["modern","kontemporer"],
            "hiburan":["hiburan","entertainment"],"manis":["manis","sweet"],"angst":["angst"],
            "reinkarnasi":["reinkarnasi","rebirth"],"quick-transmigration":["quick transmigration","transmigrasi cepat"]
        }
        aliases_g=list(dict.fromkeys(a for a in aliases_g+extra_aliases.get(slug,[]) if a))
        group_i,group_name=GROUP_OF[slug]
        shelves.append({"slug":slug,"name":name,"zh":zh,"desc":als,"n":len(subset),"files":files,
                            "aliases":aliases_g,"group":group_i,"groupName":group_name})

    now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7)))
    months=["Januari","Februari","Maret","April","Mei","Juni","Juli","Agustus","September","Oktober","November","Desember"]
    updated=f"{now.day} {months[now.month-1]} {now.year}, {now:%H:%M} WIB"
    vip_known=sum(b[11] is not None for b in books)
    vipnote=f"Data VIP tersedia untuk {F(vip_known)} novel. Status VIP koleksi lama sebagian besar belum diketahui."
    ranked=sorted(range(len(authors)),key=lambda i:(-authors[i]["f"],-authors[i]["sc"],authors[i]["a"]))
    aa=[[a["k"],a["a"],a["n"],a["f"],a["sc"]] for a in authors]
    dump("data/authors.json",aa)
    dump("data/tags.json",tagdata)
    version=hashlib.sha256((json.dumps([books,tagdata,aa],ensure_ascii=False,separators=(",",":"))+
        "".join(open(SITE+"/assets/"+f,encoding="utf-8").read() for f in ["app.js","style.css"])).encode()).hexdigest()[:12]
    dump("data/manifest.json",{"n":len(books),"chunks":chunks,"shelves":shelves,"updated":updated,"vip_known":vip_known,"authors":len(authors),"v":version})

    pages=[]
    def page(path,title,body,mode,active,**cfg):
        root="../" if "/" in path else ""
        nav=[("index.html","Beranda","home"),("semua.html","Semua Novel","all"),("genre.html","Rak Genre","genres"),("penulis.html","Penulis Favorit","authors")]
        navhtml="".join(f'<a href="{root}{u}"'+(' aria-current="page"' if k==active else '')+f'>{label}</a>' for u,label,k in nav)
        names={d[0]:d[1] for d in DEFS}
        quick="".join(f'<a href="{root}rak/{s}.html">{E(names[s])}</a>' for s in ["kuno","modern","xianxia","kampus","apokaliptik","pertanian","abo"])
        config=json.dumps({"mode":mode,"root":root,"v":version,**cfg},ensure_ascii=False).replace("<","\\u003c")
        h=f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><meta name="theme-color" content="#ffffff">
<title>{E(title)}</title><link rel="icon" href="data:,"><link rel="stylesheet" href="{root}assets/style.css?v={version}"></head>
<body><a class="skip" href="#main">Lewati ke konten</a>
<header class="top"><div class="wrap headrow">
<a class="brand" href="{root}index.html"><span class="logo" aria-hidden="true">GL</span><span>Rak JJWXC <em>GL</em></span></a>
<form class="headsearch" action="{root}semua.html" method="get" role="search"><label class="sr" for="header-q">Cari novel</label><input id="header-q" name="q" type="search" placeholder="Cari judul, penulis, tag…"><button type="submit" aria-label="Cari">Cari</button></form>
</div><nav class="wrap" aria-label="Navigasi utama">{navhtml}</nav></header>
<main id="main" class="wrap">{body}</main>
<footer><div class="wrap"><div class="footgrid"><div><a class="brand" href="{root}index.html"><span class="logo" aria-hidden="true">GL</span><span>Rak JJWXC <em>GL</em></span></a>
<p>Sumber data: <a href="https://www.jjwxc.net/" target="_blank" rel="noopener noreferrer">JJWXC</a> dan <a href="https://www.52shuku.net/gl/" target="_blank" rel="noopener noreferrer">52shuku</a> (pemeriksaan duplikat).</p>
<p>Terakhir diperbarui: {updated}<br>{F(len(books))} novel GL · metadata dan sinopsis</p></div>
<div><h2>Rak pilihan</h2><div class="footlinks">{quick}</div></div>
</div>
<div class="footbottom"><span>Arsip pribadi novel GL / 百合.</span><a href="#main">Kembali ke atas ↑</a></div></div></footer>
{COLLECTION_FOOTER}
<dialog id="dlg" aria-labelledby="dlg-title"><button class="dlg-x" id="dlg-x" aria-label="Tutup sinopsis">×</button><div id="dlg-body"></div></dialog>
<script>window.SITE={config};</script><script src="{root}assets/app.js?v={version}"></script></body></html>
"""
        write(path,h); pages.append(path)

    colors=["#0f766e"]
    def genre_grid(limit=None):
        if limit:
            chosen=["kuno","modern","masa-depan","fantasi","xianxia","kampus","hiburan","transmigrasi","quick-transmigration","reinkarnasi","apokaliptik","pertanian","abo","manis","angst"]
            out='<div class="shelves">'
            for slug in chosen:
                s0=next(x for x in shelves if x["slug"]==slug)
                n=shelves.index(s0)+1
                out+=f'<a class="shelf" style="--accent:{colors[s0["group"]%len(colors)]}" href="rak/{slug}.html"><span class="zh">Rak {n:02d}</span><b>{E(s0["name"])}</b><small>{F(s0["n"])} novel <span aria-hidden="true">↗</span></small></a>'
            return out+"</div>"
        out='<div class="directory-search"><label for="shelf-search">Cari rak</label><span class="clearwrap"><input id="shelf-search" type="search" placeholder="Cari nama rak atau tema: opera, kiamat, kampus…" autocomplete="off"><button type="button" id="shelf-clear" class="clear" aria-label="Hapus pencarian rak" hidden>×</button></span><p id="shelf-info" class="small" role="status">'+F(len(shelves))+f' rak dalam {len(GROUPS)} bagian</p></div>'
        n=0
        for gi,(gn,_) in enumerate(GROUPS):
            group=[s0 for s0 in shelves if s0["group"]==gi]
            out+=f'<section class="directory-section" style="--accent:{colors[gi%len(colors)]}"><h2><span>Bagian {gi+1}</span> · {E(gn)}</h2><div class="directory-grid">'
            for s0 in group:
                n+=1
                rule=", ".join(DEFS[n-1][3])
                search=" ".join([s0["name"],s0["desc"],s0["zh"],gn," ".join(s0["aliases"]),rule])
                out+=f'<a class="directory-card" href="rak/{s0["slug"]}.html" data-shelf-search="{E(search)}"><span class="directory-top"><b>Rak {n} · {E(s0["name"])}</b><em>{F(s0["n"])} novel</em></span><p>{E(s0["desc"])}</p><span class="directory-open">Buka rak <span aria-hidden="true">→</span></span></a>'
            out+="</div></section>"
        return out+'<p id="shelf-empty" class="empty" hidden>Tidak ada rak yang cocok. Coba kata kunci lain.</p>'

    home=f"""<section class="hero"><div class="hero-copy"><p class="kicker">KOLEKSI CERITA · GL / 百合</p>
<h1>Temukan cerita<br><em>yang ingin kamu baca.</em></h1>
<p class="lead">Novel GL dari JJWXC, tersusun dari yang paling banyak difavoritkan. Jelajahi dunia, genre, dan penulis favoritmu.</p>
<div class="cta"><a class="btn primary" href="semua.html">Jelajahi semua novel →</a><a class="btn" href="penulis.html">Lihat penulis favorit</a></div></div>
<div class="hero-side"><div><b>{F(len(books))}</b><span>novel di rak</span></div><div><b>{len(shelves)}</b><span>rak genre</span></div><div><b>{F(len(authors))}</b><span>penulis</span></div></div></section>
<section class="section"><div class="sectionhead"><div><p class="kicker">PALING BANYAK DIFAVORITKAN</p><h2>Novel Terpopuler</h2></div><a href="semua.html">Lihat semua →</a></div><div class="shuffle-row"><button type="button" class="btn" id="home-shuffle">⤨ Kocok Sampul</button><span class="small">Pilih 1 buku acak dari koleksi lengkap</span></div><div id="grid" class="grid"></div></section>
<section class="section"><div class="sectionhead"><div><p class="kicker">PILIH SUASANA</p><h2>Rak Genre</h2></div><a href="genre.html">Semua genre →</a></div>{genre_grid(15)}</section>
<section class="section"><div class="sectionhead"><div><p class="kicker">BERDASARKAN TOTAL FAVORIT</p><h2>Penulis Favorit</h2></div><a href="penulis.html">Peringkat penulis →</a></div><div class="authorpreview">"""
    for rank,ai in enumerate(ranked[:8],1):
        a=authors[ai]
        home+=f'<a class="author" href="penulis.html?a={E(quote(a["k"],safe=""))}"><span class="author-rank">{rank:02d}</span><span><b>{E(a["a"])}</b><small>{F(a["n"])} novel · {F(a["f"])} favorit</small></span><span aria-hidden="true">↗</span></a>'
    home+="</div></section>"
    top=books[:12]
    page("index.html","Rak JJWXC GL",home,"home","home",books=top,
         authors={str(b[3]):aa[b[3]] for b in top},
         tags={str(t):tagdata[t] for b in top for t in b[7]},shelves=[{k:v for k,v in s.items() if k!="files"} for s in shelves])

    gopts="".join(f'<option value="{s["slug"]}">{E(s["name"])}</option>' for s in shelves)
    filters=FILTERS.replace("{genres}",gopts).replace("{vipnote}",E(vipnote))
    page("semua.html","Semua Novel · Rak JJWXC GL",
         f'<div class="pagehead"><p class="kicker">KOLEKSI LENGKAP</p><h1>Semua Novel</h1><p class="lead">{F(len(books))} novel GL. Cari dan gabungkan filter untuk menemukan bacaanmu.</p></div>'+filters,"all","all")
    page("genre.html","Rak Genre · Rak JJWXC GL",
         '<div class="pagehead"><p class="kicker">JELAJAHI BERDASARKAN TEMA</p><h1>Rak Genre</h1><p class="lead">Dikelompokkan berdasarkan kategori dan tag JJWXC. Setiap rak diurutkan dari favorit terbanyak.</p></div>'+genre_grid(),"genres","genres")
    for g,s in enumerate(shelves):
        rules=[]
        for k in DEFS[g][3]:
            if k.startswith("@fallback:"): label="Novel tanpa kecocokan rak tematik lainnya"
            elif k=="@popular": label="150 skor karya tertinggi"
            elif k.startswith("@era:"):label="Era: "+k[5:]
            elif k.startswith("@cat:"):label="Kategori: "+k[5:]
            elif k.startswith("@origin:"):label="Asal: "+k[8:]
            else:label=k.split(":",1)[-1].lstrip("=")
            if label not in rules:rules.append(label)
        body=f'<div class="pagehead shelf-heading" style="--accent:{colors[s["group"]%len(colors)]}"><p class="crumb"><a href="../genre.html">Rak Genre</a> / Bagian {s["group"]+1} · {E(s["groupName"])}</p><h1>Rak {g+1} · {E(s["name"])}</h1><p class="lead">{E(s["desc"])}</p><p class="small"><b>{F(s["n"])} novel</b> · Aturan rak: {E(", ".join(dict.fromkeys(rules)))}</p></div>'+filters
        page(f'rak/{s["slug"]}.html',s["name"]+" · Rak JJWXC GL",body,"shelf","genres",shelf=g)

    body='<div class="pagehead"><p class="crumb" id="author-back">RANKING PENULIS</p><h1 id="author-title">Penulis Favorit</h1><p class="lead" id="author-lead">Penulis diurutkan berdasarkan total favorit novel GL mereka di rak ini. Pilih penulis untuk melihat semua karyanya.</p></div>'
    body+='<section id="author-list-section"><div class="author-tools"><label>Cari penulis<input id="aq" type="search" placeholder="Nama penulis…"></label><label>Urutkan<select id="asort"><option value="3">Total favorit</option><option value="4">Total skor</option><option value="2">Jumlah novel</option></select></label></div><p id="author-info" role="status"></p><ol id="authors" class="authors"></ol><div id="author-more" class="more"></div></section>'
    body+='<section id="author-books" hidden>'+filters+'</section>'
    page("penulis.html","Penulis Favorit · Rak JJWXC GL",body,"authors","authors")
    write("robots.txt","User-agent: *\nDisallow: /\n")

    for old in glob.glob(SITE+"/data/**/*.json",recursive=True):
        if os.path.relpath(old,SITE) not in generated: os.remove(old)
    for old in glob.glob(SITE+"/rak/*.html"):
        if os.path.relpath(old,SITE) not in pages: os.remove(old)
    for root,dirs,files in os.walk(SITE+"/data",topdown=False):
        if root!=SITE+"/data" and not os.listdir(root): os.rmdir(root)
    open(SITE+"/.nojekyll","a").close()
    write("README.md","# Rak JJWXC GL\n\nSitus statis katalog novel GL JJWXC. Semua halaman memakai noindex, nofollow.\n\n## Membangun ulang\n\nSetelah data koleksi bertambah, jalankan dari root repo:\n\n    python3 build.py\n\nDefault sumber lokal: /workspace/baihe. Skrip hanya membaca data lokal; tidak mengambil data baru atau mengunggah perubahan.\n\nPratinjau:\n\n    python3 -m http.server 8765 --directory /workspace/baihe/jjwxc-gl\n")
    os.makedirs(BASE+"/jjwxc-gl-build",exist_ok=True)
    stats={"novels":len(books),"sources":dict(collections.Counter(r["origin_set"] for r in kept)),"excluded_52":len(excluded),
           "covers":sum(bool(b[21]) for b in books),"translated_titles":sum(bool(b[2]) for b in books),"authors":len(authors),"vip_known":vip_known,"pages":len(pages),"shelves":{s["slug"]:s["n"] for s in shelves},"updated":updated}
    with open(BASE+"/jjwxc-gl-build/build_stats.json","w") as f: json.dump(stats,f,ensure_ascii=False,indent=2)
    with open(BASE+"/jjwxc-gl-build/excluded_52.json","w") as f: json.dump(excluded,f,ensure_ascii=False)
    print(json.dumps({k:v for k,v in stats.items() if k!="shelves"},ensure_ascii=False))

if __name__=="__main__":
    main()
