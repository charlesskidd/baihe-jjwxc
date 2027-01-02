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
from pinyin_icu import romanize, author_display
from translation_quality import is_english, bad as bad_translation
DEFS=[]
GROUP_OF={}
for group_i,(group_name,group_items) in enumerate(GROUPS):
    for slug,name,desc,keys in group_items:
        visible_keys=[k for k in keys if not k.startswith("@")]
        zh=visible_keys[0].lstrip("=") if visible_keys else ""
        DEFS.append((slug,name,zh,keys,desc))
        GROUP_OF[slug]=(group_i,group_name)

COMPILED={}
def compiled_shelf(i,keys):
    if i not in COMPILED:
        parts={"tags":[],"text":[]}
        special=[]
        for k in keys:
            if k.startswith("@t:"):parts["text"].append(re.escape(k[3:].lower()))
            elif k.startswith("@") or k.startswith("="):special.append(k)
            else:parts["tags"].append(re.escape(k.lower()))
        COMPILED[i]=(tuple(re.compile("|".join(parts[t])) if parts[t] else None for t in ("tags","text")),special)
    return COMPILED[i]

def rule_matches(k,r,hay,lower_tags):
    if k.startswith("@era:"):return (r.get("era") or "")==k[5:]
    if k.startswith("@cat:"):return (r.get("category") or "")==k[5:]
    if k.startswith("@origin:"):return (r.get("origin") or "")==k[8:]
    if k.startswith("@word:"):return any(re.search(r"(?<![a-z])"+re.escape(k[6:])+r"(?![a-z])",t) for t in lower_tags)
    if k.startswith("="):return k[1:].lower() in lower_tags
    if k.startswith("@t:"):
        return k[3:].lower() in (hay+" | "+str(r.get("title_zh") or "")+" | "+str(r.get("synopsis_zh") or "")).lower()
    if k.startswith("@"):return False
    return k.lower() in hay

def genres(r):
    tags=[str(t) for t in (r.get("tags_zh") or [])]
    hay=" | ".join(tags+[r.get("category") or "",r.get("era") or "",r.get("type_zh") or ""]).lower()
    lower_tags=[t.lower() for t in tags]
    full=hay+" | "+str(r.get("title_zh") or "")+" | "+str(r.get("synopsis_zh") or "").lower()
    out=[]
    for i,(slug,name,zh,keys,_) in enumerate(DEFS):
        if slug=="sorotan-terpopuler":
            hit=bool(r.get("_popular"))
        else:
            (tagpat,textpat),special=compiled_shelf(i,keys)
            hit=bool((tagpat and tagpat.search(hay)) or (textpat and textpat.search(full)) or any(rule_matches(k,r,hay,lower_tags) for k in special))
        if hit:out.append(i)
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

def thickness_options(items):
    lengths=[int(float(b[22] or 0)) if b[22] is not None else (max(1,int(b[4]/3000+0.5)) if b[4] else 0) for b in items]
    specs=[("", "Semua ketebalan"),("1-99","< 100 halaman"),("100-","100+ halaman"),("200-","200+ halaman"),("300-","300+ halaman"),("500-","500+ halaman")]
    out=[]
    for value,label in specs:
        if not value:n=len(lengths)
        elif value=="1-99":n=sum(0<x<100 for x in lengths)
        else:n=sum(x>=int(value[:-1]) for x in lengths)
        out.append(f'<option value="{value}">{E(label)} ({F(n)})</option>')
    return "".join(out)

FILTERS = """
<section class="filters" id="filters" aria-label="Pencarian dan filter">
 <label class="search-main"><span>Cari novel</span><span class="clearwrap"><input id="q" type="search" placeholder="Judul, penulis, atau tag…" autocomplete="off"><button type="button" id="q-clear" class="clear" aria-label="Hapus pencarian" hidden>Hapus</button></span></label>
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
 <details id="filter-details"><summary>Filter dan urutan</summary>
 <div class="frow">
  <label>Akses bab<select id="f-vip"><option value="">Semua akses</option><option value="vip">Ada bab VIP berbayar</option><option value="free">Semua bab gratis</option><option value="unknown">Status belum diketahui</option></select></label>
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
<div class="saring-baris"><label for="f-pages">Ketebalan</label><select id="f-pages">{pages}</select></div>
 <div class="shuffle-row kc-row"><button type="button" class="kc-btn" id="shuffle">🎲 Kocok Sampul</button><span id="shuffle-note" class="kc-note"></span></div>
 <p class="shuffle-tip">Tip: ketuk <b>⇄ Banding</b> di sampul untuk memilih 2 buku lalu membandingkannya berdampingan — bisa dari rak yang berbeda.</p>
<div class="resultbar"><p id="info" role="status" aria-live="polite">Memuat novel…</p></div>
<div id="selected" class="chips"></div>
<div id="grid" class="grid"></div><nav id="more" class="more" aria-label="Halaman hasil"></nav>
"""


