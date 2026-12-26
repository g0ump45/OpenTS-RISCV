#include "video.h"
#include <stdio.h>
static Uint16 frame[640*480];
static Uint32 cursor[48*48];
int main(void) {
    PortMasterVideo v={0};
    if(SDL_Init(SDL_INIT_VIDEO)||PortMaster_OpenVideo(&v,"cursor test",640,480)) {puts(SDL_GetError()); return 2;}
    v.ui_pixels=frame; v.ui_pitch=1280; v.ui_count=1;
    v.ui_rects[0]=(SDL_Rect){35,35,72,40};
    SDL_Texture *originalUI=NULL;
    for(int i=0;i<256;++i) {
        int n=(i%2)?32:48;
        SDL_Rect r={50,50,n,n};
        frame[640*40+40]=(Uint16)i;
        if(PortMaster_PresentFrameWithCursor(&v,frame,1280,cursor,n*4,&r)) {
            printf("frame %d failed: %s\n",i,SDL_GetError());return 1;
        }
        if(!i)originalUI=v.ui_texture;
        if(v.ui_texture!=originalUI)return 4;
        if(!v.ui_texture||v.cursor_texture_width!=n)return 3;
    }
    PortMaster_CloseVideo(&v);SDL_Quit();
    puts("PASS 256 cursor changes with active UI");
    return 0;
}
