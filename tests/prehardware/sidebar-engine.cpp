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
#include <SDL.h>
#include <cstdlib>
#include <thread>
#include <chrono>

void Lab_Sidebar_Tick() {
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