KSP_HTML = '<section class="section home-ksp" id="ksp" aria-labelledby="ksp-title"><div class="ksp-card is-collapsed">\n<div class="ksp-header"><div class="ksp-heading"><p class="kicker">PILIH DULU, LALU KOCOK</p><h2 id="ksp-title">Kocok Sampul Pilihan</h2><p class="ksp-intro">Tentukan kriteria bacaanmu, lalu kocok satu novel acak dari cerita yang sesuai.</p></div><button type="button" class="ksp-toggle" id="ksp-toggle" aria-expanded="false" aria-controls="ksp-panel"><span class="ksp-open-label">Buka Kocok Sampul Pilihan</span><span class="ksp-close-label">Tutup</span></button></div>\n<div class="ksp-collapse" id="ksp-panel" hidden><div class="ksp-panel-inner">\n<div class="ksp-grid">\n<label>Ketebalan halaman<select id="ksp-pages">{PAGES}</select></label>\n<label>Genre<select id="ksp-genre"><option value="">Semua genre ({TOTAL})</option>{GENRES}</select></label>\n<div role="group" aria-labelledby="ksp-status-label"><span class="ksp-label" id="ksp-status-label">Status</span><div class="ksp-chips" id="ksp-status"><button type="button" class="ksp-chip on" aria-pressed="true">Semua</button><button type="button" class="ksp-chip" aria-pressed="false">Tamat</button><button type="button" class="ksp-chip" aria-pressed="false">Berlanjut</button><button type="button" class="ksp-chip" aria-pressed="false">Ditunda</button></div></div>\n<div role="group" aria-labelledby="ksp-vip-label"><span class="ksp-label" id="ksp-vip-label">Akses bab</span><div class="ksp-chips" id="ksp-vip"><button type="button" class="ksp-chip on" aria-pressed="true">Semua</button><button type="button" class="ksp-chip" aria-pressed="false">Gratis</button><button type="button" class="ksp-chip" aria-pressed="false">VIP</button></div></div>\n</div>\n<div class="ksp-tag-section">\n<div class="ksp-tag-head"><span class="ksp-label" id="ksp-tags-label">Tag</span><label class="ksp-match">Gabungkan tag<select id="ksp-match" disabled><option value="all">Semua tag terpilih (DAN)</option><option value="any">Salah satu tag (ATAU)</option></select></label></div>\n<div class="ksp-chips" id="ksp-tags" role="group" aria-labelledby="ksp-tags-label"></div>\n<div class="ksp-search" id="ksp-search-wrap"><label class="sr" for="ksp-tag-search">Cari tag lainnya</label><input id="ksp-tag-search" type="search" placeholder="Cari dan pilih tag lainnya…" autocomplete="off" aria-controls="ksp-tag-results" aria-expanded="false" disabled><div class="ksp-tag-results" id="ksp-tag-results" role="group" aria-label="Hasil pencarian tag" hidden></div></div>\n</div>\n<div class="ksp-exclude"><label class="ksp-label" for="ksp-exclude">Tanpa Tag / Kata</label><div class="ksp-exclude-row"><input id="ksp-exclude" type="text" placeholder="Kecualikan, mis. angst, ABO" autocomplete="off" disabled><button type="button" class="ksp-btn" id="ksp-exclude-add" disabled>Tambah</button></div><p class="ksp-hint">Pisahkan dengan koma untuk mengecualikan beberapa tag atau kata.</p><div class="ksp-chips" id="ksp-excluded"></div></div>\n<div class="ksp-bottom"><div class="ksp-summary"><strong id="ksp-count" role="status" aria-live="polite">10.170 novel tersedia</strong><button type="button" class="ksp-reset" id="ksp-reset">Reset</button></div>\n<p class="ksp-empty" id="ksp-empty" hidden>Tidak ada novel yang cocok. Kurangi filter atau tekan Reset untuk mencoba lagi.</p>\n<button type="button" class="ksp-btn" id="ksp-retry" hidden>Muat ulang koleksi</button>\n<fieldset class="ka-choice" id="ksp-animation"><legend>Gaya animasi</legend><div class="ka-options"><label><input type="radio" name="ksp-animation" value="classic" checked><span>Klasik</span></label><label><input type="radio" name="ksp-animation" value="slot"><span>Rol Slot</span></label><label><input type="radio" name="ksp-animation" value="shelf"><span>Tarik Rak</span></label><label><input type="radio" name="ksp-animation" value="gacha"><span>Gacha</span></label></div></fieldset>\n<button type="button" class="ksp-btn primary ksp-go" id="ksp-go">🎲 Kocok Sampul</button></div>\n<div class="ksp-result" id="ksp-result" aria-live="polite" hidden></div>\n</div></div>\n</div></section>'

COLLECTION_FOOTER = '<footer class="dp-xfoot" data-dp-xfoot="2"><style>.dp-xfoot{box-sizing:border-box;width:calc(100% - 28px);margin:10px auto 18px;padding:12px 16px 13px;border:1px solid var(--line,#e5ecef);border-radius:20px;background:linear-gradient(135deg,var(--paper,#ffffff) 0%,var(--teal-soft,#f0fdfa) 100%);box-shadow:none;text-align:center;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Noto Sans",sans-serif;font-size:13px;line-height:1.3;color:var(--muted,#5b6d70);-webkit-text-size-adjust:100%}body.gy-shelf .dp-xfoot{max-width:1052px}body:not(.gy-shelf) .dp-xfoot{max-width:732px}.dp-xfoot *{box-sizing:border-box}.dp-xfoot-links{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:2px 18px;max-width:760px;margin:0 auto;padding:0}.dp-xfoot-links a,.dp-xfoot-links span{display:inline-flex;align-items:center;gap:6px;min-height:32px;padding:3px 0;border:0;background:none;color:var(--accent,#0f766e);font-size:13px;font-weight:600;line-height:1.2;text-decoration:none;white-space:nowrap}.dp-xfoot-links svg{flex:none;display:block}.dp-xfoot-links a:hover,.dp-xfoot-links a:focus-visible{color:var(--dark,#0f766e);text-decoration:underline;text-underline-offset:3px}.dp-xfoot-links span[aria-current=page]{color:var(--dark,#0f766e);font-weight:800;cursor:default}.dp-xfoot-links span[aria-current=page] span{color:inherit;font-weight:inherit;min-height:0;padding:0;box-shadow:inset 0 -1.5px 0 var(--accent,#0f766e)}.dp-xfoot-rule{display:block;width:min(220px,60%);height:1px;margin:7px auto 6px;background:var(--line,#e5ecef);border:0}.dp-xfoot-note{display:block;margin:0;font-size:11px;font-weight:500;letter-spacing:.06em;color:var(--muted,#5b6d70)}</style><nav class="dp-xfoot-links" aria-label="Daftar pustaka"><a href="https://charlesskidd.github.io/baihe-book/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M2 4.5h6a4 4 0 0 1 4 4V20a3 3 0 0 0-3-3H2z"/><path d="M22 4.5h-6a4 4 0 0 0-4 4V20a3 3 0 0 1 3-3h7z"/></svg><span>Baihe Book</span></a><a href="https://charlesskidd.github.io/baihe-new-book/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z"/><path d="M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/><path d="M12 6.5l.9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9z"/></svg><span>Baihe New Book</span></a><a href="https://charlesskidd.github.io/baihe-arsip/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="3" y="4" width="18" height="4.5" rx="1"/><path d="M5 8.5V19a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 19V8.5"/><path d="M10 12.5h4"/></svg><span>Baihe Arsip</span></a><a href="https://charlesskidd.github.io/52shuku-arsip/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M6.5 3h11a1 1 0 0 1 1 1v17l-6.5-4.2L5.5 21V4a1 1 0 0 1 1-1z"/></svg><span>52shuku Arsip</span></a><a href="https://charlesskidd.github.io/baihe-scroll/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M12 3l9 4.8-9 4.8-9-4.8z"/><path d="M3 12.4l9 4.8 9-4.8"/><path d="M3 16.8l9 4.8 9-4.8"/></svg><span>Baihe Scroll</span></a><a href="https://charlesskidd.github.io/arsipgrokbot/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="9"/><path d="M15.6 8.4l-2.1 5.1-5.1 2.1 2.1-5.1z"/></svg><span>Arsip Grok Bot</span></a><span aria-current="page"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="5" y="2" width="14" height="20" rx="2"/><path d="M12 18h.01"/><path d="M9 7h6M9 11h6"/></svg><span>Baihe JJWXC</span></span><a href="https://charlesskidd.github.io/baihe-gacha/"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 8h.01M16 8h.01M12 12h.01M8 16h.01M16 16h.01"/></svg><span>Baihe Gacha</span></a></nav><span class="dp-xfoot-rule" aria-hidden="true"></span><span class="dp-xfoot-note">Koleksi Pustaka</span></footer>'

