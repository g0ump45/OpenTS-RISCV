#ifndef OPENTS_PORTMASTER_VIDEO_H
#define OPENTS_PORTMASTER_VIDEO_H

#include <SDL.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct PortMasterVideo {
    SDL_Window *window;
    SDL_Renderer *renderer;
    SDL_Texture *texture;
    SDL_Texture *cursor_texture;
    int cursor_texture_width;
    int cursor_texture_height;
    int width;
    int height;
    SDL_bool cursor_visible;
    SDL_Point cursor;
    const void *ui_pixels;
    int ui_pitch, ui_count;
    SDL_Rect ui_rects[2];
    SDL_Texture *ui_texture;
    SDL_Rect zoom_source;
    SDL_Rect zoom_destination;
    SDL_Rect destination;
    SDL_Rect source;
    int output_width;
    int output_height;
    int window_width;
    int window_height;
    const char *requested_layout;
    SDL_Texture *presentation_texture;
    int presentation_width;
    int presentation_height;
} PortMasterVideo;

/* The caller initializes SDL and supplies a zero-initialized video object. */
int PortMaster_OpenVideo(PortMasterVideo *video, const char *title, int width, int height);
int PortMaster_RefreshVideo(PortMasterVideo *video);
SDL_bool PortMaster_MapWindow(PortMasterVideo *video, float x, float y, int *frame_x, int *frame_y);
int PortMaster_PresentFrame(PortMasterVideo *video, const void *pixels, int pitch);
int PortMaster_PresentFrameWithCursor(PortMasterVideo *video, const void *pixels, int pitch,
    const void *cursor_rgba, int cursor_pitch, const SDL_Rect *cursor_rect);
void PortMaster_CloseVideo(PortMasterVideo *video);

#ifdef __cplusplus
}
#endif

#endif
