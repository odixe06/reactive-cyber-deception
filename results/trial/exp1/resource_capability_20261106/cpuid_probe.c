#include <cpuid.h>
#include <stdio.h>
int main(void) {
    unsigned a,b,c,d;
    unsigned max=__get_cpuid_max(0,0);
    printf("{\"max_basic_leaf\":%u",max);
    __cpuid_count(7,0,a,b,c,d);
    printf(",\"rdt_monitoring\":%s,\"rdt_allocation\":%s",b&(1u<<12)?"true":"false",b&(1u<<15)?"true":"false");
    for (unsigned leaf=15;leaf<=16;leaf++) {
        __cpuid_count(leaf,0,a,b,c,d);
        printf(",\"leaf_%x_0\":{\"eax\":%u,\"ebx\":%u,\"ecx\":%u,\"edx\":%u}",leaf,a,b,c,d);
    }
    puts("}");
    return 0;
}
