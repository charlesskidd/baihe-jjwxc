import os, json, random

def generate_home(site, dump):
 def read(path):
  with open(os.path.join(site,path),encoding="utf-8") as f:return json.load(f)
 m=read("data/manifest.json")
 books=[]
 for c in m["chunks"]:
  for b in read(c):
   n=b[22] if len(b)>22 else None
   pages=(float(n) or 0) if n is not None else (max(1,round(b[4]/3000)) if b[4] else 0)
   if pages>=50:books.append(b)
 authors=read("data/authors.json")
 tags=read("data/tags.json")
 random.Random(20270102).shuffle(books)
 size=120
 counts=[]
 for start in range(0,len(books),size):
  chunk=books[start:start+size]
  d={"books":chunk,
     "authors":{str(b[3]):authors[b[3]] for b in chunk if b[3] is not None and 0<=b[3]<len(authors)},
     "tags":{str(k):tags[k] for b in chunk for k in b[7] if 0<=k<len(tags)}}
  dump("data/home/%03d.json"%len(counts),d)
  counts.append(len(chunk))
 return counts

if __name__=="__main__":
 site=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
 def dump(path,obj):
  p=os.path.join(site,path)
  os.makedirs(os.path.dirname(p),exist_ok=True)
  with open(p,"w",encoding="utf-8") as f:json.dump(obj,f,ensure_ascii=False,separators=(",",":"))
 generate_home(site,dump)
