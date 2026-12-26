// SPDX-License-Identifier: GPL-3.0-or-later
#include "always.h"
#include "portmaster_services.h"
#include "android_options.h"
#include "android_relay_socket.h"
#include "gamedirs.h"
#include <sys/socket.h>
#include <sys/wait.h>
#include <poll.h>
#include <fcntl.h>
#include <unistd.h>
#include <signal.h>
#include <filesystem>
#include <deque>
#include <mutex>
#include <chrono>
#include <thread>
#include <fstream>
#include <SDL.h>
namespace {
std::string Helper;
struct Child { int fd=-1;pid_t pid=-1; };
Child Spawn(char const* mode) {
    if(Helper.empty() || !std::filesystem::is_regular_file(Helper))return {};
    int pair[2];if(socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,pair))return {};
    char const* runner=std::getenv("OPENTS_LAB_PYTHON_RUNNER");
    pid_t pid=fork();
    if(pid==0){dup2(pair[1],0);dup2(pair[1],1);close(pair[0]);close(pair[1]);if(runner)execl(runner,runner,"/usr/bin/python3",Helper.c_str(),mode,(char*)nullptr);else execlp("python3","python3",Helper.c_str(),mode,(char*)nullptr);_exit(127);}
    close(pair[1]);if(pid<0){close(pair[0]);return {};}
    return {pair[0],pid};
}
void Stop(Child& child){if(child.fd>=0)close(child.fd);if(child.pid>0){if(waitpid(child.pid,nullptr,WNOHANG)==0){kill(child.pid,SIGTERM);waitpid(child.pid,nullptr,0);}}child={};}
std::string Fields(std::vector<std::string> const& fields){std::string result;for(auto const& f:fields){result+=f;result+='\0';}return result;}
std::string Request(std::vector<std::string> const& fields){
    Child c=Spawn("--request");if(c.fd<0)return "!Online/setup helper is missing or Python 3 is unavailable.";
    std::string input=Fields(fields);size_t off=0;
    while(off<input.size()){ssize_t n=send(c.fd,input.data()+off,input.size()-off,MSG_NOSIGNAL);if(n<=0){Stop(c);return "!Could not start helper.";}off+=n;}
    shutdown(c.fd,SHUT_WR);std::string result;
    auto until=std::chrono::steady_clock::now()+std::chrono::seconds(12);
    bool failed=false;
    for(;;){int ms=std::chrono::duration_cast<std::chrono::milliseconds>(until-std::chrono::steady_clock::now()).count();if(ms<=0){failed=true;break;}
        pollfd p{c.fd,POLLIN,0};if(poll(&p,1,ms)<=0){failed=true;break;}char buffer[4096];auto n=recv(c.fd,buffer,sizeof(buffer),0);if(n<=0)break;result.append(buffer,n);if(result.size()>65536){failed=true;break;}}
    Stop(c);return failed?"!Service timed out or response was too large.":result;
}
class NativeRelay final:public RelayConnection {
    mutable std::mutex Mutex;mutable Child Process;mutable int Assigned=-1;
    mutable std::string Input,Output;mutable std::deque<std::string> Packets[2];
    bool Queue(std::string const& data)const{
        if(Process.fd<0||Output.size()+data.size()+4>128*1024)return false;
        unsigned n=data.size();for(int i=3;i>=0;--i)Output+=char(n>>(8*i));Output+=data;Pump();return Process.fd>=0;
    }
    void Pump()const{
        if(Process.fd<0)return;
        while(!Output.empty()){auto n=send(Process.fd,Output.data(),Output.size(),MSG_NOSIGNAL);if(n>0)Output.erase(0,n);else{if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK))break;Stop(Process);Assigned=-2;return;}}
        char buffer[8192];for(;;){auto n=recv(Process.fd,buffer,sizeof(buffer),MSG_DONTWAIT);if(n>0)Input.append(buffer,n);else{if(n==0||(errno!=EAGAIN&&errno!=EWOULDBLOCK&&errno!=EINTR)){Stop(Process);Assigned=-2;}break;}}
        while(Input.size()>=4){unsigned n=0;for(int i=0;i<4;++i)n=n*256+(unsigned char)Input[i];if(n>65536){Stop(Process);Assigned=-2;return;}if(Input.size()<n+4)break;auto msg=Input.substr(4,n);Input.erase(0,n+4);
            if(msg.size()==2&&msg[0]=='S'&&msg[1]>='0'&&msg[1]<='7')Assigned=msg[1]-'0';
            else if(msg.size()>=4&&msg[0]=='B'&&(unsigned char)msg[1]<8&&(unsigned char)msg[2]<2){auto& q=Packets[(unsigned char)msg[2]];if(q.size()==256)q.pop_front();q.push_back(msg.substr(1));}
        }
    }
