#include <SDL.h>
#include <dlfcn.h>
#include <stdio.h>

static void push_key(SDL_Keycode code,int down)
{
    SDL_Event event={0};
    event.type=down?SDL_KEYDOWN:SDL_KEYUP;
    event.key.windowID=1;
    event.key.state=down?SDL_PRESSED:SDL_RELEASED;
    event.key.keysym.sym=code;
    SDL_PushEvent(&event);
}

/* Test-only interposer; never included in tester packages. */
void SDL_RenderPresent(SDL_Renderer *renderer)
{
    static void (*present)(SDL_Renderer *);
    static unsigned frames;
    static unsigned limit=120;
    if (!present) present = dlsym(RTLD_NEXT, "SDL_RenderPresent");
    if (!present) { fprintf(stderr, "SMOKE_FAIL: missing SDL_RenderPresent\n"); return; }
    if (!frames) {
        char const *requested=SDL_getenv("OPENTS_LAB_FRAME_LIMIT");
        if(requested && SDL_atoi(requested)>0) limit=(unsigned)SDL_atoi(requested);
        SDL_Window *window=SDL_GetWindowFromID(1);
        if(window && SDL_getenv("OPENTS_LAB_SMALL_WINDOW")) {
            SDL_SetWindowFullscreen(window,0);
            SDL_SetWindowSize(window,640,360);
        }
    }
    present(renderer);
    if(SDL_getenv("OPENTS_LAB_SAVE_TEST") && SDL_atoi(SDL_getenv("OPENTS_LAB_SAVE_TEST"))) {
        if(frames==12 || frames==13) { push_key(SDLK_F5,frames==12); fprintf(stderr,"LAB live-save key injected\n"); }
        if(frames==30 || frames==31) { push_key(SDLK_F9,frames==30); fprintf(stderr,"LAB live-load key injected\n"); }
    }
    if ((frames+1)%30==0) fprintf(stderr,"SMOKE progress: %u frames\n",frames+1);
    if (++frames == limit) {
        SDL_Event quit = {.type = SDL_QUIT};
        fprintf(stderr, "SMOKE: presented %u frames; quit queued=%d\n", limit, SDL_PushEvent(&quit));
    }
}
