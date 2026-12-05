// SPDX-License-Identifier: GPL-3.0-or-later
#include "portmaster_text_input.h"
#include <cstdio>
#include <cstdlib>
void check(bool value){if(!value)std::exit(1);}
int main(){
    check(PortMaster_Translate_ASCII('A',false,false)=='a');
    check(PortMaster_Translate_ASCII('A',true,false)=='A');
    check(PortMaster_Translate_ASCII('A',true,true)=='a');
    check(PortMaster_Translate_ASCII('A',false,true)=='A');
    check(PortMaster_Translate_ASCII('1',true,false)=='!');
    check(PortMaster_Translate_ASCII(0xbf,false,false)=='/');
    check(PortMaster_Translate_ASCII(0xbf,true,false)=='?');
    check(PortMaster_Translate_ASCII(0xba,true,false)==':');
    check(PortMaster_Translate_ASCII(0x65,false,false)=='5');
    check(PortMaster_Translate_ASCII(0x6b,false,false)=='+');
    check(PortMaster_Translate_ASCII(0xff,false,false)==0);
    puts("PASS hardware text: letters, Shift/Caps, punctuation, paths and keypad");
}
