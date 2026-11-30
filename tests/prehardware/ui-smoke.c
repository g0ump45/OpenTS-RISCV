#define _GNU_SOURCE
#include <SDL.h>
#include <dlfcn.h>
#include <stdio.h>

static unsigned frames;
static int saw_menu, saw_restored;

int SDL_RenderCopy(SDL_Renderer *renderer, SDL_Texture *texture, const SDL_Rect *source, const SDL_Rect *destination)
{
    static int (*copy)(SDL_Renderer *, SDL_Texture *, const SDL_Rect *, const SDL_Rect *);
    if (!copy) copy = dlsym(RTLD_NEXT,"SDL_RenderCopy");
    if (frames == 31 && source && destination)
        fprintf(stderr,"[UI source] %d,%d %dx%d -> %d,%d %dx%d\n",source->x,source->y,source->w,source->h,
            destination->x,destination->y,destination->w,destination->h);
    int tw=0,th=0;
    SDL_QueryTexture(texture,NULL,NULL,&tw,&th);
    if(frames>=22 && frames<48 && tw==640 && th==480) saw_menu=1;
    if(frames>=70 && tw==1920 && th==1080) saw_restored=1;
    return copy(renderer,texture,source,destination);
}

int SDL_UpdateTexture(SDL_Texture *texture, const SDL_Rect *rectangle, const void *pixels, int pitch)
{
    static int (*update)(SDL_Texture *, const SDL_Rect *, const void *, int);
    if (!update) update = dlsym(RTLD_NEXT,"SDL_UpdateTexture");
    int width,height;
    SDL_QueryTexture(texture,NULL,NULL,&width,&height);
    if (frames == 31 && width == 1920 && height == 1080) {
        SDL_Surface *surface=SDL_CreateRGBSurfaceWithFormatFrom((void *)pixels,width,height,16,pitch,SDL_PIXELFORMAT_RGB565);
        if(surface) { SDL_SaveBMP(surface,"menu-raw.bmp"); SDL_FreeSurface(surface); }
    }
    return update(texture,rectangle,pixels,pitch);
}

static void click_ui(SDL_Renderer *renderer, unsigned frame, int x, int y)
{
    int width, height;
    SDL_GetRendererOutputSize(renderer, &width, &height);
    int scaled_width = SDL_min(width, height * 640 / 480);
    int scaled_height = SDL_min(height, width * 480 / 640);
    SDL_Window *window = SDL_GetWindowFromID(1);
    int window_width, window_height;
    SDL_GetWindowSize(window, &window_width, &window_height);
    SDL_Event event = {0};
    event.type = (frame & 1) ? SDL_MOUSEBUTTONUP : SDL_MOUSEBUTTONDOWN;
    event.button.windowID = 1;
    event.button.button = SDL_BUTTON_LEFT;
    event.button.x = ((width - scaled_width) / 2 + x * scaled_width / 640) * window_width / width;
    event.button.y = ((height - scaled_height) / 2 + y * scaled_height / 480) * window_height / height;
    SDL_PushEvent(&event);
}

void SDL_RenderPresent(SDL_Renderer *renderer)
{
    static void (*present)(SDL_Renderer *);
    if (!present) present = dlsym(RTLD_NEXT, "SDL_RenderPresent");
    ++frames;
    present(renderer);
    if (frames == 1) fprintf(stderr, "[UI smoke] First frame\n");
    SDL_Window *window = SDL_GetWindowFromID(1);
    if (frames == 2 && window) {
        SDL_SetWindowFullscreen(window, 0);
        SDL_SetWindowSize(window, 640, 360);
    }
    if (frames == 8) {
        SDL_Event wheel = {0};
        wheel.type = SDL_MOUSEWHEEL;
        wheel.wheel.windowID = 1;
        wheel.wheel.y = 1;
        SDL_PushEvent(&wheel);
    }
    if (frames == 20 || frames == 21 || frames == 48 || frames == 49 || frames == 54 || frames == 55 || frames == 60 || frames == 61) {
        SDL_Event event = {0};
        event.type = (frames & 1) ? SDL_KEYUP : SDL_KEYDOWN;
        event.key.windowID = 1;
        event.key.keysym.sym = SDLK_ESCAPE;
        SDL_PushEvent(&event);
    }
    if (frames == 24 || frames == 25) click_ui(renderer, frames, 320, 145);
    if (frames == 28 || frames == 29) click_ui(renderer, frames, 427, 369);
    if (frames == 34 || frames == 35) click_ui(renderer, frames, 427, 269);
    if (frames == 40 || frames == 41) click_ui(renderer, frames, 465, 365);
    if (frames == 12 || frames == 32 || frames == 38 || frames == 70) {
        int width, height;
        SDL_GetRendererOutputSize(renderer, &width, &height);
        SDL_Surface *surface = SDL_CreateRGBSurfaceWithFormat(0, width, height, 32, SDL_PIXELFORMAT_ARGB8888);
        if (surface) {
            if (!SDL_RenderReadPixels(renderer, NULL, surface->format->format, surface->pixels, surface->pitch)) {
                SDL_SaveBMP(surface, frames == 12 ? "game-before.bmp" : frames == 32 ? "menu-1080.bmp" :
                    frames == 38 ? "custom-1080.bmp" : "game-after.bmp");
                fprintf(stderr, "[UI smoke] Captured frame %u %dx%d\n", frames, width, height);
            }
            SDL_FreeSurface(surface);
        }
    }
    if (frames == 80) {
        fprintf(stderr, "%s menu=%d restored=%d\n", saw_menu && saw_restored ? "LAB_UI_PASS" : "LAB_UI_FAIL", saw_menu, saw_restored);
        SDL_Event quit = {.type = SDL_QUIT};
        SDL_PushEvent(&quit);
        fprintf(stderr, "[UI smoke] 80 frames; quit queued\n");
    }
}
