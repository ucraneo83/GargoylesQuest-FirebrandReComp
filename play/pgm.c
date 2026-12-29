#include <dlfcn.h>
int main(int c,char**v){void*h=dlopen(v[1],2); int(*m)(int,char**)=(int(*)(int,char**))dlsym(h,"main"); return m(c-1,v+1);}
