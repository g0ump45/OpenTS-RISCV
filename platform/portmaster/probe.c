#include "video.h"
#include <stdio.h>
#include <stdlib.h>

static SDL_GameController *open_controller(void)
{
    for (int index = 0; index < SDL_NumJoysticks(); ++index) {
        if (!SDL_IsGameController(index)) {
            fprintf(stderr, "Unmapped joystick %d: %s\n", index, SDL_JoystickNameForIndex(index));
            continue;
        }
        SDL_GameController *controller = SDL_GameControllerOpen(index);
        if (controller) {
            fprintf(stderr, "Controller: %s\n", SDL_GameControllerName(controller));
            return controller;
        }
    }
    return NULL;
}

static void play_tone(void)
{
    SDL_AudioSpec spec;
    SDL_zero(spec);
    spec.freq = 48000;
    spec.format = AUDIO_S16SYS;
    spec.channels = 1;
    spec.samples = 1024;
    SDL_AudioDeviceID device = SDL_OpenAudioDevice(NULL, 0, &spec, NULL, 0);
    if (!device) {
        fprintf(stderr, "Audio: %s\n", SDL_GetError());
        return;
    }

    Sint16 samples[4800];
    for (int i = 0; i < 4800; ++i) {
        int amplitude = 1800 * (4800 - i) / 4800;
        samples[i] = (i / 55 % 2) ? amplitude : -amplitude;
    }
    if (SDL_QueueAudio(device, samples, sizeof(samples)) == 0) {
        SDL_PauseAudioDevice(device, 0);
        SDL_Delay(150);
        fprintf(stderr, "Audio driver: %s\n", SDL_GetCurrentAudioDriver());
    } else {
        fprintf(stderr, "Audio queue: %s\n", SDL_GetError());
    }
    SDL_CloseAudioDevice(device);
}

static int move_axis(Sint16 axis)
{
    return abs((int)axis) > 6000 ? axis / 4096 : 0;
}

int main(void)
{
    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER) != 0) {
        fprintf(stderr, "SDL initialization: %s\n", SDL_GetError());
        return 1;
    }

    const char *mappings = SDL_getenv("SDL_GAMECONTROLLERCONFIG_FILE");
    if (mappings && *mappings) {
        SDL_GameControllerAddMappingsFromFile(mappings);
    }

    PortMasterVideo video = {0};
    SDL_Surface *surface = NULL;

    int result = 1;
    if (PortMaster_OpenVideo(&video, "OpenTS handheld check", 640, 480) != 0) {
        fprintf(stderr, "Video initialization: %s\n", SDL_GetError());
        goto cleanup;
    }

    surface = SDL_CreateRGBSurfaceWithFormat(0, video.width, video.height, 16, SDL_PIXELFORMAT_RGB565);
    if (!surface) goto cleanup;
    SDL_RendererInfo info;
    if (SDL_GetRendererInfo(video.renderer, &info) == 0) {
        fprintf(stderr, "Video driver: %s, renderer: %s\n", SDL_GetCurrentVideoDriver(), info.name);
    }
    SDL_ShowCursor(SDL_DISABLE);
    if (SDL_InitSubSystem(SDL_INIT_AUDIO) == 0) {
        play_tone();
    } else {
        fprintf(stderr, "Audio initialization: %s\n", SDL_GetError());
    }

    SDL_GameController *controller = open_controller();
    SDL_Rect marker = {312, 232, 16, 16};
    Uint32 start = SDL_GetTicks();
    SDL_bool running = SDL_TRUE;
    result = 0;
    while (running && SDL_GetTicks() - start < 30000) {
        SDL_Event event;
        while (SDL_PollEvent(&event)) {
            switch (event.type) {
            case SDL_QUIT:
                running = SDL_FALSE;
                break;
            case SDL_KEYDOWN:
                if (event.key.keysym.sym == SDLK_ESCAPE) {
                    running = SDL_FALSE;
                }
                break;
            case SDL_CONTROLLERDEVICEADDED:
                if (!controller) {
                    controller = open_controller();
                }
                break;
            case SDL_CONTROLLERDEVICEREMOVED:
                if (controller && !SDL_GameControllerGetAttached(controller)) {
                    SDL_GameControllerClose(controller);
                    controller = open_controller();
                }
                break;
            case SDL_CONTROLLERBUTTONDOWN:
                fprintf(stderr, "Button down: %u\n", (unsigned)event.cbutton.button);
                if (event.cbutton.button == SDL_CONTROLLER_BUTTON_START) {
                    running = SDL_FALSE;
                }
                break;
            }
        }

        if (controller) {
            marker.x += move_axis(SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_LEFTX));
            marker.y += move_axis(SDL_GameControllerGetAxis(controller, SDL_CONTROLLER_AXIS_LEFTY));
            marker.x += 4 * (SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_DPAD_RIGHT)
                          - SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_DPAD_LEFT));
            marker.y += 4 * (SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_DPAD_DOWN)
                          - SDL_GameControllerGetButton(controller, SDL_CONTROLLER_BUTTON_DPAD_UP));
        }
        marker.x = SDL_clamp(marker.x, 0, video.width - marker.w);
        marker.y = SDL_clamp(marker.y, 0, video.height - marker.h);

        SDL_FillRect(surface, NULL, SDL_MapRGB(surface->format, 20, 45, 35));
        SDL_Rect frame = {8, 8, video.width - 16, video.height - 16};
        SDL_FillRect(surface, &frame, SDL_MapRGB(surface->format, 35, 75, 55));
        SDL_FillRect(surface, &marker, SDL_MapRGB(surface->format, 255, 210, 80));
        if (PortMaster_PresentFrame(&video, surface->pixels, surface->pitch) != 0) {
            fprintf(stderr, "Frame presentation: %s\n", SDL_GetError());
            result = 1;
            break;
        }
        SDL_Delay(16);
    }
    if (controller) {
        SDL_GameControllerClose(controller);
    }

cleanup:
    if (surface) SDL_FreeSurface(surface);
    PortMaster_CloseVideo(&video);
    SDL_Quit();
    return result;
}
