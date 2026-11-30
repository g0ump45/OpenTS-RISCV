#include <SDL.h>
#include <dlfcn.h>
#include <stdio.h>

/* Test-only interposer; never included in tester packages. */
void SDL_RenderPresent(SDL_Renderer *renderer)
{
    static void (*present)(SDL_Renderer *);
    static unsigned frames;
    if (!present) present = dlsym(RTLD_NEXT, "SDL_RenderPresent");
    if (!present) { fprintf(stderr, "SMOKE_FAIL: missing SDL_RenderPresent\n"); return; }
    present(renderer);
    if (++frames == 120) {
        SDL_Event quit = {.type = SDL_QUIT};
        fprintf(stderr, "SMOKE: presented 120 frames; quit queued=%d\n", SDL_PushEvent(&quit));
    }
}
