#include <SDL.h>
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>
int main(void)
{
    assert(SDL_Init(SDL_INIT_EVENTS|SDL_INIT_GAMECONTROLLER)==0);
    SDL_Event event={0};
    event.type=SDL_CONTROLLERBUTTONDOWN; event.cbutton.which=1729; event.cbutton.button=SDL_CONTROLLER_BUTTON_START; event.cbutton.state=SDL_PRESSED;
    assert(SDL_PushEvent(&event)==1);
    event.type=SDL_CONTROLLERAXISMOTION; event.caxis.which=1729; event.caxis.axis=SDL_CONTROLLER_AXIS_LEFTX; event.caxis.value=-20000;
    assert(SDL_PushEvent(&event)==1);
    event.type=SDL_CONTROLLERBUTTONUP; event.cbutton.which=1729; event.cbutton.button=SDL_CONTROLLER_BUTTON_START; event.cbutton.state=SDL_RELEASED;
    assert(SDL_PushEvent(&event)==1);
    int down=0,up=0,axis=0;
    while(SDL_PollEvent(&event)) {
        if(event.type==SDL_CONTROLLERBUTTONDOWN && event.cbutton.which==1729 && event.cbutton.button==SDL_CONTROLLER_BUTTON_START) down++;
        if(event.type==SDL_CONTROLLERBUTTONUP && event.cbutton.which==1729 && event.cbutton.button==SDL_CONTROLLER_BUTTON_START) up++;
        if(event.type==SDL_CONTROLLERAXISMOTION && event.caxis.which==1729 && event.caxis.value==-20000) axis++;
    }
    assert(down==1 && up==1 && axis==1);
    SDL_Quit();
    puts("PASS synthetic controller button/axis event queue; device mapping and engine actions are separate coverage");
    return 0;
}
