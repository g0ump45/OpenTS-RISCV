from pathlib import Path
r=Path(__file__).resolve().parents[1]
def rw(name,fn):
    p=r/name;p.write_text(fn(p.read_text(encoding='utf-8')),encoding='utf-8',newline='\n')
def input(s):
    s=s.replace('#include "android_controls.h"','#include "android_controls.h"\n#include "android_shortcuts.h"\n#include "portmaster_touch.h"')
    start=s.index('\t\tcase SDL_FINGERDOWN:');end=s.index('\t\tcase SDL_WINDOWEVENT:',start)
    s=s[:start]+'''        case SDL_FINGERDOWN:
        case SDL_FINGERMOTION:
        case SDL_FINGERUP:
            PortMaster_Handle_Touch(event.tfinger,event.type);
            break;
'''+s[end:]
    s=s.replace('event.motion.which != SDL_TOUCH_MOUSEID || ActiveFinger < 0','event.motion.which != SDL_TOUCH_MOUSEID')
    s=s.replace('event.button.which != SDL_TOUCH_MOUSEID || ActiveFinger < 0','event.button.which != SDL_TOUCH_MOUSEID')
    s=s.replace('void PortMaster_Poll_Input()\n{','void PortMaster_Poll_Input()\n{\n    PortMaster_Service_Touch();')
    s=s.replace('if (event.window.event == SDL_WINDOWEVENT_FOCUS_LOST) {','if (event.window.event == SDL_WINDOWEVENT_FOCUS_LOST) {\n                PortMaster_Cancel_Touch();')
    s=s.replace('if (pressed == held || !Keyboard) {','''if(Keyboard && key==KN_LMOUSE && !AndroidMenuActive.load()) {
        auto p=PortMaster_Pointer_To_Frame(Keyboard->Get_Mouse_Position());
        if(touch_shortcuts::panel.touch(pressed?touch_shortcuts::Phase::Down:touch_shortcuts::Phase::Up,p.X,p.Y,SDL_GetTicks64()*1000000))return;
    }
    if (pressed == held || !Keyboard) {''',1)
    return s
rw('code/portmaster_input.cpp',input)
def zoom(s):
    s=s.replace('#include "always.h"','#include "always.h"\n#include "portmaster_touch.h"',1)
    s=s.replace('int ZoomLevel = 0;','double ZoomLevel = 1.0;').replace('ZoomLevel == 0','ZoomLevel == 1.0')
    s=s.replace('TacticalRect.Width * 2 / (2 + ZoomLevel)','int(TacticalRect.Width / ZoomLevel)').replace('TacticalRect.Height * 2 / (2 + ZoomLevel)','int(TacticalRect.Height / ZoomLevel)')
    s=s.replace('ZoomLevel = std::clamp(ZoomLevel + step, 0, 2);','ZoomLevel = std::clamp(ZoomLevel + step*0.5, 1.0, 3.0);')
    s=s.replace('100 + 50 * ZoomLevel','int(ZoomLevel*100)')
    s += '''\ndouble PortMaster_Get_Zoom(){return ZoomLevel;}
void PortMaster_Set_Zoom(double value){if(!std::isfinite(value))return;ZoomLevel=std::clamp(value,1.0,3.0);Map.Flag_To_Redraw(GS_REDRAW_ALL);Video_Mark_Dirty();}
'''
    s=s.replace('#include "portmaster_touch.h"','#include "portmaster_touch.h"\n#include <cmath>')
    return s
rw('code/portmaster_video.cpp',zoom)
def screen(s):
    # Only enable shared overlay rendering, not the Android display backend.
    s=s.replace('#ifdef __ANDROID__\n#include "android_video.h"','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)\n#include "android_video.h"',1)
    s=s.replace('#ifdef __ANDROID__\n#include "android_options.h"','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)\n#include "android_options.h"')
    s=s.replace('#ifdef __ANDROID__\nnamespace {','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)\nnamespace {',1)
    s=s.replace('#ifdef __ANDROID__\n\tif (surface == CompositeSurface','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)\n\tif (surface == CompositeSurface',1)
    return s
rw('code/gscreen.cpp',screen)
rw('code/android_video.h',lambda s:s+'''\n#ifdef OPENTS_PORTMASTER
#include "portmaster_touch.h"
inline double Android_Video_Get_Zoom(){return PortMaster_Get_Zoom();}
inline void Android_Video_Zoom_Battlefield(Surface*){} // Native presenter performs the zoom.
#endif
''')
rw('code/tactical.cpp',lambda s:s.replace('#ifdef __ANDROID__\n#include "android_video.h"','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)\n#include "android_video.h"').replace('#ifdef __ANDROID__\n\tif (ScenarioActive)','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)\n\tif (ScenarioActive)'))
rw('code/conquer.cpp',lambda s:s.replace('#ifdef __ANDROID__','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)'))
rw('code/special.hh',lambda s:s.replace('#ifdef __ANDROID__','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)'))
rw('code/queue.cpp',lambda s:s.replace('#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)\n        __android_log_print','#ifdef __ANDROID__\n        __android_log_print'))
rw('code/portmaster_touch.cpp',lambda s:s.replace('#include "queue.h"','#include "queue.h"\n#include "command.h"'))
print('Touch gestures, shared overlay and zoom bounds wired')
