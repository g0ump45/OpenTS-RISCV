#include "rawfile.h"
#include <cstdio>
#include <cstring>
#include <sys/stat.h>
#include <unistd.h>
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
int main()
{
    assert(mkdir("MixedCASE",0700)==0);
    for(char const *name : {"MixedCASE/multi.mix","MixedCASE/MiXeD.Asset"}) {
        FILE *f=std::fopen(name,"wb"); assert(f);
        assert(std::fwrite("map-data",1,8,f)==8); assert(std::fclose(f)==0);
    }
    for(char const *name : {"MixedCASE/MULTI.MIX","MixedCASE/mixed.asset","MixedCASE/MiXeD.Asset"}) {
        RawFileClass file(name); assert(file.Is_Available()); assert(file.Open(FileClass::READ));
        char data[8]; assert(file.Read(data,8)==8 && std::memcmp(data,"map-data",8)==0);
        file.Close();
    }
    RawFileClass missing("MixedCASE/NO_SUCH_FILE.MIX"); assert(!missing.Is_Available());
    assert(std::remove("MixedCASE/multi.mix")==0);
    assert(std::remove("MixedCASE/MiXeD.Asset")==0);
    assert(rmdir("MixedCASE")==0);
    std::puts("PASS asset filename lookup preserves mixed-case Linux parent directories");
    return 0;
}