public:
    NativeRelay(std::string const& room,std::string const& token,std::string const& key,bool host){Process=Spawn("--relay");if(Process.fd>=0){fcntl(Process.fd,F_SETFL,O_NONBLOCK);Queue("I"+Fields({room,token,key,host?"host":"guest"}));}}
    ~NativeRelay(){Stop(Process);}
    int Seat()const override{std::lock_guard lock(Mutex);Pump();return Assigned;}
    bool Connected()const override{return Seat()>=0;}
    bool Match_Event(char const* type,char const* first,char const* second)override{std::lock_guard lock(Mutex);return Queue("M"+Fields({type,first,second}));}
    bool Send(unsigned channel,unsigned seat,void const* data,int length)override{std::lock_guard lock(Mutex);if(channel>1||seat>7||length<1||length>1400)return false;return Queue(std::string("B")+char(seat)+char(channel)+std::string((char const*)data,length));}
    TransferResult Receive(unsigned channel,void* data,int capacity,unsigned& seat)override{
        std::lock_guard lock(Mutex);Pump();if(channel>1||Packets[channel].empty())return {SocketError::WOULD_BLOCK,0};
        auto p=Packets[channel].front();Packets[channel].pop_front();if(p.size()-2>(unsigned)capacity)return {SocketError::MESSAGE_SIZE,0};seat=(unsigned char)p[0];memcpy(data,p.data()+2,p.size()-2);return {SocketError::NONE,int(p.size()-2)};
    }
};
}
void PortMaster_Init_Services(char const* executable){
    Helper=(std::filesystem::absolute(executable).parent_path()/"support/opents-platform.py").string();
    if(char const* override=std::getenv("OPENTS_PLATFORM_HELPER"))Helper=override;
    setenv("OPENTS_USER_DIR",User_File_Write_Name("").c_str(),1);
    setenv("OPENTS_DATA_DIR",Data_Directory().c_str(),1);
}
std::string PortMaster_Service(std::string const& operation,std::string const& value){return Request({operation,"","",value,"","0","0","0"});}
std::string Android_Room_Request(std::string const& method,std::string const& id,std::string const& token,std::string const& name,std::string const& map,int protocol,int players,int capacity){
    if(method=="CHAT_COPY_ROOM"){SDL_SetClipboardText(name.c_str());return {};}
    return Request({method,id,token,name,map,std::to_string(protocol),std::to_string(players),std::to_string(capacity)});
}
bool Android_Has_Relay(){return !Helper.empty()&&std::filesystem::is_regular_file(Helper);}
std::shared_ptr<RelayConnection> Android_Open_Relay(std::string const&,std::string const& room,std::string const& token,std::string const& key,bool host){return std::make_shared<NativeRelay>(room,token,key,host);}
#ifdef OPENTS_PREHARDWARE_TESTS
int PortMaster_Lab_Services(){
    auto language=PortMaster_Service("LANGUAGE_SET","en");
    if(language.rfind("Saved.",0)!=0||!std::filesystem::exists(User_File_Write_Name(".opents-game-language"))){fprintf(stderr,"LAB_PLATFORM_FAIL native Python request/response\n");return 1;}
    if(PortMaster_Service("PROFILE_LIST").rfind("!",0)==0){fprintf(stderr,"LAB_PLATFORM_FAIL saved profiles\n");return 1;}
    puts("LAB_PLATFORM_HELPER_PASS actual RISC-V engine/Python RPC, language persistence and saved-profile listing");
    if(!std::getenv("OPENTS_LAB_RELAY_PROBE"))return 0;
    auto token=[](size_t size){std::ifstream random("/dev/urandom",std::ios::binary);std::string out;char const* hex="0123456789abcdef";for(size_t i=0;i<size;++i){char c;if(!random.get(c))return std::string();out+=hex[(unsigned char)c>>4];out+=hex[c&15];}return out;};
    auto room=token(16),owner=token(32);if(room.empty()||owner.empty())return 1;
    auto host=Android_Open_Relay("",room,owner,room+room,true);
    auto wait=[&](auto predicate){auto end=std::chrono::steady_clock::now()+std::chrono::seconds(15);while(std::chrono::steady_clock::now()<end){if(predicate())return true;std::this_thread::sleep_for(std::chrono::milliseconds(10));}return false;};
    if(!wait([&]{return host->Seat()!=-1;})||!host->Connected()){puts("LAB_RELAY_UNAVAILABLE secure service could not be reached; no room was listed");return 77;}
    auto guest=Android_Open_Relay("",room,room+room,room+room,false);
    if(!wait([&]{return guest->Seat()!=-1;})||!guest->Connected()){puts("LAB_RELAY_UNAVAILABLE second self-owned peer failed");return 77;}
    char const payload[]="OpenTS parity self-test";char buffer[64];unsigned seat=0;bool received=false;
    if(!host->Send(0,guest->Seat(),payload,sizeof(payload)))return 1;
    if(!wait([&]{auto r=guest->Receive(0,buffer,sizeof(buffer),seat);received=r.Error==SocketError::NONE&&r.Length==sizeof(payload)&&!memcmp(buffer,payload,sizeof(payload))&&int(seat)==host->Seat();return received;}))return 1;
    if(!guest->Send(1,host->Seat(),payload,sizeof(payload)))return 1;
    if(!wait([&]{auto r=host->Receive(1,buffer,sizeof(buffer),seat);return r.Error==SocketError::NONE&&r.Length==sizeof(payload)&&!memcmp(buffer,payload,sizeof(payload))&&int(seat)==guest->Seat();}))return 1;
    puts("LAB_RELAY_PASS secure relay joined two self-owned peers and carried both lobby/game channels; no public room listing or profiles created");return 0;
}
#endif
