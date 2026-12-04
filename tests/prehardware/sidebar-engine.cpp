// SPDX-License-Identifier: GPL-3.0-or-later
// Opt-in engine integration probe. Inactive unless the lab sets its variable.
#include "always.h"
#include "_map.h"
#include "_surface.h"
#include "movies.h"
#include "dsurface.h"
#include "dbgprint.h"
#include "vqa.h"
#include "surface.h"
#include "saveload.h"
#include "scenario.h"
#include <SDL.h>
#include <cstdlib>
#include <thread>
#include <chrono>
#include <cstring>

static void Lab_Save_Movie_Tick(char const* phase) {
    static unsigned tick=0,stage=0,saved=0,maximum=0;
    static bool advanced=false; ++tick;
    static bool captured=false;
    auto capture=[](char const* name) {
        if(!IngameVQ.Count())return false;
        auto* surface=IngameVQ[0]->IngameFrame.get();auto* pixels=surface->Lock();
        unsigned nonzero=0;
        for(int y=0;y<surface->Get_Height();++y) {
            auto* row=(unsigned short*)((unsigned char*)pixels+y*surface->Stride());
            for(int x=0;x<surface->Get_Width();++x)nonzero+=row[x]!=0;
        }
        auto* image=SDL_CreateRGBSurfaceWithFormatFrom(pixels,surface->Get_Width(),surface->Get_Height(),16,surface->Stride(),SDL_PIXELFORMAT_RGB565);
        if(image){SDL_SaveBMP(image,name);SDL_FreeSurface(image);}surface->Unlock();
        return nonzero>(unsigned)(surface->Get_Width()*surface->Get_Height()/4);
    };
    if (stage==0 && tick>3) {
        if (!std::strcmp(phase,"save")) {
            auto* movie=Movie_Create("GDI01_SB.VQA",SidebarSurface,Rect(),Rect(),255,false);
            if (!movie)std::exit(94);Movie_Queue_Ingame(movie);Map.Queue_Next_Movie();stage=1;
        } else {
            if (!Load_Game(!std::strcmp(phase,"legacy")?"LAB_LEGACY.SAV":"LAB_SIDEBAR_RESUME.SAV"))std::exit(95);
            if (!std::strcmp(phase,"legacy")) {
                DebugString("LAB_MOVIE_LEGACY_PASS old save loaded without movie fields\n");stage=9;
                SDL_Event event{};event.type=SDL_QUIT;SDL_PushEvent(&event);return;
            }
            if(IngameVQ.Count()!=1)std::exit(96);
            saved=IngameVQ[0]->VQA->Get_Current_Frame();if(saved<35)std::exit(97);
            capture("movie-restored-before-first-frame.bmp");
            DebugString("LAB_MOVIE_RESTORED frame=%u in a fresh process\n",saved);stage=2;
        }
    }
    if (stage==1 && IngameVQ.Count() && IngameVQ[0]->VQA->Get_Current_Frame()>=35) {
        saved=IngameVQ[0]->VQA->Get_Current_Frame();Pause_Scenario();
        capture("movie-at-save.bmp");
        if(!Save_Game("LAB_SIDEBAR_RESUME.SAV","Minimap resume regression"))std::exit(98);
        Resume_Scenario();DebugString("LAB_MOVIE_SAVED frame=%u\n",saved);stage=9;
        SDL_Event event{};event.type=SDL_QUIT;SDL_PushEvent(&event);
    }
    if(stage==2) {
        if(!captured && IngameVQ.Count() && IngameVQ[0]->HasIngameFrame) {
            if(!capture("movie-after-load.bmp")){DebugString("LAB_MOVIE_FAIL missing delta-frame image history\n");std::exit(99);}
            DebugString("LAB_MOVIE_IMAGE_PASS restored picture is populated\n");captured=true;
        }
        if(IngameVQ.Count()) {maximum=std::max(maximum,(unsigned)IngameVQ[0]->VQA->Get_Current_Frame());advanced=maximum>saved+5;}
        else if(advanced && maximum>=110 && !Map.Is_Playing_Movie()) {
            DebugString("LAB_MOVIE_RESUME_PASS saved=%u reached=%u; radar restored\n",saved,maximum);stage=9;
            SDL_Event event{};event.type=SDL_QUIT;SDL_PushEvent(&event);
        }
    }
}

