from pathlib import Path
import re
r=Path(__file__).resolve().parents[1];a=r.parent.parent/'OpenTS-A'
def read(p):return p.read_text(encoding='utf-8')
def write(p,s):p.write_text(s,encoding='utf-8',newline='\n')
for p in (r/'code').rglob('*.cpp'):
    s=read(p)
    if '<<<<<<< RISCV' not in s:continue
    def resolve(m):
        ours,theirs=m.groups()
        if p.name=='scenario.cpp':
            if '_rand.h' in theirs:return '#include "_rand.h"\n'+ours
            return ours
        return theirs
    s=re.sub(r'<<<<<<< RISCV\n(.*?)=======\n(.*?)>>>>>>> Android\n',resolve,s,flags=re.S)
    write(p,s)
for name in ['android_options.h','android_language.cpp','language_resources.cpp','language_resources.h','android_objectives.h','android_controls.cpp','android_controls.h','android_shortcuts.h','android_relay_socket.h']:
    write(r/'code'/name,read(a/'code'/name).replace('#ifdef __ANDROID__','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)') if name!='android_relay_socket.h' else read(a/'code'/name))
# Native relay needs the public declarations but never JNI types.
p=r/'code/android_relay_socket.h';s=read(p);s=s.replace('#endif\n','#endif\n',1)
s += '\n#ifdef OPENTS_PORTMASTER\nbool Android_Has_Relay();\nstd::shared_ptr<RelayConnection> Android_Open_Relay(std::string const&,std::string const&,std::string const&,std::string const&,bool);\n#endif\n';write(p,s)
for name in ['android_lan.cpp','android_lan_game.cpp','chat.cpp','chat.h','queue.cpp','mainloop.cpp','ipxmgr.cpp','ipxmgr.h']:
    p=r/'code'/name;s=read(p).replace('#ifdef __ANDROID__','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)')
    # Android logcat is unavailable on Linux.
    s=s.replace('#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)\n#include <android/log.h>','#ifdef __ANDROID__\n#include <android/log.h>')
    write(p,s)
# The new seed/rules branch is shared; retain campaign/platform logic elsewhere.
p=r/'code/scenario.cpp';s=read(p)
s=s.replace('#ifdef __ANDROID__\n\t// Teardown','#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)\n\t// Teardown')
s=s.replace('#ifdef __ANDROID__\n\tif (Android_LAN_Active()', '#if defined(__ANDROID__) || defined(OPENTS_PORTMASTER)\n\tif (Android_LAN_Active()')
write(p,s)
src=read(a/'code/android_options.cpp');p=r/'code/android_options.cpp';s=read(p)
extra='''#include "android_options.h"
#include "android_controls.h"
#include "android_relay_socket.h"
#include "chat.h"
#include "mainloop.h"
#include "movies.h"
#include "convert.h"
#include "palette.h"
#include "preview.h"
#include "rgb.h"
#include <future>
#include <thread>
#include "portmaster_services.h"
'''
s=s.replace('#include "rules.h"',extra+'#include "rules.h"',1)
label=src[src.index('char const * Menu_Label'):src.index('struct Choice')]
s=s.replace('struct Choice',label+'struct Choice',1)
menu=src[src.index('class Menu {'):src.index('std::string Compose_Chat')]
menu=menu.replace('Android_Video_Reset_Input_View();','Video_Mark_Dirty();')
menu=menu.replace('\t\tint const ox =','\t\tPortMasterPresentationScope presentation(PortMasterPresentationMode::MenuTop);\n\t\tint const ox =',1)
menu=re.sub(r'Android_Video_Present\([^;]+;', 'Video_Present_If_Dirty();',menu)
menu=menu.replace('if (poll && poll())','PortMaster_Poll_Input();\n\t\t\tif (PortMaster_Quit_Requested()) return 0;\n\t\t\tif (poll && poll())')
menu=menu.replace('if (input == KN_ESC)', 'if (input == KN_ESC || input == (KN_RMOUSE | KN_RLSE_BIT))')
menu=menu.replace('button->Informational = item.ID >= 30 && item.ID <= 32;', '')
s=s[:s.index('class Menu {')]+menu+s[s.index('void Connection_Help'):]
network=src[src.index('std::string Compose_Chat'):src.index('void Briefing')]
network=network.replace('if (!Android_Open_Connection_Help()) menu.Message("Connection Help", "Could not open help.");','Connection_Help(menu);')
network=network.replace('if (!Android_Open_Host_Address()) menu.Message("Host IP", "Could not open address details.");','Host_Address(menu);')
s=s[:s.index('bool Local_Network')]+network+s[s.index('void Briefing'):]
# Native text entry uses both the existing controller name-entry and keyboard.
start=s.index('std::string Compose_Chat');end=s.index('void Report_Chat',start)
s=s[:start]+'''std::string Compose_Chat(Menu & menu, std::string const & title, std::function<bool()> interrupted = {}, bool roomCode = false)
{
    return PortMaster_Compose_Text(title, roomCode ? 96 : 72, interrupted);
}

'''+s[end:]
start=s.index('#ifdef __ANDROID__\nint Android_Game_Options_Menu');
new=src[src.index('bool Android_Match_Chat_Button'):]
new=new.replace('int Android_Game_Options_Menu(void)','int PortMaster_Game_Options()')
s=s[:start]+new
write(p,s)
# Add language/control sources; native adapter is picked up by the existing glob.
p=r/'code/CMakeLists.txt';s=read(p).replace('"${CMAKE_CURRENT_SOURCE_DIR}/android_language.cpp"','"${CMAKE_CURRENT_SOURCE_DIR}/android_language.cpp"\n        "${CMAKE_CURRENT_SOURCE_DIR}/android_controls.cpp"',1);write(p,s)
# Preserve the validated native build tree; parity builds use a separate tree.
for name in ['scripts/build-prehardware.sh','scripts/prehardware-wsl.sh','support/verify-sidebar.py','support/verify-resume-loading.py','support/verify-audio-cutscenes.py']:
    p=r/name;s=read(p).replace('/opt/opents-riscv-20261130/source','/opt/opents-riscv-parity-20261205/source');write(p,s)
print('Integrated shared features and preserved native frontend/cutscene implementation')
