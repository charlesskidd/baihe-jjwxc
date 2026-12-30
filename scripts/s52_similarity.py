"""Precompute similar JJWXC novels for 52shuku titles."""
import os, re, json, glob, math, time, collections, ctypes, subprocess, tempfile, shutil, unicodedata, html
from urllib.parse import urlsplit, unquote
import numpy as np
from author_compare import load, normalize, loose, norm_author

CARD_BUCKETS = 32

def slug(u):
    s = unquote(urlsplit(str(u or "")).path.rsplit("/", 1)[-1])
    return re.sub(r"_\d+$", "", re.sub(r"\.html?$", "", s, flags=re.I))

GENERIC = {
    "百合","gl","yuri","girllove","girls love","女女","女同","蕾丝","原创","小说","文",
    "爱情","爱情小说","言情","甜","甜文","虐","he","be","完结","已完结","连载","番外",
    "主攻","主受","互攻","主攻文","主受文","互攻文","双女主","女主","主角","百合文",
    "现代百合","古代百合","其他","无","全","短篇","长篇","中篇","爽文"
}

def tagkey(t):
    t = unicodedata.normalize("NFKC", str(t or "")).strip().lower()
    t = re.sub(r"^[#\s]+|[#$%\s]+$", "", t)
    return t

def bigrams(text):
    text = html.unescape(unicodedata.normalize("NFKC", str(text or "")))
    text = re.sub(r"<[^>]+>", " ", text)[:1800]
    out = collections.Counter()
    for part in re.findall(r"[\u3400-\u9fff]+", text):
        for i in range(len(part)-1):
            out[("z", part[i:i+2])] += 1
    return out

STOP_ID = set("yang dan di ke dari ini itu untuk dengan adalah akan dalam pada atau juga karena sebagai tidak ia dia mereka saya aku kamu kita nya telah sudah agar bisa dapat ada oleh seorang saat ketika setelah namun tetapi tapi sangat hanya masih lagi jadi menjadi dirinya sendiri sebuah para lebih kemudian hingga satu dua".split())

def idwords(text):
    return collections.Counter(("i", w) for w in re.findall(r"[a-z]{3,}", str(text or "").lower()) if w not in STOP_ID)

