// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "savefile.h"
#include <vector>
#include <cstring>

struct SidebarMovieState {
    char Filename[32]{};
    int Frame=0;
    int Volume=255;
};
namespace MovieResumeFields {
constexpr int Base=0x5651, MaxMovies=32;
static_assert(Base+2+MaxMovies*3<65536,"save listing IDs are 16-bit");
inline bool Valid(SidebarMovieState const& state) {
    auto len=std::strlen(state.Filename);
    if (len<5 || len>31 || state.Frame<0 || state.Frame>65535 || state.Volume<0 || state.Volume>255) return false;
    for (char c:state.Filename) {
        if (!c) break;
        if (!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='.'))return false;
    }
    char const* ext=state.Filename+len-4;
    return ext[0]=='.'&&(ext[1]=='v'||ext[1]=='V')&&(ext[2]=='q'||ext[2]=='Q')&&(ext[3]=='a'||ext[3]=='A');
}
inline void Write(SaveFileClass& file,std::vector<SidebarMovieState> const& states) {
    file.Set_Int(Base,1); file.Set_Int(Base+1,(int)states.size());
    for (unsigned i=0;i<states.size();++i) {
        int id=Base+2+3*i;
        file.Set_String(id,states[i].Filename);file.Set_Int(id+1,states[i].Frame);file.Set_Int(id+2,states[i].Volume);
    }
}
inline bool Read(SaveFileClass const& file,std::vector<SidebarMovieState>& states) {
    states.clear();int version=0,count=0;
    if (!file.Get_Int(Base,&version)) return true; // Existing saves have no movie fields.
    if (version!=1 || !file.Get_Int(Base+1,&count) || count<0 || count>MaxMovies)return false;
    for(int i=0;i<count;++i) {
        SidebarMovieState state;int id=Base+2+3*i;
        if (!file.Get_String(id,state.Filename,sizeof(state.Filename))||!file.Get_Int(id+1,&state.Frame)||!file.Get_Int(id+2,&state.Volume)||!Valid(state)) {states.clear();return false;}
        states.push_back(state);
    }
    return true;
}
}
