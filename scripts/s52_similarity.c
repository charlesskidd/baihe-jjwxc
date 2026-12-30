
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

void rank_sim(int nq, int nd, int k,
 const int32_t *qp, const int32_t *qt, const float *qw,
 const int32_t *tp, const int32_t *td, const float *tw,
 const int32_t *ep, const int32_t *ed,
 const float *pop, const int32_t *popular,
 const int32_t *dup, int32_t *out) {
 #pragma omp parallel for schedule(dynamic,16)
 for(int q=0;q<nq;q++) {
   float *scores=(float*)calloc(nd,sizeof(float));
   int32_t *seen=(int32_t*)malloc(sizeof(int32_t)*nd);
   int ns=0;
   for(int j=qp[q];j<qp[q+1];j++) {
     int t=qt[j];
     for(int p=tp[t];p<tp[t+1];p++) {
       int d=td[p];
       if(scores[d]==0) seen[ns++]=d;
       scores[d]+=qw[j]*tw[p];
     }
   }
   for(int j=ep[q];j<ep[q+1];j++) scores[ed[j]]=-1.0f;
   int32_t *o=out+(size_t)q*k;
   float *best=(float*)malloc(sizeof(float)*k);
   int count=0;
   for(int j=0;j<ns;j++) {
     int d=seen[j];
     if(scores[d]<=0 || dup[d]) continue;
     float s=scores[d]+pop[d];
     if(count<k || s>best[count-1]) {
       int pos=count<k?count++:k-1;
       while(pos>0 && s>best[pos-1]) {
         best[pos]=best[pos-1];o[pos]=o[pos-1];pos--;
       }
       best[pos]=s;o[pos]=d;
     }
   }
   for(int j=0;j<nd && count<k;j++) {
     int d=popular[j],found=0;
     if(scores[d]!=0 || dup[d]) continue;
     // Entries with similarity were already ranked; excluded ones are negative.
     for(int z=0;z<count;z++) if(o[z]==d) found=1;
     if(!found)o[count++]=d;
   }
   while(count<k)o[count++]=-1;
   free(best);free(seen);free(scores);
 }
}
