from pathlib import Path
r=Path(__file__).resolve().parents[1];a=r.parent.parent/'OpenTS-A'
def read(p):return p.read_text(encoding='utf-8')
def write(p,s):p.write_text(s,encoding='utf-8',newline='\n')
p=r/'code/android_options.cpp';s=read(p)
s=s.replace('namespace {','extern char const* Android_Fetch_String(int);\nextern char const* Android_Menu_String(char const*);\n\nnamespace {',1)
s=s.replace('return PortMaster_Compose_Text(title, roomCode ? 96 : 72, interrupted);','''std::string text;bool lower=false;bool submit=false;
    for(;;) {
        std::string keys=lower?"abcdefghijklmnopqrstuvwxyz0123456789":"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
        std::vector<Choice> choices;
        for(int i=0;i<int(keys.size());++i)choices.push_back({200+i,std::string(1,keys[i]),110+(i%9)*47,140+(i/9)*40,42});
        choices.insert(choices.end(),{{1,"Space",110,310,100},{2,"Delete",215,310,100},{3,lower?"ABC":"abc",320,310,100},{4,"Paste",425,310,100},
            {5,roomCode?"Join":"Send",150,370,150,!text.empty()},{6,"Cancel",340,370,150}});
        bool stop=false;
        auto poll=[&] {
            if(interrupted&&interrupted()){stop=true;return true;}
            auto key=Keyboard->Check();
            if(key && !(key&(KN_BUTTON|KN_RLSE_BIT)) && key!=KN_LMOUSE && key!=KN_RMOUSE) {
                Keyboard->Get();
                if(key==KN_ESC){stop=true;return true;}
                if(key==KN_RETURN){submit=true;return true;}
                if(key==KN_BACKSPACE){if(!text.empty())text.pop_back();return true;}
                int c=Keyboard->To_ASCII(key);if(c>=32&&c<=126&&text.size()<(roomCode?96u:72u)){text+=char(c);return true;}
            }
            return false;
        };
        auto view=text.size()>52?text.substr(text.size()-52):text;
        int action=menu.Show(title.c_str(),choices,{view,"Use the keyboard, mouse or controller."},false,poll);
        if(stop||action==0||action==6)return {};
        if(action==5||submit)return text;
        if(action>=200&&action<236&&text.size()<(roomCode?96u:72u))text+=keys[action-200];
        if(action==1&&text.size()<(roomCode?96u:72u))text+=' ';
        if(action==2&&!text.empty())text.pop_back();
        if(action==3)lower=!lower;
        if(action==4){char* value=SDL_GetClipboardText();if(value){for(char c:std::string(value))if(c>=32&&c<=126&&text.size()<(roomCode?96u:72u))text+=c;SDL_free(value);}}
    }''')
s=s.replace('#include <future>','#include <future>\n#include <SDL.h>')
# New common menu stores no obsolete surface pointer after a load.
write(p,s)
p=r/'code/portmaster_main.cpp';s=read(p).replace('#include "always.h"','#include "always.h"\n#include "portmaster_services.h"\n#include "android_controls.h"\nextern void Android_Init_Language();',1)
s=s.replace('DeploymentConfig.Read_File','PortMaster_Init_Services(argv[0]);\n\tAndroid_Load_Control_Settings();\n\tAndroid_Init_Language();\n\tDeploymentConfig.Read_File',1);write(p,s)
p=r/'code/android_language.cpp';s=read(p).replace('#include <fstream>','#include <fstream>\n#include "gamedirs.h"\n#include <filesystem>')
s=s.replace('std::ifstream choice(".opents-game-language");','std::ifstream choice(User_File_Write_Name(".opents-game-language"));\n    if(!choice)choice.open((std::filesystem::path(Data_Directory())/".opents-game-language").string());')
s=s.replace('std::ifstream file("LANGUAGE.DLL",','std::ifstream file((std::filesystem::path(Data_Directory())/"LANGUAGE.DLL").string(),');write(p,s)
p=r/'code/tutorial.cpp';write(p,read(a/'code/tutorial.cpp').replace('#ifdef __ANDROID__','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)'))
# Upgrade the actual mouse-wheel path, not just the UI label.
p=r/'code/portmaster_input.cpp';s=read(p).replace('#include "sidebar.h"','#include "sidebar.h"\n#include "android_controls.h"\n#include "android_options.h"\n#include "special.hh"')
s=s.replace('case SDL_MOUSEMOTION:', '''case SDL_MOUSEWHEEL:
            if(ScenarioActive && !AndroidMenuActive.load() && PortMaster_Presentation_Is_Game()) {
                auto point=Keyboard->Get_Mouse_Position();int wheel=event.wheel.y;
                if(event.wheel.direction==SDL_MOUSEWHEEL_FLIPPED)wheel=-wheel;
                if(SidebarRect.Is_Point_Within(point))Map.Scroll(wheel>0,point.X>=SidebarRect.X+SidebarRect.Width/2?1:0);
                else if(TacticalRect.Is_Point_Within(point)&&wheel)PortMaster_Adjust_Zoom(wheel>0?1:-1);
            }
            break;
        case SDL_MOUSEMOTION:''',1)
write(p,s)
print('Native entry points, language selection and wheel controls integrated')
