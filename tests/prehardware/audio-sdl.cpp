// SPDX-License-Identifier: GPL-3.0-or-later
#include "audio/audiodevice.h"
#include <atomic>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <chrono>

void DebugString(const char* format, ...) {
    va_list args; va_start(args, format); vprintf(format, args); va_end(args);
}
struct Probe { std::atomic<unsigned> calls{0}; std::atomic<bool> bad{false}; };
void Render(void* context, float* output, unsigned frames) {
    auto* probe = static_cast<Probe*>(context);
    if (frames != 1024) probe->bad = true;
    for (unsigned i=0; i<frames*2; ++i) output[i] = 0.125f;
    ++probe->calls;
}
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x); return 1; } } while(0)
int main() {
    for (const char* latency : {"256", "512"}) {
        setenv("OPENTS_AUDIO_LATENCY_MS", latency, 1);
        auto device = Audio_Create_SDL_Device(); Probe probe;
        CHECK(device && device->Open(48000,2,Render,&probe));
        CHECK(!device->Open(48000,2,Render,&probe));
        CHECK(device->Rate()==48000 && device->Channels()==2);
        CHECK(device->Period_Frames()==1024);
        CHECK(device->Start());
        std::this_thread::sleep_for(std::chrono::milliseconds(800));
        CHECK(probe.calls > 20 && probe.calls < 100 && !probe.bad);
        CHECK(!device->Is_Lost());
        device->Stop(); auto count=probe.calls.load();
        std::this_thread::sleep_for(std::chrono::milliseconds(80));
        CHECK(probe.calls==count && !device->Is_Running());
        CHECK(device->Start());
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
        CHECK(probe.calls>count);
        device->Close(); device->Close(); CHECK(!device->Is_Open());
        CHECK(device->Open(48000,2,Render,&probe)); device->Close();
    }
    setenv("OPENTS_AUDIO_LATENCY_MS","invalid",1);
    auto device=Audio_Create_SDL_Device(); Probe probe;
    CHECK(!device->Open(48000,2,Render,&probe));
    puts("PASS SDL audio queue: both latencies, bounded small-block rendering, stop/restart/reopen, invalid settings");
}
