#include <SDL.h>
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>

int main(void)
{
    assert(SDL_Init(SDL_INIT_GAMECONTROLLER | SDL_INIT_EVENTS)==0);
    int index=SDL_JoystickAttachVirtual(SDL_JOYSTICK_TYPE_GAMECONTROLLER,6,15,0);
    if(index<0) {
        printf("UNSUPPORTED virtual joystick backend: %s\n",SDL_GetError());
        SDL_Quit();
        return 77;
    }
    char guid[33],mapping[512];
    SDL_JoystickGetGUIDString(SDL_JoystickGetDeviceGUID(index),guid,sizeof(guid));
    SDL_snprintf(mapping,sizeof(mapping),"%s,OpenTS Lab,a:b0,b:b1,x:b2,y:b3,back:b4,start:b6,leftshoulder:b9,rightshoulder:b10,leftx:a0,lefty:a1,rightx:a2,righty:a3,lefttrigger:a4,righttrigger:a5,platform:Linux,",guid);
    assert(SDL_GameControllerAddMapping(mapping)>=0);
    SDL_GameController *controller=SDL_GameControllerOpen(index);
    assert(controller);
    SDL_Joystick *joy=SDL_GameControllerGetJoystick(controller);
    assert(SDL_JoystickSetVirtualButton(joy,0,1)==0);
    assert(SDL_JoystickSetVirtualButton(joy,6,1)==0);
    assert(SDL_JoystickSetVirtualAxis(joy,0,-20000)==0);
    SDL_JoystickUpdate(); SDL_PumpEvents();
    assert(SDL_GameControllerGetButton(controller,SDL_CONTROLLER_BUTTON_A)==1);
    assert(SDL_GameControllerGetButton(controller,SDL_CONTROLLER_BUTTON_START)==1);
    assert(SDL_GameControllerGetAxis(controller,SDL_CONTROLLER_AXIS_LEFTX)==-20000);
    int buttons=0,axes=0;
    SDL_Event event;
    while(SDL_PollEvent(&event)) {
        if(event.type==SDL_CONTROLLERBUTTONDOWN) buttons++;
        if(event.type==SDL_CONTROLLERAXISMOTION) axes++;
    }
    assert(buttons>=2 && axes>=1);
    assert(SDL_JoystickSetVirtualButton(joy,0,0)==0);
    assert(SDL_JoystickSetVirtualButton(joy,6,0)==0);
    assert(SDL_JoystickSetVirtualAxis(joy,0,0)==0);
    SDL_JoystickUpdate();
    assert(SDL_GameControllerGetButton(controller,SDL_CONTROLLER_BUTTON_A)==0);
    assert(SDL_GameControllerGetAxis(controller,SDL_CONTROLLER_AXIS_LEFTX)==0);
    SDL_GameControllerClose(controller);
    assert(SDL_JoystickDetachVirtual(index)==0);
    SDL_Quit();
    puts("PASS virtual controller mapping, button press/release, analog movement/neutral, event delivery and disconnect");
    return 0;
}