void Lab_Sidebar_Tick() {
    if (auto* phase=std::getenv("OPENTS_LAB_MOVIE_SAVE")) {Lab_Save_Movie_Tick(phase);return;}
    if (!std::getenv("OPENTS_LAB_SIDEBAR")) return;
    static unsigned tick=0, queued=0;
    static bool observed=false, passed=false;
    static unsigned stalled=0;
    static unsigned maxframe=0, changes=0, hash=0;
    static unsigned captureAt=0;
    ++tick;
    if (passed) {
        if (tick==captureAt) {
            auto* pixels=SidebarSurface->Lock();
            auto* capture=SDL_CreateRGBSurfaceWithFormatFrom(pixels,SidebarSurface->Get_Width(),SidebarSurface->Get_Height(),16,SidebarSurface->Stride(),SDL_PIXELFORMAT_RGB565);
            if (capture) { SDL_SaveBMP(capture,"sidebar-restored.bmp"); SDL_FreeSurface(capture); }
            SidebarSurface->Unlock();
            DebugString("LAB_SIDEBAR_RESTORED_CAPTURE after subsequent normal renders\n");
        }
        return;
    }
    if (queued && IngameVQ.Count()) observed=true;
    if (queued && IngameVQ.Count() && IngameVQ[0]->HasIngameFrame) {
        auto* movie=IngameVQ[0];
        maxframe=std::max(maxframe,(unsigned)movie->VQA->Get_Current_Frame());
        auto* surface=movie->IngameFrame.get();
        auto* pixels=static_cast<unsigned char*>(surface->Lock());
        unsigned next=2166136261u;
        for (int i=0; i<surface->Stride()*surface->Get_Height();i++) next=(next^pixels[i])*16777619u;
        if (next!=hash) {
            hash=next; ++changes;
            if (changes==5) {
                auto* capture=SDL_CreateRGBSurfaceWithFormatFrom(pixels,surface->Get_Width(),surface->Get_Height(),16,surface->Stride(),SDL_PIXELFORMAT_RGB565);
                if (capture) { SDL_SaveBMP(capture,queued==1 ? "sidebar-first.bmp":"sidebar-second.bmp"); SDL_FreeSurface(capture); }
            }
        }
        surface->Unlock();
    }
    if (std::getenv("OPENTS_LAB_SIDEBAR_STALL") && stalled<queued && IngameVQ.Count() && IngameVQ[0]->HasIngameFrame) {
        stalled=queued;
        DebugString("LAB_SIDEBAR simulate a 2-second late game frame while audio keeps running\n");
        std::this_thread::sleep_for(std::chrono::seconds(2));
    }
    if ((queued==0 && tick>3) || (queued==1 && observed && !IngameVQ.Count() && !Map.Is_Playing_Movie())) {
        if (queued && (maxframe<110 || changes<5)) {
            DebugString("LAB_SIDEBAR_FAIL incomplete movie: maxframe=%u pixel_changes=%u\n",maxframe,changes);std::exit(92);
        }
        if (queued) DebugString("LAB_SIDEBAR completed first clip: frame=%u pixel_changes=%u\n",maxframe,changes);
        auto* movie=Movie_Create("GDI01_SB.VQA",SidebarSurface,Rect(),Rect(),255,false);
        if (!movie) { DebugString("LAB_SIDEBAR_FAIL cannot open mission clip\n"); std::exit(91); }
        Movie_Queue_Ingame(movie);
        Map.Queue_Next_Movie();
        ++queued; observed=false; maxframe=changes=hash=0;
        DebugString("LAB_SIDEBAR queued actual mission clip %u\n",queued);
    }
    if (queued==2 && observed && !IngameVQ.Count() && !Map.Is_Playing_Movie()) {
        if (maxframe<110 || changes<5) { DebugString("LAB_SIDEBAR_FAIL incomplete second movie\n");std::exit(93); }
        DebugString("LAB_SIDEBAR completed second clip: frame=%u pixel_changes=%u\n",maxframe,changes);
        DebugString("LAB_SIDEBAR_PASS two actual clips completed; queue empty; radar movie state cleared\n");
        passed=true; captureAt=tick+3;
    }
}
