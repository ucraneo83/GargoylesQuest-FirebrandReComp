#include "core/gb.cpp"
#include <cstdio>
#include <map>
int main(int c,char**v){ FILE*f=fopen(v[1],"rb"); std::vector<u8> r(262144); fread(r.data(),1,262144,f); fclose(f); GB*g=gb_new(r.data(),r.size()); g_skip=1; f=fopen(v[2],"rb"); fread(&g->s,1,sizeof(St),f); fclose(f);
 long st=0,ht=0,cy0=g->s.cyc,hc=0; std::map<u32,long> pc; for(int i=0;i<3000;i++){ g->s.joy=i%40<20?1:17; g->s.fdone=false; while(!g->s.fdone){ u64 a=g->s.cyc; bool h=g->s.halt;  g->step(); st++; if(h){ht++;hc+=g->s.cyc-a;} } }
 printf("frames 3000 steps/frame %ld halt steps %ld halt share of cycles %.2f\n",st/300,ht/300,(double)hc/(g->s.cyc-cy0)); std::vector<std::pair<long,u32>> z; for(auto&p:pc)z.push_back({-p.second,p.first}); std::sort(z.begin(),z.end()); for(int i=0;i<16&&i<(int)z.size();i++)printf("%x0:%ld ",z[i].second,-z[i].first/300); puts(""); }
