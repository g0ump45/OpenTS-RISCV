// SPDX-License-Identifier: GPL-3.0-or-later
// US-layout text translation shared with the Android hardware-input behavior.
#pragma once
inline int PortMaster_Translate_ASCII(int key,bool shift,bool caps){
    if(key>='A'&&key<='Z')return shift!=caps?key:key+'a'-'A';
    if(key>='0'&&key<='9')return shift?")!@#$%^&*("[key-'0']:key;
    if(key>=0x60&&key<=0x69)return '0'+key-0x60;
    if(key==8||key==9||key==13||key==32||key==27)return key;
    switch(key){
        case 0xbd:return shift?'_':'-';case 0xbb:return shift?'+':'=';
        case 0xdb:return shift?'{':'[';case 0xdd:return shift?'}':']';
        case 0xdc:return shift?'|':'\\';case 0xba:return shift?':':';';
        case 0xde:return shift?'"':'\'';case 0xbc:return shift?'<':',';
        case 0xbe:return shift?'>':'.';case 0xbf:return shift?'?':'/';
        case 0xc0:return shift?'~':'`';case 0x6b:return '+';case 0x6d:return '-';
        case 0x6a:return '*';case 0x6f:return '/';case 0x6e:return '.';default:return 0;
    }
}
