// SPDX-License-Identifier: GPL-3.0-or-later
// Optional PortMaster output adapter; the existing mixer owns all game audio.
#ifdef OPENTS_PORTMASTER
#include "audio/audiodevice.h"
#include "dbgprint.h"
#include <SDL.h>
#include <cstdlib>
#include <cstring>
#include <string>
#include <thread>
#include <vector>
#include <chrono>

namespace {
class SDLDevice final : public AudioDeviceClass {
    SDL_AudioDeviceID device = 0;
    SDL_AudioSpec spec{};
    RenderCallback callback = nullptr;
    void* context = nullptr;
    bool initialized = false;
    std::atomic<bool> expected{false};
    std::string name;
    unsigned queue_frames = 0;
    std::thread pump;
    std::atomic<bool> lost{false};
    void Pump() {
        // Keep mixer calls small so stream/movie producers retain their normal
        // cadence; SDL owns the larger output queue requested for this board.
        constexpr unsigned block = 1024;
        std::vector<float> buffer(block * spec.channels);
        const unsigned bytes_per_frame = sizeof(float) * spec.channels;
        while (expected.load()) {
            if (SDL_GetQueuedAudioSize(device) / bytes_per_frame < queue_frames) {
                callback(context, buffer.data(), block);
                if (SDL_QueueAudio(device, buffer.data(), buffer.size() * sizeof(float))) {
                    lost = true; break;
                }
            } else {
                std::this_thread::sleep_for(std::chrono::milliseconds(4));
            }
        }
    }
public:
    ~SDLDevice() override { Close(); }
    bool Open(unsigned rate, unsigned channels, RenderCallback render, void* user) override {
        if (device || !render || !rate || !channels || channels > 8) return false;
        unsigned ms = 256;
        const char* setting = std::getenv("OPENTS_AUDIO_LATENCY_MS");
        if (setting) {
            if (!std::strcmp(setting, "512")) ms = 512;
            else if (std::strcmp(setting, "256")) {
                DebugString("SDL audio: invalid latency; use 256 or 512 ms\n");
                return false;
            }
        }
        if (SDL_InitSubSystem(SDL_INIT_AUDIO)) {
            DebugString("SDL audio init failed: %s\n", SDL_GetError()); return false;
        }
        initialized = true;
        callback = render; context = user;
        SDL_AudioSpec desired{};
        desired.freq = rate; desired.format = AUDIO_F32SYS; desired.channels = channels;
        desired.samples = 1024; // Backend period; the SDL queue supplies latency.
        desired.callback = nullptr;
        device = SDL_OpenAudioDevice(nullptr, 0, &desired, &spec, SDL_AUDIO_ALLOW_SAMPLES_CHANGE);
        if (!device) { DebugString("SDL audio open failed: %s\n", SDL_GetError()); Close(); return false; }
        queue_frames = (static_cast<uint64_t>(rate) * ms + 999) / 1000;
        name = std::string("SDL2/") + SDL_GetCurrentAudioDriver();
        DebugString("SDL audio: driver=%s requested=%u ms backend-period=%u frames %.1f ms at %d Hz; bounded SDL queue plus at most 1024 frames; backend buffering additional\n",
                    SDL_GetCurrentAudioDriver(), ms, spec.samples, 1000.0 * spec.samples / spec.freq, spec.freq);
        return true;
    }
    void Close() override {
        if (device) { Stop(); SDL_CloseAudioDevice(device); device = 0; }
        if (initialized) { SDL_QuitSubSystem(SDL_INIT_AUDIO); initialized = false; }
    }
    bool Start() override {
        if (!device) return false;
        if (expected && !lost) return Is_Running();
        Stop(); lost = false; expected = true;
        try { pump = std::thread(&SDLDevice::Pump, this); }
        catch (...) { expected = false; return false; }
        SDL_PauseAudioDevice(device, 0);
        return Is_Running();
    }
    void Stop() override {
        expected = false;
        if (pump.joinable()) pump.join();
        if (device) { SDL_PauseAudioDevice(device, 1); SDL_ClearQueuedAudio(device); }
    }
    bool Is_Open() const override { return device != 0; }
    bool Is_Running() const override { return device && SDL_GetAudioDeviceStatus(device) == SDL_AUDIO_PLAYING; }
    bool Is_Lost() const override { return lost || (expected && device && SDL_GetAudioDeviceStatus(device) == SDL_AUDIO_STOPPED); }
    unsigned Rate() const override { return device ? spec.freq : 0; }
    unsigned Channels() const override { return device ? spec.channels : 0; }
    unsigned Period_Frames() const override { return device ? 1024 : 0; }
    unsigned Periods() const override { return device ? (queue_frames + 1023) / 1024 + 2 : 0; }
    const char* Name() const override { return name.c_str(); }
};
}
std::unique_ptr<AudioDeviceClass> Audio_Create_SDL_Device() {
    return std::unique_ptr<AudioDeviceClass>(new (std::nothrow) SDLDevice());
}
#endif
