// SPDX-License-Identifier: GPL-3.0-or-later
#include "always.h"
#include "portmaster_touch.h"
#include "portmaster_input.h"
#include "android_controls.h"
#include "_map.h"
#include "_tactica.h"
#include "tactical.h"
#include "video.h"
#include "globals.h"
#include "misc.h"
#include "dbgprint.h"
#include <SDL.h>
#include <cstdlib>
void Lab_Touch_Tick(){
    if(!std::getenv("OPENTS_LAB_TOUCH"))return;
    static int tick=0;static Point2D before;++tick;
    auto event=[](unsigned type,SDL_FingerID id,int x,int y){SDL_Event e{};e.type=type;e.tfinger.type=type;e.tfinger.touchId=1;e.tfinger.fingerId=id;e.tfinger.x=float(x)/VideoModeWidth;e.tfinger.y=float(y)/VideoModeHeight;e.tfinger.windowID=1;SDL_PushEvent(&e);};
    if(tick==5){AndroidControls.SwapDragGestures=true;PortMaster_Set_Zoom(1);event(SDL_FINGERDOWN,11,250,240);event(SDL_FINGERDOWN,22,450,240);}
    if(tick==6)event(SDL_FINGERMOTION,22,560,240);
    if(tick==8){if(PortMaster_Get_Zoom()<1.2){DebugString("LAB_TOUCH_FAIL pinch\n");std::exit(91);}DebugString("LAB_TOUCH_PINCH_PASS\n");event(SDL_FINGERUP,22,560,240);event(SDL_FINGERUP,11,250,240);}
    if(tick==10){PortMaster_Set_Zoom(1);Point2D min,max;TacticalMap->Tactical_Position_Limits(min,max);TacticalMap->Set_Tactical_Position(Point2D((min.X+max.X)/2,(min.Y+max.Y)/2));before=TacticalMap->Get_Tactical_Position();event(SDL_FINGERDOWN,11,300,240);}
    if(tick==11)event(SDL_FINGERMOTION,11,360,270);
    if(tick==14){if(TacticalMap->Get_Tactical_Position()==before){DebugString("LAB_TOUCH_FAIL pan\n");std::exit(92);}DebugString("LAB_TOUCH_PAN_PASS\n");event(SDL_FINGERUP,11,360,270);}
    if(tick==16){event(SDL_FINGERDOWN,11,300,240);event(SDL_FINGERUP,11,300,240);event(SDL_FINGERDOWN,11,300,240);}
    if(tick==18)event(SDL_FINGERMOTION,11,370,300);
    if(tick==20){if(!PortMaster_Touch_Left_Down()){DebugString("LAB_TOUCH_FAIL selection\n");std::exit(93);}DebugString("LAB_TOUCH_SELECTION_PASS\n");event(SDL_FINGERUP,11,370,300);}
    if(tick==23){if(PortMaster_Touch_Left_Down()){DebugString("LAB_TOUCH_FAIL release\n");std::exit(94);}DebugString("LAB_TOUCH_PASS SDL finger routing, pinch, pan, second-tap box and released input\n");SDL_Event e{};e.type=SDL_QUIT;SDL_PushEvent(&e);}
}
