#include "video.h"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>

static void check_view(PortMasterVideo *video, SDL_Rect source, int expected_width, int expected_x, int center_x, int center_y)
{
    video->source = source;
    assert(PortMaster_RefreshVideo(video) == 0);
    assert(video->width == 1920 && video->height == 1080);
    assert(video->destination.x == expected_x && video->destination.y == 0);
    assert(video->destination.w == expected_width && video->destination.h == 1080);
    int x, y;
    assert(PortMaster_MapWindow(video, 960, 540, &x, &y));
    assert(x == center_x && y == center_y);
    if (expected_x) assert(!PortMaster_MapWindow(video, expected_x - 1.0f, 540, &x, &y));
    assert(PortMaster_MapWindow(video, (float)expected_x, 0, &x, &y));
    assert(x == source.x && y == source.y);
}

int main(void)
{
    assert(SDL_Init(SDL_INIT_VIDEO) == 0);
    PortMasterVideo video = {0};
    video.requested_layout = "custom";
    assert(PortMaster_OpenVideo(&video, "UI scaling", 1920, 1080) == 0);
    SDL_SetWindowFullscreen(video.window, 0);
    SDL_SetWindowSize(video.window, 1920, 1080);
    SDL_PumpEvents();
    assert(PortMaster_RefreshVideo(&video) == 0);
    assert(video.destination.w == 1920 && video.destination.h == 1080);
    check_view(&video, (SDL_Rect){640,0,640,480}, 1440, 240, 960, 240);
    check_view(&video, (SDL_Rect){640,300,640,480}, 1440, 240, 960, 540);
    check_view(&video, (SDL_Rect){640,340,640,400}, 1728, 96, 960, 540);
    SDL_Surface *frame = SDL_CreateRGBSurfaceWithFormat(0, 1920, 1080, 16, SDL_PIXELFORMAT_RGB565);
    SDL_Surface *capture = SDL_CreateRGBSurfaceWithFormat(0, 1920, 1080, 32, SDL_PIXELFORMAT_ARGB8888);
    assert(frame && capture);
    SDL_FillRect(frame, NULL, SDL_MapRGB(frame->format, 0, 0, 255));
    SDL_Rect film = {640,340,640,400};
    SDL_FillRect(frame, &film, SDL_MapRGB(frame->format, 255, 0, 0));
    SDL_Rect quadrant = {960,340,320,200};
    SDL_FillRect(frame, &quadrant, SDL_MapRGB(frame->format,0,255,0));
    quadrant = (SDL_Rect){640,540,320,200};
    SDL_FillRect(frame, &quadrant, SDL_MapRGB(frame->format,0,0,255));
    quadrant = (SDL_Rect){960,540,320,200};
    SDL_FillRect(frame, &quadrant, SDL_MapRGB(frame->format,255,255,255));
    assert(PortMaster_PresentFrame(&video, frame->pixels, frame->pitch) == 0);
    assert(SDL_RenderReadPixels(video.renderer, NULL, capture->format->format, capture->pixels, capture->pitch) == 0);
    Uint32 *pixels = capture->pixels;
    assert((pixels[270 * 1920 + 528] & 0xffffff) == 0xff0000);
    assert((pixels[270 * 1920 + 1392] & 0xffffff) == 0x00ff00);
    assert((pixels[810 * 1920 + 528] & 0xffffff) == 0x0000ff);
    assert((pixels[810 * 1920 + 1392] & 0xffffff) == 0xffffff);
    assert((pixels[540 * 1920 + 95] & 0xffffff) == 0);
    assert((pixels[1920 * 1079 + 1392] & 0xffffff) == 0xffffff);
    video.source = (SDL_Rect){0};
    assert(PortMaster_PresentFrame(&video, frame->pixels, frame->pitch) == 0);
    assert(video.destination.x == 0 && video.destination.y == 0 && video.destination.w == 1920 && video.destination.h == 1080);
    assert(SDL_RenderReadPixels(video.renderer, NULL, capture->format->format, capture->pixels, capture->pitch) == 0);
    assert((pixels[10 * 1920 + 10] & 0xffffff) == 0xff);
    assert((pixels[550 * 1920 + 970] & 0xfefefe) == 0xfefefe);
    video.source = (SDL_Rect){1900,0,640,480};
    assert(PortMaster_RefreshVideo(&video) != 0);
    video.source = (SDL_Rect){0};
    SDL_FreeSurface(frame);
    SDL_FreeSurface(capture);
    PortMaster_CloseVideo(&video);
    int widths[] = {800,1280};
    int heights[] = {480,720};
    for (int i=0;i<2;++i) {
        video.requested_layout="custom";
        assert(PortMaster_OpenVideo(&video,"Layout matrix",widths[i],heights[i])==0);
        SDL_SetWindowFullscreen(video.window,0);
        SDL_SetWindowSize(video.window,1920,1080);
        SDL_PumpEvents();
        video.source=(SDL_Rect){(widths[i]-640)/2,0,640,480};
        assert(PortMaster_RefreshVideo(&video)==0);
        assert(video.destination.w==1440 && video.destination.h==1080);
        int x,y;
        assert(PortMaster_MapWindow(&video,960,540,&x,&y) && x==widths[i]/2 && y==240);
        video.source=(SDL_Rect){0};
        assert(PortMaster_RefreshVideo(&video)==0);
        assert(video.width==widths[i] && video.height==heights[i]);
        assert(video.destination.w==(i==0?1800:1920) && video.destination.h==1080);
        PortMaster_CloseVideo(&video);
    }
    SDL_Surface *hidpi = SDL_CreateRGBSurfaceWithFormat(0,1920,1080,32,SDL_PIXELFORMAT_ARGB8888);
    assert(hidpi);
    video.window=SDL_CreateWindow("HiDPI UI",0,0,960,540,0);
    video.renderer=SDL_CreateSoftwareRenderer(hidpi);
    video.width=1920; video.height=1080;
    video.source=(SDL_Rect){640,0,640,480};
    int x,y;
    assert(PortMaster_MapWindow(&video,480,270,&x,&y) && x==960 && y==240);
    assert(PortMaster_MapWindow(&video,120,0,&x,&y) && x==640 && y==0);
    assert(!PortMaster_MapWindow(&video,119,270,&x,&y));
    video.source=(SDL_Rect){0};
    assert(PortMaster_MapWindow(&video,480,270,&x,&y) && x==960 && y==540);
    PortMaster_CloseVideo(&video);
    SDL_FreeSurface(hidpi);
    SDL_Quit();
    puts("PASS menu/movie source scaling, input offsets, letterboxes, invalid bounds and unchanged 1920x1080 game frame");
    return 0;
}
