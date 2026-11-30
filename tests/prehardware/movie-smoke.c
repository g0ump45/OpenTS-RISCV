#define _GNU_SOURCE
#include <SDL.h>
#include <dlfcn.h>
#include <stdio.h>
#include <unistd.h>
#include <assert.h>

static SDL_Rect MovieSource, MovieDestination;
static unsigned MovieFrames;
static int InMovie;

int SDL_RenderCopy(SDL_Renderer *renderer, SDL_Texture *texture, const SDL_Rect *source, const SDL_Rect *destination)
{
    static int (*copy)(SDL_Renderer *, SDL_Texture *, const SDL_Rect *, const SDL_Rect *);
    if (!copy) copy = dlsym(RTLD_NEXT, "SDL_RenderCopy");
    int width,height;
    Uint32 format;
    SDL_QueryTexture(texture,&format,NULL,&width,&height);
    if (destination && format==SDL_PIXELFORMAT_RGB565 && width>=160 && height>=100) {
        InMovie = width <= 800 && height <= 600 && height != 480;
        if (InMovie) { MovieSource = source ? *source : (SDL_Rect){0,0,width,height}; MovieDestination = *destination; }
    }
    return copy(renderer, texture, source, destination);
}

void SDL_RenderPresent(SDL_Renderer *renderer)
{
    static void (*present)(SDL_Renderer *);
    static unsigned frames;
    if (!present) present = dlsym(RTLD_NEXT, "SDL_RenderPresent");
    ++frames;
    present(renderer);
    if (MovieFrames>=31 && !InMovie) {
        fprintf(stderr,"[Movie smoke] PASS actual movie scaling, skip, and return to menu\n");
        _exit(0);
    }
    SDL_Window *window = SDL_GetWindowFromID(1);
    if (frames == 1 && window) {
        SDL_SetWindowFullscreen(window, 0);
        SDL_SetWindowSize(window, 640, 360);
    }
    if (InMovie) {
        ++MovieFrames;
        if (MovieFrames == 10) {
            fprintf(stderr, "[Movie smoke] source=%d,%d %dx%d destination=%d,%d %dx%d\n", MovieSource.x,
                MovieSource.y, MovieSource.w, MovieSource.h, MovieDestination.x, MovieDestination.y,
                MovieDestination.w, MovieDestination.h);
            int width, height;
            SDL_GetRendererOutputSize(renderer, &width, &height);
            assert(MovieSource.w==640 && MovieSource.h==400);
            assert(MovieDestination.x>=0 && MovieDestination.y>=0);
            assert(MovieDestination.x+MovieDestination.w<=width && MovieDestination.y+MovieDestination.h<=height);
            assert(SDL_abs(MovieDestination.w*400-MovieDestination.h*640)<=640);
            SDL_Surface *capture = SDL_CreateRGBSurfaceWithFormat(0,width,height,32,SDL_PIXELFORMAT_ARGB8888);
            if (capture) {
                if (!SDL_RenderReadPixels(renderer,NULL,capture->format->format,capture->pixels,capture->pitch))
                    SDL_SaveBMP(capture,"movie-playback.bmp");
                SDL_FreeSurface(capture);
            }
        }
        if (MovieFrames == 30 || MovieFrames == 31) {
            SDL_Event key = {0};
            key.type = MovieFrames == 30 ? SDL_KEYDOWN : SDL_KEYUP;
            key.key.windowID = 1;
            key.key.keysym.sym = SDLK_ESCAPE;
            SDL_PushEvent(&key);
        }
    }
    if (frames == 200) {
        SDL_Event quit = {.type = SDL_QUIT};
        SDL_PushEvent(&quit);
        fprintf(stderr,"[Movie smoke] 200 frames; quit queued, movie frames=%u\n",MovieFrames);
    }
}
