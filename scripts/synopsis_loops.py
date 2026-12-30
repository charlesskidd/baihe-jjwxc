import re

def loops(text, minimum=8):
 text=str(text or '')
 toks=list(re.finditer(r'\w+',text))
 words=[m.group().lower() for m in toks]
 found=[]
 covered=-1
 for j in range(len(words)):
  best=None
  for n in range(1,9):
   if j+2*n>len(words):break
   seq=words[j:j+n]
   if words[j+n:j+2*n]!=seq:continue
   k=2
   while words[j+k*n:j+(k+1)*n]==seq:k+=1
   total=k*n
   if total>=minimum and (k>=4 or (n>=3 and k>=3)):
    if best is None or total>best[1]-best[0]:
     best=(j,j+total,k,' '.join(seq))
  if best and best[1]-1>covered:
   # include trailing partial repetitions
   a,b,k,seq=best
   n=len(seq.split())
   while b<len(words) and words[b]==words[a+(b-a)%n]:
    b+=1
   found.append({'start':toks[a].start(),'end':toks[b-1].end(),'words':b-a,'phrase':seq})
   covered=b-1
 # merge overlapping
 return found

ZH=re.compile(r'[\u3400-\u9fff\uf900-\ufaff]')
def source_loop(z):
 # Source text itself may contain repeated slogans; do not suppress all cases.
 return bool(re.search(r'(.{1,30}?)(?:[\s，,。！？!?、~～….\-]*)(?:\1(?:[\s，,。！？!?、~～….\-]*)){5,}',str(z or ''),re.S))