def shared_author_component():
    src=open(SITE+"/assets/app.js",encoding="utf-8").read()
    start=src.index("function authorRow(")
    end=src.index("async function authorList(){",start)
    return src[start:end]

def build_s52(books,aa):
    import gzip, unicodedata
    from urllib.parse import urlsplit, unquote
    live=BASE+"/data52/shuku52_gl_index.json"
    if not os.path.exists(live): return
    def slug(u):
        s=unquote(urlsplit(str(u or "")).path.rsplit("/",1)[-1])
        return re.sub(r"_\d+$","",re.sub(r"\.html?$","",s,flags=re.I))
    zh=re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
    by_url,by_title={},{}
    def good(t):
        t=str(t or "").strip()
        return t if t and not zh.search(t) else ""
    def add(u,original,ti):
        ti=good(ti)
        if not ti:return
        if u and "52shuku" in str(u):by_url.setdefault(slug(u),ti)
        if original:by_title.setdefault(S.nz(original),ti)
    for f in sorted(glob.glob(BASE+"/charlesskidd-baihe-book/data/rak/*.json")):
        for b in json.load(open(f,encoding="utf-8")):
            add(b.get("u"),(b.get("o") or "").split(" · ")[0],b.get("t"))
    bz=BASE+"/benzenbu-baihe-book/source/novels.json.gz"
    if os.path.exists(bz):
        for b in json.load(gzip.open(bz)):
            add(b.get("url"),b.get("title_zh"),b.get("title_id"))
            for u in b.get("alt_urls") or []:
                if isinstance(u,str):add(u,b.get("title_zh"),b.get("title_id"))
    items=json.load(open(live,encoding="utf-8"))["items"]
    norm=lambda s:re.sub(r"[\W_]+","",unicodedata.normalize("NFKC",str(s or "")).lower())
    exact=collections.defaultdict(set);normalized=collections.defaultdict(set)
    for pos,b in enumerate(books):
        name=aa[b[3]][1]
        exact[name].add(pos//CHUNK);normalized[norm(name)].add(pos//CHUNK)
        authors=[];aidx={};lookup={}
    by_author={};prefix="https://www.52shuku.net/gl/"
    for it in items:
        title=str(it.get("title") or "").strip()
        author=str(it.get("author") or "").strip()
        if not author:
            for key in ("title","label","note"):
                text=str(it.get(key) or "")
                m=re.search(r"作者\s*[:：]\s*([^\s【\[]+)",text)
                if m:
                    author=re.split(r"文案|简介",m.group(1))[0].strip("_ ")
                    label=str(it.get("label") or "")
                    if author and "_"+author in label:
                        title=label.split("_"+author)[0].strip()
                    else:
                        t=re.search(r"《(.*?)》",text)
                        if t:title=t.group(1).strip()
                    break
        s=slug(it.get("url"))
        if not s:continue
        if author not in aidx:
            aidx[author]=len(authors)
            authors.append([author,author_display(author),sorted(exact.get(author,normalized.get(norm(author),set())))])
        row=[aidx[author],title]
        ti=by_url.get(s) or by_title.get(S.nz(title))
        if ti:row.append(ti)
        lookup[s]=row
        url=str(it.get("url") or "")
        work={"title":title,"url":url}
        if ti:work["title_id"]=ti
        by_author.setdefault(author,[]).append([title,url[len(prefix):] if url.startswith(prefix) else url]+([ti] if ti else []))
    def n1(s):return re.sub(r"\s+","",unicodedata.normalize("NFKC",str(s or "")).lower())
    def n2(s):return "".join(c for c in n1(s) if c!="_" and not c.isspace() and unicodedata.category(c)[0] not in ("P","S"))
    lookups=[collections.defaultdict(list) for _ in range(3)]
    for i,a in enumerate(aa):
        name=str(a[1] or "")
        for d,k in zip(lookups,(name,n1(name),n2(name))):d[k].append(i)
    linked=collections.defaultdict(list)
    for name in by_author:
        if not name:continue
        for d,k in zip(lookups,(name,n1(name),n2(name))):
            if not k:continue
            if d.get(k):
                for i in d[k]:linked[i].append(name)
                break
    for i,a in enumerate(aa):
        names=linked.get(i,[])
        a.append(sum(len(by_author[x]) for x in names))
        if names and names!=[a[1]]:a.append(names)
    dump("assets/s52.json",{"a":authors,"n":lookup})
    dump("assets/s52_authors.json",by_author)

def main():
    recs,extra,new=S.load_all()
    import page_backfill
    backfilled=page_backfill.apply(recs,J,S)
    # Hold back unpublished crawler records that were not part of this merge.
    holdback_path=BASE+"/jjwxc_gl/unpublished_before_benzenbu.json"
    held_back={}
    if os.path.exists(holdback_path):
        with open(holdback_path,encoding="utf-8") as f: holdback_ids=json.load(f)
        for hid in holdback_ids:
            if hid in recs:held_back[hid]=recs.pop(hid)
    # Merged benzenbu dataset; existing sources always take precedence.
    merged_path=BASE+"/jjwxc_gl/benzenbu_merged.json.gz"
    if os.path.exists(merged_path):
        import gzip
        with gzip.open(merged_path,"rt",encoding="utf-8") as f: merged_records=json.load(f)
        existing_keys={(N(r.get("title_zh")),N(r.get("author"))) for r in recs.values()}
        for mr in merged_records:
            mk=(N(mr.get("title_zh")),N(mr.get("author")))
            mid=str(mr["novel_id"])
            if mid in recs or mk in existing_keys or "百合" not in str(mr.get("type_zh") or ""):continue
            mr=dict(mr)
            if "*" in str(mr.get("author") or "") and mr.get("author_id"):
                if "_author_names_before_merge" not in locals():
                    _author_names_before_merge={str(v.get("author_id")):v.get("author") for v in recs.values() if v.get("author_id") and v.get("author") and "*" not in v.get("author")}
                mr["author"]=_author_names_before_merge.get(str(mr["author_id"]),mr["author"])
            recs[mid]=mr;existing_keys.add(mk)
            for tz,tid in zip(mr.get("tags_zh") or [],mr.get("tags_id") or []):
                if tid:S.TAGMAP.setdefault(tz,tid)
    updates_path=BASE+"/jjwxc_gl/benzenbu_updates.json.gz"
    if os.path.exists(updates_path):
        import gzip
        with gzip.open(updates_path,"rt",encoding="utf-8") as f: benzo_updates=json.load(f)
        for uid,changes in benzo_updates.items():
            if uid in recs and recs[uid].get("origin_set")=="benzenbu-istimewa":
                recs[uid]=dict(recs[uid]);recs[uid].update(changes)
                recs[uid]["_benzenbu_updated_fields"]=list(changes)
                for tz,tid in zip(recs[uid].get("tags_zh") or [],recs[uid].get("tags_id") or []):
                    if tid:S.TAGMAP.setdefault(tz,tid)
    items,live=P.shuku52_items()
    idx=J.build_52_index(items)
    aliases=json.load(open(SITE+"/scripts/aliases.json",encoding="utf-8"))
    for z,v in S.TAGMAP.items():
        if v:
            aliases["tags"].setdefault(z,[])
            if v not in aliases["tags"][z]: aliases["tags"][z].append(v)

    # Merged benzenbu tag aliases
    for mr in recs.values():
        if mr.get("merged_from"):
            for tz,tid in zip(mr.get("tags_zh") or [],mr.get("tags_id") or []):
                if tid:
                    aliases["tags"].setdefault(tz,[])
                    if tid not in aliases["tags"][tz]:aliases["tags"][tz].append(tid)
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

    # Owner-confirmed duplicates already on 52shuku under different titles.
    confirmed_path=SITE+"/scripts/confirmed_52_duplicates.json"
    confirmed_52={}
    if os.path.exists(confirmed_path):
        with open(confirmed_path,encoding="utf-8") as f:confirmed_52=json.load(f)
    repaired_path=SITE+"/scripts/repaired_synopses.json"
    REPAIRED_SYNOPSES={}
    if os.path.exists(repaired_path):
        with open(repaired_path,encoding="utf-8") as f:REPAIRED_SYNOPSES=json.load(f)
    if REPAIRED_SYNOPSES:
        from synopsis_loops import loops as repetition_loops, ZH as synopsis_zh
        for rid,text in REPAIRED_SYNOPSES.items():
            if not isinstance(text,str) or not text.strip() or repetition_loops(text) or synopsis_zh.search(text):
                raise RuntimeError("Invalid repaired synopsis: "+str(rid))
    excluded=[]; kept=[]
    for nid,r in recs.items():
        typ=r.get("type_zh") or ""
        parts=typ.split("-")
        if typ and (len(parts)<2 or parts[1]!="百合"): continue
        if r.get("origin_set")=="baru" and r.get("orientation")!="百合": continue
        if not typ and r.get("origin_set")!="charlesskidd-jjwxc": continue
        kind,hit=J.match_52(r.get("title_zh",""),r.get("author",""),idx)
        if kind in P.EXCLUDED_MATCHES and str(nid) not in confirmed_52:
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
    try:
        TEXT_OVERRIDES=json.load(open(BASE+"/jjwxc-gl-build/text_overrides.json",encoding="utf-8"))
    except (OSError,ValueError): TEXT_OVERRIDES={}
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
        if t and not bad_translation(t):
            titles_by_zh.setdefault(N(r.get("title_zh")),t)
    extra_covers={}
    try:
        for k,v in json.load(open(BASE+"/jjwxc_gl/covers_backfill.json",encoding="utf-8")).items():
            u=valid_cover(v)
            if u: extra_covers.setdefault(str(k),u)
    except (OSError,ValueError): pass
    try:
        COVER_STATUS=json.load(open(BASE+"/jjwxc_gl/cover_status.json",encoding="utf-8"))
    except (OSError,ValueError): COVER_STATUS={}
    for fn in glob.glob(BASE+"/charlesskidd-baihe-book/data/rak/jjwxc-*.json"):
        for b in json.load(open(fn,encoding="utf-8")):
            m=re.search(r"book2/(\d+)",b.get("u",""))
            u=valid_cover(b.get("cv") or b.get("cover_url") or b.get("cover") or b.get("img"))
            if m and u:extra_covers.setdefault(m.group(1),u)
    # Preserve complete Indonesian synopses from the existing collections.
    extra_synopses={}
    for fn in glob.glob(BASE+"/charlesskidd-baihe-book/data/rak/*.json"):
        try:
            with open(fn,encoding="utf-8") as f:entries=json.load(f)
        except (ValueError,OSError):continue
        if not isinstance(entries,list):continue
        for b in entries:
            if not isinstance(b,dict):continue
            m=re.search(r"(?:book2/|novelid=)(\d+)",str(b.get("u") or ""))
            sy=b.get("sy")
            if m and isinstance(sy,str) and sy.strip():
                prev=extra_synopses.get(m.group(1),"")
                if len(sy)>len(prev):extra_synopses[m.group(1)]=sy

    def valid_translation(v):
        return bool(v and str(v).strip() and not bad_translation(v))

    for r in kept:
        nid=str(r["novel_id"])
        cover=valid_cover(r.get("cover_url")) or extra_covers.get(nid,"")
        raw=os.path.join(J.RAW_BOOK,nid+".html")
        rawdata=None
        if os.path.exists(raw) and (not cover or r.get("origin_set")=="baru"):
            with open(raw,"rb") as f:rawdata=f.read()
        if not cover and rawdata is not None:cover=J.extract_cover(rawdata)
        r["cover_url"]=cover
        # Broken or missing covers fall back to JJWXC's own cover endpoint for this novel.
        jjcover="https://i9-static.jjwxc.net/novelimage.php?novelid="+nid
        if not cover or (cover!=jjcover and COVER_STATUS.get(cover)=="bad") or re.search(r"sinaimg\.cn|ldbbs\.ldmnq\.com",cover or ""):
            r["cover_url"]=jjcover
        if rawdata is not None and r.get("origin_set")=="baru":
            full=J.extract_intro(rawdata.decode("gb18030","replace"))
            if full:
                previous=str(r.get("synopsis_zh") or "").strip()
                if full!=previous:
                    # Retain a source Indonesian synopsis only if it came from a curated collection.
                    if previous and not r.get("_source_synopsis"):
                        r["synopsis_id"]=""
                    r["synopsis_zh"]=full
                    r["synopsis_missing_on_source"]=False

        original=str(r.get("title_zh") or "").strip()
        title=str(r.get("title_id") or "").strip()
        key=re.sub(r"\s+"," ",original)
        cached=translations.get(key) or ""
        if not valid_translation(title):
            candidates=[cached,titles_by_zh.get(N(original)) or ""]
            title=next((v for v in candidates if valid_translation(v)),"")
        if not title and original and not chinese(original) and not is_english(original):title=original
        r["title_id"]=title
        if str(nid) in TEXT_OVERRIDES.get("titles",{}) and "title_id" not in r.get("_benzenbu_updated_fields",[]): r["title_id"]=TEXT_OVERRIDES["titles"][str(nid)]
        w=num(r.get("word_count"))
        r["_pages"]=num(r.get("page_estimate")) or (max(1,round(w/3000)) if w else 0)

        for field,source in [("synopsis_id","synopsis_zh"),("one_line_id","one_line_intro")]:
            original_text=str(r.get(source) or "").strip()
            value=str(r.get(field) or "").strip()
            cached=str(translations.get(original_text) or "").strip()
            if field=="synopsis_id":
                alt=extra_synopses.get(nid,"")
                curated=r.get("origin_set") in ("benzenbu-istimewa","charlesskidd-jjwxc")
                choices=[]
                if value and not is_english(value):
                    if not chinese(value):choices.append(value)
                    elif curated:
                        # Long curated Indonesian translations may retain a few names in Chinese.
                        other=max(1,len(re.findall(r"[A-Za-z]",value)))
                        if len(re.findall(r"[\u3400-\u9fff]",value))/other<0.08:choices.append(value)
                if alt and not is_english(alt) and not chinese(alt):choices.append(alt)
                if choices:
                    result=choices[0]
                else:
                    result=cached if valid_translation(cached) else ""
                r[field]=result
                r["_translation_hint_synopsis"]=value or alt
            else:
                r[field]=value if valid_translation(value) else (cached if valid_translation(cached) else "")
            if not r[field] and original_text and not chinese(original_text) and not is_english(original_text):
                r[field]=original_text

    kept.sort(key=lambda r:(-num(r.get("favorites")),-num(r.get("score")),str(r["novel_id"])))
    VIP_BACKFILL={}
    try:
        with open(BASE+"/jjwxc_gl/vip_backfill.jsonl",encoding="utf-8") as f:
            for line in f:
                try:
                    x=json.loads(line)
                    if x.get("has_vip") in (True,False): VIP_BACKFILL[str(x["novel_id"])]=x["has_vip"]
                except ValueError: pass
    except OSError: pass
    seen={}; unique=[]
    for r in kept:
        key=(N(r.get("title_zh")),N(r.get("author")))
        if key not in seen:
            seen[key]=r; unique.append(r)
        else:
            for field in ["cover_url","title_id","synopsis_id","page_estimate"]:
                if not seen[key].get(field) and r.get(field):seen[key][field]=r[field]
    kept=unique
    # Same work published twice with punctuation differences: keep the more complete record.
    DROP_DUPLICATES={"2766373"}
    kept=[r for r in kept if str(r["novel_id"]) not in DROP_DUPLICATES]

    # Owner rule: only novels displayed with at least 50 pages appear anywhere.
    before_pages=len(kept)
    removed_short={str(r["novel_id"]) for r in kept if r["_pages"]<50}
    kept=[r for r in kept if r["_pages"]>=50]
    excluded_short_count=before_pages-len(kept)
    removed_short.difference_update(str(r["novel_id"]) for r in kept)

    for r in kept:
        rid=str(r["novel_id"])
        if rid in REPAIRED_SYNOPSES:r["synopsis_id"]=REPAIRED_SYNOPSES[rid]

    name_ids=collections.defaultdict(collections.Counter)
    for r in kept:
        if r.get("author_id"): name_ids[N(r.get("author"))][str(r["author_id"])]+=1
    # Move confirmed duplicates out of every main-catalog output, preserving
    # their fully resolved metadata for the author comparison pages.
    comparison_only=[]
    for r in kept:
        nid=str(r["novel_id"])
        aid=str(r.get("author_id") or "")
        name=r.get("author") or "Penulis tidak diketahui"
        if not aid and name_ids.get(N(name)):aid=name_ids[N(name)].most_common(1)[0][0]
        r["_author_key"]=aid or "name:"+N(name)
        if nid in confirmed_52:comparison_only.append(r)
    kept=[r for r in kept if str(r["novel_id"]) not in confirmed_52]
    # Also record confirmed duplicates that may currently fall below the page limit.
    for nid,c in confirmed_52.items():
        r=recs.get(nid,{})
        excluded.append({"novel_id":nid,"title_zh":r.get("title_zh") or c["jjwxc_title_zh"],
                         "author":r.get("author") or "","match_52":c["shuku_url"],"kind":"confirmed_synopsis_duplicate"})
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
    queue={"titles":[],"tags":[],"synopses":[],"hints":{}}
    qseen={k:set() for k in ("titles","tags","synopses")}
    def enqueue(k,v,hint=""):
        v=str(v or "").strip()
        if k=="titles":v=re.sub(r"\s+"," ",v)
        if not v:
            if hint:v=str(hint).strip()
            else:return
        if v not in qseen[k] and (chinese(v) or is_english(v)):
            qseen[k].add(v);queue[k].append(v)
            if hint and is_english(hint) and not chinese(hint):queue["hints"][v]=str(hint).strip()
    # kept is sorted by popularity; full synopses precede optional one-line summaries.
    for r in kept:
        if not r.get("title_id"):enqueue("titles",r.get("title_zh"))
        if not r.get("synopsis_id"):
            enqueue("synopses",r.get("synopsis_zh"),r.get("_translation_hint_synopsis",""))
    for row in tagdata:
        if not row[1]:enqueue("tags",row[0])
    for r in kept:
        if not r.get("viewpoint_id") and r.get("viewpoint"):enqueue("tags",r.get("viewpoint"))
        if r.get("category") and chinese(r["category"]) and r["category"] not in CATEGORY_ID:enqueue("tags",r["category"])
        if r.get("viewpoint_id") and chinese(r.get("viewpoint_id")):enqueue("tags",r.get("viewpoint") or r.get("viewpoint_id"))
    queue_seen=qseen["synopses"]
    optional=[]
    for r in kept:
        v=str(r.get("one_line_intro") or "").strip()
        if not r.get("one_line_id") and v and chinese(v) and v not in translations and v not in queue_seen:
            queue_seen.add(v);optional.append(v)
    queue["synopses"].extend(optional)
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
        if vip is None:
            vb=VIP_BACKFILL.get(nid)
            if vb in (True,False): vip=vb
        # Merged benzenbu VIP remains unknown
        if r.get("merged_from"):vip=None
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
        if str(nid) in TEXT_OVERRIDES.get("synopses",{}) and "synopsis_id" not in r.get("_benzenbu_updated_fields",[]): r["synopsis_id"]=TEXT_OVERRIDES["synopses"][str(nid)]
        if str(nid) in REPAIRED_SYNOPSES:r["synopsis_id"]=REPAIRED_SYNOPSES[str(nid)]
        details[d][nid]={"z":r.get("synopsis_zh") or "","i":r.get("synopsis_id") or "",
                         "v":(r.get("viewpoint_id") if r.get("viewpoint_id") and not chinese(r.get("viewpoint_id")) else translations.get(str(r.get("viewpoint") or r.get("viewpoint_id") or "").strip(),"") or r.get("viewpoint_id") or ""),
                         "o":r.get("one_line_id") or "",
                         "p":romanize(r.get("title_zh") or ""),
                         "a":author_display(authors[ai]["a"]),
                         "m":bool(r.get("synopsis_missing_on_source"))}

    # Preserve author pages even when every catalog novel by that author is a duplicate.
    for r in comparison_only:
        key=r["_author_key"]
        if key not in author_map:
            author_map[key]=len(authors)
            authors.append({"k":key,"a":r.get("author") or "Penulis tidak diketahui","n":0,"f":0,"sc":0})

    # Keep only shelves with at least 20 novels and remap every book's indices.
    fallback_i=next(i for i,d in enumerate(DEFS) if "@fallback:*" in d[3])
    popular_i=next((i for i,d in enumerate(DEFS) if d[0]=="sorotan-terpopuler"),None)
    shelf_counts=collections.Counter(g for b in books for g in b[10])
    keep={i for i in range(len(DEFS)) if i!=fallback_i and shelf_counts[i]>=20}
    orphans=[]
    for b in books:
        b[10]=[g for g in b[10] if g in keep]
        if not any(g!=popular_i for g in b[10]):orphans.append(b)
    if len(orphans)>=20:
        keep.add(fallback_i)
        for b in orphans:b[10].append(fallback_i)
    mapping={old:new for new,old in enumerate(sorted(keep))}
    DEFS[:]=[d for i,d in enumerate(DEFS) if i in keep]
    active_groups=[gi for gi in range(len(GROUPS)) if any(GROUP_OF[d[0]][0]==gi for d in DEFS)]
    group_map={old:new for new,old in enumerate(active_groups)}
    GROUPS[:]=[GROUPS[i] for i in active_groups]
    for i,g in enumerate(GROUPS):
        g[1][:]=[x for x in g[1] if any(d[0]==x[0] for d in DEFS)]
    for slug,(gi,gn) in list(GROUP_OF.items()):
        if gi in group_map:GROUP_OF[slug]=(group_map[gi],gn)
    for b in books:b[10]=[mapping[g] for g in b[10]]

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
    author_info=[{"pages":[],"tags":collections.Counter()} for _ in authors]
    for b in books:
        info=author_info[b[3]]
        pc=int(float(b[22] or 0)) if b[22] is not None else (max(1,int(b[4]/3000+0.5)) if b[4] else 0)
        if pc:info["pages"].append(pc)
        for t0 in b[7]:
            lab=tagdata[t0][1]
            if lab and not chinese(lab):info["tags"][lab]+=1
    dump("data/book-index.json",{str(b[0]):b[19]//CHUNK for b in books})
    aterms=[set() for _ in authors]
    for b in books:
        ai=b[3]
        aterms[ai].add(b[1]); aterms[ai].add(b[2] or "")
        for gi in b[10]:
            g=shelves[gi]
            aterms[ai].update([g["name"],g.get("zh","")]+list(g.get("aliases") or []))
    for b in books:
        for t in b[7]:
            row=tagdata[t]
            aterms[b[3]].update([row[0],row[1]]+list(row[2] or []))
    for r in comparison_only:
        ai=author_map[r["_author_key"]]
        aterms[ai].add(r.get("title_zh") or "");aterms[ai].add(r.get("title_id") or "")
        c=confirmed_52[str(r["novel_id"])]
        aterms[ai].add(c["shuku_title_zh"]);aterms[ai].add(c["shuku_title_id"])
    dump("data/author_terms.json",[" | ".join(sorted(x for x in a if x)) for a in aterms])
    for i,info in enumerate(author_info):
        pages0=info["pages"]
        aa[i].extend([author_display(authors[i]["a"]),min(pages0) if pages0 else 0,max(pages0) if pages0 else 0,
                      [t0 for t0,_ in info["tags"].most_common(3)]])
    build_s52(books,aa)
    import author_compare
    comparison_records=[]
    for r in comparison_only:
        comparison_records.append({"author_index":author_map[r["_author_key"]],"record":{
            "novel_id":str(r["novel_id"]),"title_zh":r.get("title_zh") or "",
            "title_id":r.get("title_id") or "","author":aa[author_map[r["_author_key"]]][1],
            "cover_url":r.get("cover_url") or "","favorites":num(r.get("favorites")),
            "score":num(r.get("score")),"word_count":num(r.get("word_count")),
            "page_estimate":r["_pages"],"status":r.get("status") or ""}})
    author_compare.build(BASE,books,aa,dump,J,removed_short=removed_short,comparison_records=comparison_records)
    dump("data/authors.json",aa)
    dump("data/tags.json",tagdata)
    import s52_similarity
    s52_similarity.build(BASE,books,aa,kept,tagdata,shelves,genres,dump)
    keys=set()
    for fn in glob.glob(SITE+"/assets/s52sim/*.json"):
        if fn.endswith("keys.json"): continue
        try: keys.update(json.load(open(fn,encoding="utf-8")).get("items",{}).keys())
        except (OSError,ValueError,AttributeError): pass
    dump("assets/s52sim/keys.json",sorted(keys))
    import jjwxc_lookup
    lookup_recs=dict(held_back);lookup_recs.update(recs)
    jjwxc_lookup.build(BASE,lookup_recs,books,aa,kept,removed_short,excluded,idx,J,S,dump)
    import cek52_index
    cek52_index.build(BASE, SITE, dump)
    version=hashlib.sha256((json.dumps([books,tagdata,aa],ensure_ascii=False,separators=(",",":"))+
        "".join(open(SITE+"/assets/"+f,encoding="utf-8").read() for f in ["app.js","style.css","s52.json","s52_authors.json","cek52.js"] if os.path.exists(SITE+"/assets/"+f))+"".join(open(f,encoding="utf-8").read() for f in sorted(glob.glob(SITE+"/data/compare/*.json")+glob.glob(SITE+"/assets/s52sim/*.json")+glob.glob(SITE+"/data/jjlookup/*.json")+glob.glob(SITE+"/data/cek52/*.json")+glob.glob(SITE+"/data/cek52/syn/*.json")+glob.glob(SITE+"/data/jjsim/*.json")))).encode()).hexdigest()[:12]
    dump("data/manifest.json",{"n":len(books),"chunks":chunks,"shelves":shelves,"updated":updated,"vip_known":vip_known,"authors":len(authors),"v":version})

    pages=[]
    def page(path,title,body,mode,active,**cfg):
        root="../" if "/" in path else ""
        nav=[("index.html","Beranda","home"),("semua.html","Semua Novel","all"),("genre.html","Rak Genre","genres"),("penulis.html","Penulis Favorit","authors")]
        navhtml="".join(f'<a href="{root}{u}"'+(' aria-current="page"' if k==active else '')+f'>{label}</a>' for u,label,k in nav)
        names={d[0]:d[1] for d in DEFS}
        quick="".join(f'<a href="{root}rak/{s}.html">{E(names[s])}</a>' for s in ["kuno","modern","xianxia","kampus","apokaliptik","pertanian","abo"] if s in names)
        config=json.dumps({"mode":mode,"root":root,"v":version,**cfg},ensure_ascii=False).replace("<","\\u003c")
        extra_script=f'<script src="{root}assets/cek52.js?v={version}"></script>' if mode=="cek52" else ""
        h=f"""<!doctype html>
<html lang="id"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><meta name="theme-color" content="#0f766e">
<title>{E(title)}</title><link rel="icon" type="image/png" sizes="32x32" href="{root}assets/favicon-32x32.png?v={version}"><link rel="icon" type="image/svg+xml" href="{root}assets/favicon.svg?v={version}"><link rel="apple-touch-icon" sizes="180x180" href="{root}assets/apple-touch-icon.png?v={version}"><link rel="stylesheet" href="{root}assets/style.css?v={version}"></head>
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
<script>window.SITE={config};</script><script src="{root}assets/app.js?v={version}"></script>{extra_script}</body></html>
"""
        write(path,h); pages.append(path)

    colors=["#0f766e"]
    def genre_grid(limit=None):
        if limit:
            palette=['#0f766e', '#a64d70', '#5265ad', '#a56832', '#477d45', '#8057a5', '#327e9b', '#b3524d', '#8a7530', '#397f78', '#a04f91', '#496fa8', '#587e3b', '#9c5c43', '#6262a5']
            out='<div class="shelves home-shelves">'
            for n,s0 in enumerate(shelves[:limit],1):
                out+=f'<a class="shelf home-shelf" style="--accent:{palette[(n-1)%len(palette)]}" href="rak/{s0["slug"]}.html"><span class="zh">Rak {n}</span><b>{E(s0["name"])}</b><span class="home-shelf-desc" title="{E(s0["desc"])}">{E(s0["desc"])}</span><span class="home-shelf-bottom"><span class="home-shelf-count">{F(s0["n"])} novel</span><span aria-hidden="true">↗</span></span></a>'
            return out+"</div>"
        out='<div class="directory-search"><label for="shelf-search">Cari rak</label><span class="clearwrap"><input id="shelf-search" type="search" placeholder="Cari rak, atau tempel tautan 52shuku untuk cerita serupa…" autocomplete="off"><button type="button" id="shelf-clear" class="clear" aria-label="Hapus pencarian rak" hidden>×</button></span><p id="shelf-info" class="small" role="status">'+F(len(shelves))+f' rak dalam {len(GROUPS)} bagian</p></div>'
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
<h1>Temukan Cerita GL<br><span class="hero-accent">Favoritmu Berikutnya</span></h1>
<p class="lead">Novel GL dari JJWXC, dengan pilihan acak yang berganti setiap halaman dibuka. Jelajahi dunia, genre, dan penulis favoritmu.</p>
<div class="cta"><a class="btn primary" href="semua.html">Jelajahi semua novel →</a><a class="btn" href="penulis.html">Lihat penulis favorit</a></div></div>
<div class="hero-side"><div><b>{F(len(books))}</b><span>novel di rak</span></div><div><b>{len(shelves)}</b><span>rak genre</span></div><div><b>{F(sum(1 for a in authors if a["n"]>0))}</b><span>penulis</span></div></div></section>
<section class="section"><div class="sectionhead"><div><p class="kicker">PILIHAN DARI SELURUH KOLEKSI</p><h2>Novel Pilihan Acak</h2></div><a href="semua.html">Lihat semua →</a></div><div class="shuffle-row"><button type="button" class="btn" id="home-shuffle">🎲 Kocok Sampul</button><span class="small">Pilih 1 buku acak dari koleksi lengkap</span></div><div id="grid" class="grid"></div></section>
<section class="section"><div class="sectionhead"><div><p class="kicker">PILIH SUASANA</p><h2>Rak Genre</h2></div><a href="genre.html">Semua genre →</a></div>{genre_grid(8)}</section>
<section class="section"><div class="sectionhead"><div><p class="kicker">BERDASARKAN TOTAL FAVORIT</p><h2>Penulis Favorit</h2></div><a href="penulis.html">Peringkat penulis →</a></div><div class="authorpreview">"""
    home_authors=[aa[ai] for ai in ranked[:8]]
    from subprocess import run as run_proc, PIPE
    # Prerender static homepage rows with the browser's shared component.
    component=shared_author_component()
    prerender="""const fs=require('fs');const d=JSON.parse(fs.readFileSync(0,'utf8'));
const R='',fmt=n=>Number(n||0).toLocaleString('id-ID');
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
"""+component+"\nprocess.stdout.write(d.map((a,i)=>authorRow(a,i+1)).join(''));"
    home+=run_proc(["node","-e",prerender],input=json.dumps(home_authors,ensure_ascii=False),text=True,stdout=PIPE,check=True).stdout
    home+="</div></section>"
    home+='<section class="section home-cek52" aria-labelledby="home-cek52-title"><a class="home-cek52-card" href="cek52.html"><div><p class="kicker">CEK DUPLIKAT</p><h2 id="home-cek52-title">Cek 52shuku</h2><p>Tempel sinopsis atau tautan JJWXC untuk memeriksa apakah ceritanya sudah ada di 52shuku, meskipun dengan judul yang berbeda.</p></div><span class="home-cek52-go">Buka Cek 52shuku →</span></a></section>'
    ksp_genres="".join(f'<option value="{i}">{E(s["name"])} ({F(s["n"])})</option>' for i,s in enumerate(shelves))
    home+=KSP_HTML.replace("{PAGES}",thickness_options(books)).replace("{TOTAL}",F(len(books))).replace("{GENRES}",ksp_genres).replace("10.170 novel tersedia",F(len(books))+" novel tersedia")
    top=books[:12]
    from home_data import generate_home
    home_counts=generate_home(SITE,dump)
    page("index.html","Rak JJWXC GL",home,"home","home",books=top,homeCounts=home_counts,
         authors={str(b[3]):aa[b[3]] for b in top},
         tags={str(t):tagdata[t] for b in top for t in b[7]},shelves=[{k:v for k,v in s.items() if k!="files"} for s in shelves])

    gopts="".join(f'<option value="{s["slug"]}">{E(s["name"])} ({F(s["n"])})</option>' for s in shelves)
    filters=FILTERS.replace(">Semua genre</option>",f">Semua genre ({F(len(books))})</option>").replace("{genres}",gopts).replace("{vipnote}",E(vipnote)).replace("{pages}",thickness_options(books))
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
            elif k.startswith("@t:"):label="Judul/sinopsis: "+k[3:]
            else:label=k.split(":",1)[-1].lstrip("=")
            if label not in rules:rules.append(label)
        body=f'<div class="pagehead shelf-heading" style="--accent:{colors[s["group"]%len(colors)]}"><p class="crumb"><a href="../genre.html">Rak Genre</a> / Bagian {s["group"]+1} · {E(s["groupName"])}</p><h1>Rak {g+1} · {E(s["name"])}</h1><p class="lead">{E(s["desc"])}</p><p class="small"><b>{F(s["n"])} novel</b> · Aturan rak: {E(", ".join(dict.fromkeys(rules)))}</p></div>'+filters
        page(f'rak/{s["slug"]}.html',s["name"]+" · Rak JJWXC GL",body,"shelf","genres",shelf=g)

    eligible_authors=[a0 for a0 in aa if a0[2]>=2]
    body=f'<div class="pagehead author-intro"><p class="crumb" id="author-back"><a href="index.html">← Beranda</a></p><h1 id="author-title">Penulis Favorit</h1><p class="lead" id="author-lead">Penulis dengan 2 novel GL atau lebih. Pilih penulis untuk membuka rak mini berisi sampul buku, sinopsis lengkap, Kocok Sampul, dan Bandingkan.</p><div class="author-stats" id="author-stats"><div><b>{F(len(eligible_authors))}</b><span>penulis</span></div><div><b>{F(sum(a0[2] for a0 in eligible_authors))}</b><span>novel di etalase</span></div><div><b>{F(len(books))}</b><span>novel dalam koleksi</span></div></div></div>'
    body+='<section id="author-list-section"><div class="author-searchbox"><span aria-hidden="true">⌕</span><input id="aq" type="search" aria-label="Cari penulis" placeholder="Cari penulis, genre, atau tempel tautan 52shuku…"><button type="button" id="aq-clear">Hapus</button></div><div class="author-sort"><span class="chiplabel">URUTAN</span><button type="button" class="chip on" data-asort="2" aria-pressed="true">Terbanyak Karyanya</button><button type="button" class="chip" data-asort="3" aria-pressed="false">Terbanyak Disukai</button></div><p id="author-info" role="status"></p><ol id="authors" class="author-directory"></ol><div id="author-more" class="more"></div></section>'
    body+='<section id="author-books" aria-label="Perbandingan novel" hidden><div id="grid" class="grid"></div><nav id="more" class="more" aria-label="Halaman hasil"></nav></section>'
    page("penulis.html","Penulis Favorit · Rak JJWXC GL",body,"authors","authors")
    cek_body = """<div class="pagehead"><p class="kicker">CEK DUPLIKAT</p><h1>Cek 52shuku</h1>
<p class="lead">Tempel sinopsis JJWXC (Indonesia atau Mandarin), tautan JJWXC, atau ID novel. Pencarian membandingkan nama tokoh, penulis, dan isi sinopsis dengan koleksi 52shuku, termasuk jika judulnya berbeda.</p></div>
<section class="cek-form">
<label for="cek-text">Sinopsis atau tautan JJWXC</label>
<textarea id="cek-text" rows="8" placeholder="Tempel sinopsis di sini, atau tautan JJWXC, atau ID novel"></textarea>
<label for="cek-author">Nama penulis (opsional)</label>
<input id="cek-author" type="text" placeholder="Contoh: penulis Mandarin atau pinyin" autocomplete="off">
<div class="cek-actions"><button type="button" class="btn primary" id="cek-go">Cari di 52shuku</button><button type="button" class="btn" id="cek-clear">Hapus</button></div>
<p class="small" id="cek-status" role="status" aria-live="polite"></p>
</section>
<div id="cek-results" aria-live="polite"></div>"""
    page("cek52.html","Cek 52shuku · Rak JJWXC GL", cek_body, "cek52", "cek52")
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
    stats={"novels":len(books),"excluded_short":excluded_short_count,"sources":dict(collections.Counter(r["origin_set"] for r in kept)),"excluded_52":len(excluded),
           "covers":sum(bool(b[21]) for b in books),"translated_titles":sum(bool(b[2]) for b in books),"authors":len(authors),"vip_known":vip_known,"pages":len(pages),"shelves":{s["slug"]:s["n"] for s in shelves},"updated":updated}
    with open(BASE+"/jjwxc-gl-build/build_stats.json","w") as f: json.dump(stats,f,ensure_ascii=False,indent=2)
    with open(BASE+"/jjwxc-gl-build/excluded_52.json","w") as f: json.dump(excluded,f,ensure_ascii=False)
    print(json.dumps({k:v for k,v in stats.items() if k!="shelves"},ensure_ascii=False))

if __name__=="__main__":
    main()
