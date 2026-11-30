#include <SDL.h>
#include <stdio.h>
int main(void)
{
    SDL_version v; SDL_GetVersion(&v);
    printf("SDL version %u.%u.%u\n",v.major,v.minor,v.patch);
    for(int i=0;i<SDL_GetNumVideoDrivers();i++) printf("Video driver: %s\n",SDL_GetVideoDriver(i));
    int video=SDL_Init(SDL_INIT_VIDEO);
    printf("Video init status=%d error=%s\n",video,SDL_GetError());
    SDL_Quit();
    int controller=SDL_Init(SDL_INIT_GAMECONTROLLER|SDL_INIT_EVENTS);
    printf("Controller init status=%d error=%s\n",controller,SDL_GetError());
    SDL_ClearError();
    int joystick=SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER,6,15,0);
    printf("Virtual joystick=%d error=%s\n",joystick,SDL_GetError());
    SDL_Quit();
    return 0;
}
