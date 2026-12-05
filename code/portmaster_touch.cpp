// SPDX-License-Identifier: GPL-3.0-or-later
#include "always.h"
#include "portmaster_touch.h"
#include "portmaster_input.h"
#include "portmaster_presentation.h"
#include "android_controls.h"
#include "android_shortcuts.h"
#include "android_options.h"
#include "_keyboar.h"
#include "_map.h"
#include "_rect.h"
#include "_tactica.h"
#include "tactical.h"
#include "init.h"
#include "globals.h"
#include "keyboard.h"
#include "scenario.h"
#include "special.hh"
#include "movies.h"
#include "queue.h"
#include "command.h"
#include "video.h"
#include <map>
#include <cmath>
namespace {
struct Finger { Point2D Frame, Game, Start; };
std::map<SDL_FingerID,Finger> Fingers;
Point2D Start,Last,LastTap,Pending;
Uint64 Down=0,LastTapTime=0,PendingUntil=0;
bool Drag=false,Selecting=false,Double=false,Multi=false,RightTap=false,Pressed=false,Blocked=false;
bool TouchPointer=false;
double Pinch=0,StartZoom=1;
void Button(Point2D p,bool down,bool right=false){
    Keyboard->Set_Mouse_Position(p.X,p.Y);auto key=right?KN_RMOUSE:KN_LMOUSE;
    Keyboard->Put_Mouse_Message(key,p.X,p.Y,!down);
    Map.Message_Handler(nullptr,right?(down?WM_RBUTTONDOWN:WM_RBUTTONUP):(down?WM_LBUTTONDOWN:WM_LBUTTONUP),0,MAKELPARAM(p.X,p.Y));
}
void Click(Point2D p,bool right=false){Button(p,true,right);Button(p,false,right);}
void Flush(){if(PendingUntil){PendingUntil=0;Click(Pending);}}
bool Field(Point2D p){return ScenarioActive&&!AndroidMenuActive.load()&&PortMaster_Presentation_Is_Game()&&TacticalRect.Is_Point_Within(p);}
int Distance(Point2D a,Point2D b){auto d=a-b;return d.X*d.X+d.Y*d.Y;}
}
void PortMaster_Cancel_Touch(){
    if(Pressed&&Keyboard)Button(Last,false);Pressed=false;
    if(Selecting)Map.Abort_Drag_Select();Selecting=false;Fingers.clear();PendingUntil=0;Multi=false;Blocked=false;
    touch_shortcuts::panel.touch(touch_shortcuts::Phase::Cancel,0,0,0);
}
void PortMaster_Service_Touch(){if(PendingUntil&&SDL_GetTicks64()>=PendingUntil)Flush();
    for(auto const& command:touch_shortcuts::panel.take())if(ScenarioActive&&!AndroidMenuActive.load())Execute_Command(command.c_str());
}
bool PortMaster_Touch_Left_Down(){return Pressed;}
bool PortMaster_Touch_Pointer_Active(){return TouchPointer;}
bool PortMaster_Touch_Held(){return !Fingers.empty();}
void PortMaster_Use_Mouse_Pointer(){TouchPointer=false;}
void PortMaster_Handle_Touch(SDL_TouchFingerEvent const& e,unsigned type){
    if(!Keyboard)return;
    TouchPointer=true;
    auto* window=SDL_GetKeyboardFocus();if(!window)window=SDL_GetMouseFocus();if(!window&&e.windowID)window=SDL_GetWindowFromID(e.windowID);if(!window)return;
    int w,h;SDL_GetWindowSize(window,&w,&h);int x,y;
    if(!PortMaster_Map_Window_To_Frame(e.x*w,e.y*h,x,y)){if(type==SDL_FINGERUP)PortMaster_Cancel_Touch();return;}
    Point2D frame(x,y),game=PortMaster_Pointer_From_Frame(frame);auto now=SDL_GetTicks64();
    if(type==SDL_FINGERDOWN){
        if(Fingers.size()>=2){RightTap=false;return;}
        Fingers[e.fingerId]={frame,game,frame};
        if(Fingers.size()==1){
            Start=Last=game;Down=now;Drag=Selecting=false;Blocked=false;
            int chatX;if(Android_Match_Chat_Button(chatX)&&frame.Y<16&&frame.X>=chatX&&frame.X<chatX+64){SpecialDialog=SDLG_CHAT;Blocked=true;return;}
            if(ScenarioActive&&!AndroidMenuActive.load()&&Scen&&Scen->IsInputLocked){Blocked=true;if(frame.Y<16)Queue_Options();return;}
            if(touch_shortcuts::panel.touch(touch_shortcuts::Phase::Down,x,y,now*1000000)){Blocked=true;return;}
            Double=LastTapTime&&now-LastTapTime<=Uint64(AndroidControls.DoubleTapMilliseconds.load())&&Distance(game,LastTap)<24*24;
            if(!Double)Flush();
            bool sidebar=ScenarioActive&&!AndroidMenuActive.load()&&SidebarRect.Is_Point_Within(frame);
            if(!Field(frame)&&!sidebar){Button(game,true);Pressed=true;}
        }else{
            if(Pressed){Button(Last,false);Pressed=false;}Map.Abort_Drag_Select();Selecting=false;PendingUntil=0;Multi=true;
            RightTap=!Drag&&now-Down<=250;auto i=Fingers.begin();auto first=i++->second.Frame;auto second=i->second.Frame;
            Pinch=std::sqrt(double(Distance(first,second)));StartZoom=PortMaster_Get_Zoom();
            touch_shortcuts::panel.touch(touch_shortcuts::Phase::Extra,x,y,now*1000000);
        }return;
    }
    auto finger=Fingers.find(e.fingerId);if(finger==Fingers.end())return;
    finger->second.Frame=frame;finger->second.Game=game;
    if(Blocked){touch_shortcuts::panel.touch(type==SDL_FINGERUP?touch_shortcuts::Phase::Up:touch_shortcuts::Phase::Move,x,y,now*1000000);if(type==SDL_FINGERUP){Fingers.erase(finger);Blocked=false;}return;}
    if(Multi){
        if(now-Down>250)RightTap=false;
        if(Distance(frame,finger->second.Start)>12*12)RightTap=false;
        if(type==SDL_FINGERMOTION&&Fingers.size()==2&&!RightTap&&Pinch>1){auto i=Fingers.begin();auto first=i++->second.Frame;auto second=i->second.Frame;PortMaster_Set_Zoom(StartZoom*std::sqrt(double(Distance(first,second)))/Pinch);}
        if(type==SDL_FINGERUP){Fingers.erase(finger);if(Fingers.empty()){if(RightTap&&now-Down<=250)Click(Start,true);Multi=false;LastTapTime=0;}}
        return;
    }
    Keyboard->Set_Mouse_Position(game.X,game.Y);
    if(type==SDL_FINGERMOTION){
        if(!Pressed&&!Drag&&!Selecting&&Distance(game,Start)>12*12){
            bool pan=AndroidControls.SwapDragGestures.load()!=Double;
            if(Field(frame)&&pan){Drag=true;PendingUntil=0;}
            else{Selecting=true;Button(Start,true);Pressed=true;PendingUntil=0;}
        }
        if(Drag){auto d=game-Last;int speed=AndroidControls.PanSpeed.load();int dx=std::abs(d.X)*speed/8,dy=std::abs(d.Y)*speed/8;if(dx)Map.Scroll_Map(d.X>0?FACING_W:FACING_E,dx,true);if(dy)Map.Scroll_Map(d.Y>0?FACING_N:FACING_S,dy,true);}
        else if(Pressed)Map.Message_Handler(nullptr,WM_MOUSEMOVE,0,MAKELPARAM(game.X,game.Y));
        Last=game;return;
    }
    if(type==SDL_FINGERUP){
        Fingers.erase(finger);
        if(Pressed){Button(game,false);Pressed=false;if(Selecting)Map.Abort_Drag_Select();}
        else if(!Drag){
            if(now-Down>=500&&SidebarRect.Is_Point_Within(frame)){Click(Start,true);LastTapTime=0;}
            else if(now-Down>=500&&Field(frame)){auto cell=TacticalMap->Pixel_To_Cell(game);if(Map.In_Radar(cell))Map.Active_Click(nullptr,cell,ACTION_PATROL_WAYPOINT);LastTapTime=0;}
            else if(Double&&Field(frame)){Flush();Execute_Command("SelectType");LastTapTime=0;}
            else if(Field(frame)){Pending=game;PendingUntil=now+AndroidControls.DoubleTapMilliseconds.load();LastTap=game;LastTapTime=now;}
            else Click(game);
        }
        Drag=Selecting=false;
    }
}
