// SPDX-License-Identifier: GPL-3.0-or-later
#include "movie_resume.h"
#include <cstdio>
#include <cstdlib>
void Check(bool value) {if(!value){std::puts("FAIL movie save metadata");std::exit(1);}}
int main() {
    SaveFileClass old;std::vector<SidebarMovieState> states;
    Check(MovieResumeFields::Read(old,states)&&states.empty());
    SidebarMovieState s;std::strcpy(s.Filename,"GDI01_SB.VQA");s.Frame=47;s.Volume=255;
    SaveFileClass file;MovieResumeFields::Write(file,{s,s});
    file.Content={1,2,3,4};Check(file.Write("movie-fields.sav")==SaveFileClass::RESULT_OK);
    SaveFileClass disk;Check(disk.Read("movie-fields.sav")==SaveFileClass::RESULT_OK);
    Check(MovieResumeFields::Read(disk,states)&&states.size()==2&&states[0].Frame==47);
    Check(disk.Content==file.Content);
    disk.Set_Int(MovieResumeFields::Base+1,1000000);Check(!MovieResumeFields::Read(disk,states));
    MovieResumeFields::Write(disk,{s});disk.Set_String(MovieResumeFields::Base+2,"../secret.vqa");Check(!MovieResumeFields::Read(disk,states));
    MovieResumeFields::Write(disk,{s});disk.Set_Int(MovieResumeFields::Base+3,-1);Check(!MovieResumeFields::Read(disk,states));
    MovieResumeFields::Write(disk,{});Check(MovieResumeFields::Read(disk,states)&&states.empty());
    std::remove("movie-fields.sav");std::puts("PASS movie save optional fields: legacy absence, persistent queue/frame/volume, unchanged world content, invalid input refusal");
}