def build(base, books, aa, kept, tagdata, shelves, genres, dump):
    start = time.time()
    root = os.path.join(base, "jjwxc-gl")
    live = load(base + "/data52/shuku52_gl_index.json")
    if not isinstance(live, dict): return
    lookup = load(root + "/assets/s52.json")["n"]
    outdir = os.path.join(root, "assets", "s52sim")
    os.makedirs(outdir, exist_ok=True)

    # Collect every JJWXC source, including authors absent from our published dataset.
    jj = {}
    def add(x, override=True):
        nid = str(x.get("novel_id") or x.get("id") or "")
        if not nid.isdigit(): return
        title = str(x.get("title_zh") or x.get("title") or "").strip()
        if not title: return
        r = jj.setdefault(nid, {"novel_id":nid})
        vals = {
            "title_zh":title, "author":x.get("author") or "",
            "tags_zh":x.get("tags_zh") or [], "synopsis_zh":x.get("synopsis_zh") or "",
            "synopsis_id":x.get("synopsis_id") or "", "era":x.get("era") or "",
            "category":x.get("category") or "", "origin":x.get("origin") or "",
            "type_zh":x.get("type_zh") or ""
        }
        for k,v in vals.items():
            if v and (override or not r.get(k)): r[k]=v

    for path in sorted(glob.glob(base+"/raw/bookbase/*")) + sorted(glob.glob(base+"/probe/**/*.html",recursive=True)):
        if not os.path.isfile(path) or "/backup_dedup/" in path: continue
        import jjwxc_collect as J
        with open(path,"rb") as f: data=f.read()
        for x in J.parse_list(data)[1]: add(x,False)

    for path in sorted(glob.glob(base+"/probe/bb_fav/top1000*.json")):
        for x in load(path) or []:
            if isinstance(x,dict): add(x,False)

    special=load(base+"/benzenbu-baihe-book/source/jjwxc_gl_special_shelf.json.gz")
    if isinstance(special,dict):
        for x in special.get("novels",[]): add(x)
    paths=sorted(glob.glob(base+"/jjwxc_gl/excluded_52_title_only*")) + sorted(glob.glob(base+"/jjwxc-gl-build/excluded_52*.json"))
    paths += [base+"/jjwxc_gl/details.jsonl"]
    for path in paths:
        if not os.path.isfile(path): continue
        data=load(path)
        if isinstance(data,dict): data=list(data.values())
        for x in data:
            if isinstance(x,dict): add(x)
    for r in kept: add(r)

    by_at=collections.defaultdict(list)
    by_t=collections.defaultdict(list)
    for nid,r in jj.items():
        k=loose(r["title_zh"])
        if k:
            by_at[(norm_author(r.get("author")),k)].append(nid)
            by_t[k].append(nid)

    fallback={}
    def add_fallback(u,z="",idi="",tags=None,extra=None):
        s=slug(u)
        if not s:return
        d=fallback.setdefault(s,{"z":"","i":"","tags":[]})
        for k,v in (("z",z),("i",idi)):
            if isinstance(v,str) and len(v)>len(d[k]):d[k]=v
        for t in tags or []:
            if isinstance(t,str) and t not in d["tags"]:d["tags"].append(t)
        if extra:
            for k,v in extra.items():
                if v and not d.get(k):d[k]=v

    for x in load(base+"/benzenbu-baihe-book/source/novels.json.gz") or []:
        if not isinstance(x,dict):continue
        for u in [x.get("url")]+list(x.get("alt_urls") or []):
            if isinstance(u,str) and u:
                add_fallback(u,x.get("synopsis_zh_full") or "",x.get("synopsis_id_long") or x.get("synopsis_id_short") or "",x.get("tags_zh") or [])

    translated_tags={}
    for original,translated,aliases in tagdata:
        for name in [translated]+list(aliases or []):
            if name:translated_tags.setdefault(tagkey(name),original)

    for path in sorted(glob.glob(base+"/charlesskidd-baihe-book/data/rak/*.json")):
        data=load(path)
        if not isinstance(data,list):continue
        for b in data:
            if isinstance(b,dict) and "52shuku" in str(b.get("u") or ""):
                sy=b.get("sy") or ""
                tags=[translated_tags.get(tagkey(t),t) for t in (b.get("tg") or []) if isinstance(t,str)]
                chinese=bool(re.search(r"[\u3400-\u9fff]",sy))
                add_fallback(b["u"],sy if chinese else "","" if chinese else sy,tags)

    def canonical(t):
        t=tagkey(t)
        t=translated_tags.get(t,t)
        if re.search(r"[\u3400-\u9fff]",t):
            t=re.sub(r"^(?:gl|yuri)|(?:gl|yuri)$","",t,flags=re.I).strip()
        return t

    # Build candidate metadata.
    tags_by_index=[str(t[0]) for t in tagdata]
    candidate_tags=[]
    for b in books:
        candidate_tags.append(list(dict.fromkeys(canonical(tags_by_index[t]) for t in b[7] if 0<=t<len(tags_by_index))))

    queries=[]
    stats=collections.Counter()
    seen_slugs=set()
    for it in live["items"]:
        s=slug(it.get("url"))
        if not s or s in seen_slugs or s not in lookup:continue
        seen_slugs.add(s)
        row=lookup[s]
        title=str(row[1] or it.get("title") or "")
        note=str(it.get("note") or "")
        mnote=re.search(r"简介\s*[:：]\s*(.*)",note,re.S)
        note_syn=html.unescape(mnote.group(1)).strip() if mnote else ""
        author=str(it.get("author") or "")
        if not author:
            aidx=row[0]
            # The live index normally supplies the author; recover missing names from the note header.
            am=re.search(r"作者\s*[:：]\s*([^\s【\[]+)",note)
            if am:author=re.split(r"文案|简介",am.group(1))[0]
        fb=fallback.get(s,{})
        aliases=[title]
        am=re.search(r"《([^《》]{1,120})》",note[:160])
        if am and "/" in am.group(1) and re.match(r"\s*作者",note[am.end():]):
            parts=[p.strip() for p in am.group(1).split("/") if p.strip()]
            if loose(title) in [loose(p) for p in parts]:
                aliases.extend(p for p in parts if p!=title)

        matches=[]
        for alias in aliases:
            matches=by_at.get((norm_author(author),loose(alias)),[])
            if matches:break
        if not matches:
            same=by_t.get(loose(title),[])
            if len({norm_author(jj[n].get("author")) for n in same})==1 and same:
                matches=same
        matched=None
        if matches:
            matched=jj[max(matches,key=lambda n:(bool(jj[n].get("synopsis_zh")),len(jj[n].get("tags_zh") or []),len(jj[n].get("synopsis_zh") or "")))]
        stats["matched" if matched else "fallback"]+=1

        ftags=[t for t in list(it.get("tags") or [])+list(fb.get("tags") or []) if norm_author(t)!=norm_author(author)]
        z=(matched or {}).get("synopsis_zh") or fb.get("z") or note_syn
        idi=(matched or {}).get("synopsis_id") or fb.get("i") or ""
        ts=list((matched or {}).get("tags_zh") or [])
        ts.extend(ftags)
        feature=dict(matched or {})
        feature.update(title_zh=(matched or {}).get("title_zh") or title,tags_zh=ts,synopsis_zh=z)
        gs=genres(feature)
        translated=row[2] if len(row)>2 and row[2] else ""
        queries.append({"slug":s,"title":translated or "novel ini","original":title,"aliases":aliases,
                        "author":author,"matches":matches,"tags":list(dict.fromkeys(canonical(t) for t in ts)),
                        "genres":gs,"z":z,"i":idi})

    N=len(books)
    popular_slug={i for i,s in enumerate(shelves) if s["slug"] in ("sorotan-terpopuler","kisah-lain")}
    df=collections.Counter()
    gdf=collections.Counter()
    for ts,b in zip(candidate_tags,books):
        df.update(ts);gdf.update(set(b[10]))

    def ignore(t):
        return not t or t in GENERIC or df[t]>N*.45

    def vecnorm(v):
        norm=math.sqrt(sum(x*x for x in v.values()))
        return {k:x/norm for k,x in v.items() if x} if norm else {}

    def tagvec(ts):
        return vecnorm({("t",t):math.log((N+1)/(df[t]+1))+1 for t in ts if not ignore(t)})
    def genrevec(gs):
        return vecnorm({("g",g):math.log((N+1)/(gdf[g]+1))+1 for g in gs if g not in popular_slug})

    details={}
    for path in sorted(glob.glob(root+"/data/detail/*.json")):
        d=load(path)
        if isinstance(d,dict):
            for nid,v in d.items():details[str(nid)]=v

    # Keep counts compact by interning each feature as it is created.
    terms={}
    def intern(f):
        v=terms.get(f)
        if v is None:v=terms[f]=len(terms)
        return v

    for i,b in enumerate(books):
        d=details.get(str(b[0]),{})
        queries.append({"own":str(b[0]),"slug":"jj"+str(b[0]),"title":b[2] or b[1],"original":b[1],
                        "aliases":[b[1]],"author":aa[b[3]][1],"matches":[str(b[0])],
                        "tags":candidate_tags[i],"genres":list(b[10]),"z":d.get("z") or "","i":d.get("i") or ""})
        jj[str(b[0])] = dict(jj.get(str(b[0]),{}),title_zh=b[1])

    doc_text=[]
    text_df=collections.Counter()
    need_id=any(not bigrams(q["z"]) and q["i"] for q in queries)
    for b in books:
        d=details.get(str(b[0]),{})
        c=bigrams(d.get("z") or "")
        if need_id:c.update(idwords(d.get("i") or ""))
        cc={intern(k):v for k,v in c.items()}
        doc_text.append(cc)
        text_df.update(cc)
    details.clear()

    inv_terms=text_df
    def textvec(c,only=None):
        v={}
        for k,n in c.items():
            freq=inv_terms.get(k,0)
            if not freq:continue
            v[k]=(1+math.log(n))*(math.log((N+1)/(freq+1))+1)
        return vecnorm(v)

    postings=collections.defaultdict(list)
    for i,b in enumerate(books):
        for f,w in tagvec(candidate_tags[i]).items():postings[intern(f)].append((i,w))
        for f,w in genrevec(b[10]).items():postings[intern(f)].append((i,w))

    # Separate language vectors so Indonesian fallback synopses have their own normalization.
    lang_of=None
    if need_id:
        lang_of={}
        for f,k in terms.items():
            if isinstance(f,tuple) and f[0] in ("z","i"):lang_of[k]=f[0]

    for i in range(N):
        c=doc_text[i]
        groups=[c] if not need_id else [
            {k:v for k,v in c.items() if lang_of.get(k)=="z"},
            {k:v for k,v in c.items() if lang_of.get(k)=="i"}
        ]
        for group in groups:
            for k,w in textvec(group).items():postings[k].append((i,w))
    doc_text.clear()

    title_index=collections.defaultdict(list)
    id_index={}
    dup=np.zeros(N,dtype=np.int32)
    seen=set()
    for i,b in enumerate(books):
        id_index[str(b[0])]=i
        k=loose(b[1])
        title_index[k].append(i)
        unique=(k,b[3])
        if unique in seen:dup[i]=1
        seen.add(unique)

    qp=[0];qt=[];qw=[];ep=[0];ed=[]
    for q in queries:
        v=collections.defaultdict(float)
        for f,w in tagvec(q["tags"]).items():
            if f in terms:v[terms[f]]+=.40*w
        for f,w in genrevec(q["genres"]).items():
            if f in terms:v[terms[f]]+=.25*w
        c=bigrams(q["z"])
        if not c and q["i"]:c=idwords(q["i"])
        tv=textvec({terms[k]:n for k,n in c.items() if k in terms})
        for k,w in tv.items():v[k]+=.35*w
        for k,w in v.items():
            qt.append(k);qw.append(w)
        qp.append(len(qt))

        exclude=set()
        for nid in q["matches"]:
            if nid in id_index:exclude.add(id_index[nid])
        titles=list(q["aliases"])
        for nid in q["matches"]:titles.append(jj[nid]["title_zh"])
        for title in titles:
            for i in title_index.get(loose(title),[]):
                ba=norm_author(aa[books[i][3]][1])
                if ba==norm_author(q["author"]) or str(books[i][0]) in q["matches"]:
                    exclude.add(i)
                elif not q["matches"] and loose(title)==loose(q["original"]):
                    # User's existing rule: identical normalized titles count as the same work.
                    if normalize(books[i][1])==normalize(title):exclude.add(i)
        ed.extend(sorted(exclude));ep.append(len(ed))

    maxfav=max([math.log1p(max(0,b[8] or 0)) for b in books] or [1]) or 1
    pop=np.asarray([.025*math.log1p(max(0,b[8] or 0))/maxfav for b in books],dtype=np.float32)
    popular=np.asarray(sorted(range(N),key=lambda i:(-(books[i][8] or 0),i)),dtype=np.int32)

    V=len(terms)
    tp=np.zeros(V+1,dtype=np.int32)
    total=sum(len(v) for v in postings.values())
    td=np.empty(total,dtype=np.int32);tw=np.empty(total,dtype=np.float32)
    pos=0
    for t in range(V):
        tp[t]=pos
        arr=postings.pop(t,None)
        if arr:
            a=np.asarray(arr,dtype=np.float64)
            td[pos:pos+len(arr)]=a[:,0].astype(np.int32)
            tw[pos:pos+len(arr)]=a[:,1].astype(np.float32)
            pos+=len(arr)
    tp[V]=pos

    K=min(20,N)
    out=np.empty((len(queries),K),dtype=np.int32)
    arrays=[
        np.asarray(qp,np.int32),np.asarray(qt,np.int32),np.asarray(qw,np.float32),
        tp,td,tw,np.asarray(ep,np.int32),np.asarray(ed,np.int32),pop,popular,dup,out
    ]
    compiler=shutil.which("gcc") or shutil.which("cc")
    if not compiler:raise RuntimeError("A C compiler is required to precompute similar novels")
    with tempfile.TemporaryDirectory(prefix="baihe-sim-") as tmp:
        libpath=os.path.join(tmp,"sim.so")
        source=os.path.join(os.path.dirname(os.path.abspath(__file__)),"s52_similarity.c")
        cmd=[compiler,"-O3","-shared","-fPIC","-fopenmp",source,"-o",libpath]
        subprocess.run(cmd,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        lib=ctypes.CDLL(libpath)
        fn=lib.rank_sim
        fn.argtypes=[ctypes.c_int]*3+[ctypes.c_void_p]*len(arrays)
        fn.restype=None
        fn(len(queries),N,K,*[ctypes.c_void_p(a.ctypes.data) for a in arrays])

    own={}
    for r in kept:
        typ=r.get("type_zh") or ""
        parts=typ.split("-")
        if typ and (len(parts)<2 or parts[1]!="百合"):continue
        if r.get("origin_set")=="baru" and r.get("orientation")!="百合":continue
        if not typ and r.get("origin_set")!="charlesskidd-jjwxc":continue
        own[str(r["novel_id"])]=True
    allowed=set()
    for i,b in enumerate(books):
        pages=int(float(b[22] or 0)) if b[22] is not None else (max(1,int(b[4]/3000+0.5)) if b[4] else 0)
        if pages>=50 and (str(b[0]) in own or (not kept and b is not None)):
            allowed.add(i)

    shards=collections.defaultdict(dict)
    own_shards=[collections.OrderedDict() for _ in range(64)]
    used=set()
    for qi,q in enumerate(queries):
        ids=[int(i) for i in out[qi] if i>=0 and int(i) in allowed]
        used.update(ids)
        scores=collections.defaultdict(float)
        qg=set(q["genres"])-popular_slug
        for rank,i in enumerate(ids):
            for g in books[i][10]:
                if g in popular_slug:continue
                weight=(math.log((N+1)/(gdf[g]+1))+1)*(1 if g in qg else .25)
                scores[g]+=weight/(1+rank*.08)
        chosen=sorted(scores,key=lambda g:(-scores[g],g))[:5]
        if q.get("own"):
            nid=q["own"]
            own_shards[int(nid)%64][nid]=[str(books[i][0]) for i in ids if str(books[i][0])!=nid]
            used.add(id_index[nid])
            continue
        prefix=q["slug"][0].lower()
        if not re.fullmatch(r"[a-z0-9]",prefix):prefix="other"
        shards[prefix][q["slug"]]={
            "t":q["title"],
            "ids":[str(books[i][0]) for i in ids],
            "g":chosen
        }

    for i,data in enumerate(own_shards):dump(f"data/jjsim/{i:02d}.json",data)
    written=set()
    for prefix,data in shards.items():
        path=f"assets/s52sim/{prefix}.json"
        compact={"items":data,"shelves":[[sh["slug"],sh["name"]] for sh in shelves]}
        dump(path,compact);written.add(os.path.join(root,path))
    for path in glob.glob(outdir+"/*.json"):
        if path not in written:os.remove(path)

    cards=[{"b":{},"a":{}} for _ in range(CARD_BUCKETS)]
    for i in sorted(used):
        b=books[i]
        shard=cards[int(b[0])%CARD_BUCKETS]
        shard["b"][str(b[0])]=b
        shard["a"][str(b[3])]=aa[b[3]]
    for i,data in enumerate(cards):dump(f"data/simcards/{i:03d}.json",data)
    print(json.dumps({"similarity_items":len(queries),"matched":stats["matched"],"fallback":stats["fallback"],
                      "seconds":round(time.time()-start,2)}),flush=True)

if __name__=="__main__":
    import sys
    sys.path[:0]=["/workspace/baihe/jjwxc-gl","/workspace/baihe/jjwxc-gl/scripts","/workspace/baihe/scripts"]
    import build as B
    root="/workspace/baihe/jjwxc-gl"
    m=load(root+"/data/manifest.json")
    books=[b for c in m["chunks"] for b in load(root+"/"+c)]
    aa=load(root+"/data/authors.json");tags=load(root+"/data/tags.json")
    def test_dump(path,obj):
        p="/tmp/s52-test/"+path
        os.makedirs(os.path.dirname(p),exist_ok=True)
        with open(p,"w") as f:json.dump(obj,f,ensure_ascii=False,separators=(",",":"))
    build("/workspace/baihe",books,aa,[],tags,m["shelves"],B.genres,test_dump)
