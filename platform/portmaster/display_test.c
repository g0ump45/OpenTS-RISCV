#include "video.h"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>

static void check_size(PortMasterVideo *video, int width, int height)
{
    SDL_SetWindowSize(video->window, width, height);
    SDL_PumpEvents();
    SDL_Rect stale = {0, 0, 32, 32};
    assert(SDL_RenderSetViewport(video->renderer, &stale) == 0);
    assert(SDL_RenderSetClipRect(video->renderer, &stale) == 0);
    assert(SDL_RenderSetScale(video->renderer, 0.5f, 0.5f) == 0);
    assert(PortMaster_RefreshVideo(video) == 0);
    assert(video->output_width == width && video->output_height == height);
    SDL_Rect viewport;
    SDL_RenderGetViewport(video->renderer, &viewport);
    assert(viewport.x == 0 && viewport.y == 0 && viewport.w == width && viewport.h == height);
    SDL_Rect dest = video->destination;
    assert(dest.x >= 0 && dest.y >= 0 && dest.x + dest.w <= width && dest.y + dest.h <= height);
    assert(SDL_abs(dest.w * video->height - dest.h * video->width) <= SDL_max(video->width, video->height));
    int x = -1, y = -1;
    assert(PortMaster_MapWindow(video, dest.x + dest.w / 2.0f, dest.y + dest.h / 2.0f, &x, &y));
    assert(SDL_abs(x - video->width / 2) <= 1 && SDL_abs(y - video->height / 2) <= 1);
    assert(PortMaster_MapWindow(video, (float)dest.x, (float)dest.y, &x, &y) && x == 0 && y == 0);
    assert(PortMaster_MapWindow(video, dest.x + dest.w - 0.25f, dest.y + dest.h - 0.25f, &x, &y));
    assert(x == video->width - 1 && y == video->height - 1);
    assert(!PortMaster_MapWindow(video, -1, -1, &x, &y));
    if (dest.x) assert(!PortMaster_MapWindow(video, 0, height / 2.0f, &x, &y));
    if (dest.y) assert(!PortMaster_MapWindow(video, width / 2.0f, 0, &x, &y));
    SDL_Surface *frame = SDL_CreateRGBSurfaceWithFormat(0, video->width, video->height, 16, SDL_PIXELFORMAT_RGB565);
    assert(frame);
    SDL_FillRect(frame, NULL, SDL_MapRGB(frame->format, 255, 0, 0));
    assert(PortMaster_PresentFrame(video, frame->pixels, frame->pitch) == 0);
    Uint32 cursor[16 * 16];
    for (int i = 0; i < 16 * 16; ++i) cursor[i] = i % 17 == 0 ? 0xffffffff : 0;
    SDL_Rect cursor_rect = {4, 4, 16, 16};
    assert(PortMaster_PresentFrameWithCursor(video, frame->pixels, frame->pitch,
        cursor, 16 * 4, &cursor_rect) == 0);
    SDL_Surface *readback = SDL_CreateRGBSurfaceWithFormat(0, width, height, 32, SDL_PIXELFORMAT_ARGB8888);
    assert(readback);
    assert(SDL_RenderReadPixels(video->renderer, NULL, readback->format->format, readback->pixels, readback->pitch) == 0);
    Uint32 *pixels = readback->pixels;
    int stride = readback->pitch / 4;
    assert((pixels[(dest.y + dest.h / 2) * stride + dest.x + dest.w / 2] & 0xffffff) == 0xff0000);
    assert((pixels[(dest.y + dest.h - 1) * stride + dest.x + dest.w - 1] & 0xffffff) == 0xff0000);
    if (dest.x || dest.y) assert((pixels[0] & 0xffffff) == 0);
    SDL_FreeSurface(frame);
    SDL_FreeSurface(readback);
    printf("PASS %dx%d destination=%d,%d %dx%d\n", width, height, dest.x, dest.y, dest.w, dest.h);
}

int main(void)
{
    assert(SDL_Init(SDL_INIT_VIDEO) == 0);
    PortMasterVideo video = {0};
    assert(PortMaster_OpenVideo(&video, "Display regression", 640, 480) == 0);
    assert(SDL_SetWindowFullscreen(video.window, 0) == 0);
    check_size(&video, 640, 480);
    check_size(&video, 1920, 1080);
    check_size(&video, 1280, 800);
    check_size(&video, 480, 800);
    check_size(&video, 2560, 1440);
    check_size(&video, 640, 480);
    PortMaster_CloseVideo(&video);
    SDL_Surface *drawable = SDL_CreateRGBSurfaceWithFormat(0, 1920, 1080, 32, SDL_PIXELFORMAT_ARGB8888);
    assert(drawable);
    video.window = SDL_CreateWindow("2x drawable", 0, 0, 960, 540, 0);
    video.renderer = SDL_CreateSoftwareRenderer(drawable);
    video.width = 640;
    video.height = 480;
    assert(video.window && video.renderer);
    int x = -1, y = -1;
    assert(PortMaster_MapWindow(&video, 480, 270, &x, &y) && x == 320 && y == 240);
    assert(PortMaster_MapWindow(&video, 120, 0, &x, &y) && x == 0 && y == 0);
    assert(!PortMaster_MapWindow(&video, 119, 270, &x, &y));
    printf("PASS simulated 2x drawable input and letterbox rejection\n");
    PortMaster_CloseVideo(&video);
    SDL_FreeSurface(drawable);
    video.requested_layout = "custom";
    assert(PortMaster_OpenVideo(&video, "Custom", 1280, 720) == 0);
    assert(video.width == 1280 && video.height == 720);
    PortMaster_CloseVideo(&video);
    video.requested_layout = "custom";
    assert(SDL_setenv("OPENTS_LAYOUT", "safe", 1) == 0);
    assert(PortMaster_OpenVideo(&video, "Recovery", 1280, 720) == 0);
    assert(video.width == 640 && video.height == 480);
    PortMaster_CloseVideo(&video);
    assert(SDL_setenv("OPENTS_LAYOUT", "", 1) == 0);
    video.requested_layout = "native";
    assert(PortMaster_OpenVideo(&video, "Native", 640, 480) == 0);
    assert(video.width == video.output_width && video.height == video.output_height);
    PortMaster_CloseVideo(&video);
    printf("PASS custom layout, safe recovery override and native layout\n");
    assert(PortMaster_OpenVideo(&video, "Invalid", 0, 480) != 0);
    SDL_Quit();
    return 0;
}
