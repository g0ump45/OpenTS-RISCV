#include "video.h"
#include <math.h>

static SDL_Rect Frame_Source(const PortMasterVideo *video)
{
    return video->source.w || video->source.h ? video->source : (SDL_Rect){0, 0, video->width, video->height};
}

int PortMaster_RefreshVideo(PortMasterVideo *video)
{
    int width = 0, height = 0, window_width = 0, window_height = 0;
    if (!video->renderer || SDL_GetRendererOutputSize(video->renderer, &width, &height) != 0 ||
        width <= 0 || height <= 0) return -1;
    SDL_GetWindowSize(video->window, &window_width, &window_height);
    SDL_Rect source = Frame_Source(video);
    if (source.x < 0 || source.y < 0 || source.w <= 0 || source.h <= 0 ||
        (Sint64)source.x + source.w > video->width || (Sint64)source.y + source.h > video->height)
        return SDL_SetError("Invalid presentation source");
    SDL_Rect destination = {0, 0, width, height};
    if ((Sint64)width * source.h > (Sint64)height * source.w)
        destination.w = SDL_max(1, (int)((Sint64)height * source.w / source.h));
    else
        destination.h = SDL_max(1, (int)((Sint64)width * source.h / source.w));
    destination.x = (width - destination.w) / 2;
    destination.y = (height - destination.h) / 2;
    /* Keep renderer coordinates in drawable pixels; input is converted explicitly. */
    if (SDL_RenderSetViewport(video->renderer, NULL) != 0 ||
        SDL_RenderSetClipRect(video->renderer, NULL) != 0 ||
        SDL_RenderSetScale(video->renderer, 1.0f, 1.0f) != 0) return -1;
    if (width != video->output_width || height != video->output_height ||
        window_width != video->window_width || window_height != video->window_height) {
        SDL_Rect viewport;
        SDL_RenderGetViewport(video->renderer, &viewport);
        SDL_Log("OpenTS display update: window=%dx%d drawable=%dx%d viewport=%d,%d %dx%d frame=%dx%d dest=%d,%d %dx%d flags=0x%x",
            window_width, window_height, width, height, viewport.x, viewport.y, viewport.w, viewport.h,
            video->width, video->height, destination.x, destination.y, destination.w, destination.h,
            SDL_GetWindowFlags(video->window));
    }
    video->output_width = width;
    video->output_height = height;
    video->window_width = window_width;
    video->window_height = window_height;
    video->destination = destination;
    return 0;
}

SDL_bool PortMaster_MapWindow(PortMasterVideo *video, float x, float y, int *frame_x, int *frame_y)
{
    if (PortMaster_RefreshVideo(video) != 0 || video->window_width <= 0 || video->window_height <= 0 ||
        !isfinite(x) || !isfinite(y)) return SDL_FALSE;
    double dx = (double)x * video->output_width / video->window_width - video->destination.x;
    double dy = (double)y * video->output_height / video->window_height - video->destination.y;
    if (dx < 0 || dy < 0 || dx >= video->destination.w || dy >= video->destination.h) return SDL_FALSE;
    SDL_Rect source = Frame_Source(video);
    *frame_x = source.x + SDL_min(source.w - 1, (int)(dx * source.w / video->destination.w));
    *frame_y = source.y + SDL_min(source.h - 1, (int)(dy * source.h / video->destination.h));
    return SDL_TRUE;
}

int PortMaster_OpenVideo(PortMasterVideo *video, const char *title, int width, int height)
{
    if (width <= 0 || width > 3840 || height <= 0 || height > 2400 || (Sint64)width * height > 8294400)
        return SDL_SetError("Invalid framebuffer size");
    SDL_version version;
    SDL_GetVersion(&version);
    SDL_Log("OpenTS display-test 20261129-ui1 SDL=%u.%u.%u driver=%s requested=%dx%d",
        version.major, version.minor, version.patch, SDL_GetCurrentVideoDriver(), width, height);
    SDL_SetHint(SDL_HINT_RENDER_SCALE_QUALITY, "linear");
    video->window = SDL_CreateWindow(title, SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
        width, height, SDL_WINDOW_FULLSCREEN_DESKTOP | SDL_WINDOW_ALLOW_HIGHDPI | SDL_WINDOW_RESIZABLE);
    if (!video->window) {
        SDL_Log("OpenTS fullscreen creation failed: %s; trying display-size borderless window", SDL_GetError());
        SDL_Rect bounds = {0, 0, width, height};
        SDL_GetDisplayBounds(0, &bounds);
        video->window = SDL_CreateWindow(title, bounds.x, bounds.y, bounds.w, bounds.h,
            SDL_WINDOW_BORDERLESS | SDL_WINDOW_ALLOW_HIGHDPI | SDL_WINDOW_RESIZABLE);
    }
    if (!video->window) return -1;
    /* Compositors may configure fullscreen after creation; never cancel a pending request. */
    for (int attempt = 0; attempt < 25; ++attempt) {
        SDL_PumpEvents();
        SDL_Delay(10);
    }
    video->renderer = SDL_CreateRenderer(video->window, -1, 0);
    if (!video->renderer) {
        SDL_Log("OpenTS renderer failed: %s; trying software", SDL_GetError());
        video->renderer = SDL_CreateRenderer(video->window, -1, SDL_RENDERER_SOFTWARE);
    }
    if (!video->renderer) goto failure;
    int output_width = 0, output_height = 0;
    if (SDL_GetRendererOutputSize(video->renderer, &output_width, &output_height) != 0 ||
        output_width <= 0 || output_height <= 0) goto failure;
    SDL_Rect bounds = {0};
    int display = SDL_GetWindowDisplayIndex(video->window);
    if (display >= 0) SDL_GetDisplayBounds(display, &bounds);
    SDL_RendererInfo info;
    if (SDL_GetRendererInfo(video->renderer, &info) != 0) goto failure;
    SDL_Log("OpenTS renderer=%s flags=0x%x display=%d bounds=%d,%d %dx%d initial drawable=%dx%d",
        info.name, info.flags, display, bounds.x, bounds.y, bounds.w, bounds.h, output_width, output_height);
    const char *layout = SDL_getenv("OPENTS_LAYOUT");
    if (!layout || !*layout) layout = video->requested_layout;
    if (layout && SDL_strcmp(layout, "custom") != 0) {
        width = 640;
        height = 480;
    }
    SDL_Log("OpenTS requested layout=%s frame=%dx%d", layout ? layout : "auto", width, height);
    /* Display bounds are screen coordinates, used only for the startup aspect ratio. */
    int aspect_width = bounds.w > 0 ? bounds.w : output_width;
    int aspect_height = bounds.h > 0 ? bounds.h : output_height;
    if (layout && SDL_strcmp(layout, "native") == 0 && output_width >= 640 && output_height >= 480 &&
        output_width >= output_height && output_width <= 3840 && output_height <= 2400 &&
        (Sint64)output_width * output_height <= 8294400) {
        width = output_width;
        height = output_height;
    } else if (!layout || (SDL_strcmp(layout, "safe") != 0 && SDL_strcmp(layout, "custom") != 0)) {
        width = SDL_max(width, SDL_min(1920, (int)(((Sint64)height * aspect_width + aspect_height / 2) / aspect_height)));
    }
    video->texture = SDL_CreateTexture(video->renderer, SDL_PIXELFORMAT_RGB565,
        SDL_TEXTUREACCESS_STREAMING, width, height);
    if (!video->texture && (width != 640 || height != 480)) {
        SDL_Log("OpenTS adaptive texture failed: %s; trying 640x480", SDL_GetError());
        width = 640;
        height = 480;
        video->texture = SDL_CreateTexture(video->renderer, SDL_PIXELFORMAT_RGB565,
            SDL_TEXTUREACCESS_STREAMING, width, height);
    }
    if (!video->texture) goto failure;
    video->width = width;
    video->height = height;
    if (PortMaster_RefreshVideo(video) != 0) goto failure;
    return 0;
failure:
    SDL_Log("OpenTS video failed: %s", SDL_GetError());
    PortMaster_CloseVideo(video);
    return -1;
}

int PortMaster_PresentFrame(PortMasterVideo *video, const void *pixels, int pitch)
{
    return PortMaster_PresentFrameWithCursor(video, pixels, pitch, NULL, 0, NULL);
}


/* Tactical controls are composed after battlefield zoom, before the cursor. */
static int Present_Tactical_UI(PortMasterVideo *video, SDL_Rect source) {
    if (!video->ui_pixels || video->ui_count<=0) return 0;
    if (video->ui_pitch<video->width*2 || source.w<=0 || source.h<=0) return -1;
#ifdef OPENTS_PS4
    SDL_Surface *output=SDL_GetWindowSurface(video->window);
    SDL_Surface *ui=SDL_CreateRGBSurfaceWithFormatFrom((void*)video->ui_pixels,video->width,video->height,16,video->ui_pitch,SDL_PIXELFORMAT_RGB565);
    if(!output||!ui){if(ui)SDL_FreeSurface(ui);return -1;}
#else
    if(!video->ui_texture)video->ui_texture=SDL_CreateTexture(video->renderer,SDL_PIXELFORMAT_RGB565,SDL_TEXTUREACCESS_STREAMING,video->width,video->height);
    if(!video->ui_texture)return -1;
#endif
    int result=0;
    for(int i=0;i<video->ui_count&&i<2;i++){
        SDL_Rect rect=video->ui_rects[i];
        if(rect.x<0||rect.y<0||rect.w<=0||rect.h<=0||rect.x+rect.w>video->width||rect.y+rect.h>video->height)continue;
        SDL_Rect dest={video->destination.x+(rect.x-source.x)*video->destination.w/source.w,
            video->destination.y+(rect.y-source.y)*video->destination.h/source.h,
            SDL_max(1,rect.w*video->destination.w/source.w),SDL_max(1,rect.h*video->destination.h/source.h)};
#ifdef OPENTS_PS4
        if(SDL_BlitScaled(ui,&rect,output,&dest)){result=-1;break;}
#else
        const void* pixels=(const unsigned char*)video->ui_pixels+rect.y*video->ui_pitch+rect.x*2;
        if(SDL_UpdateTexture(video->ui_texture,&rect,pixels,video->ui_pitch)||SDL_RenderCopy(video->renderer,video->ui_texture,&rect,&dest)){result=-1;break;}
#endif
    }
#ifdef OPENTS_PS4
    SDL_FreeSurface(ui);
#endif
    return result;
}

int PortMaster_PresentFrameWithCursor(PortMasterVideo *video, const void *pixels, int pitch,
    const void *cursor_rgba, int cursor_pitch, const SDL_Rect *cursor_rect)
{
    if (!video->texture || !pixels || pitch < video->width * 2 ||
        (cursor_rgba && (!cursor_rect || cursor_rect->w <= 0 || cursor_rect->h <= 0 ||
            cursor_pitch < cursor_rect->w * 4))) {
        return SDL_SetError("Invalid RGB565 frame or RGBA cursor");
    }
    if (cursor_rgba && (!video->cursor_texture || video->cursor_texture_width != cursor_rect->w ||
        video->cursor_texture_height != cursor_rect->h)) {
        // Cursor dimensions do not affect the full-size UI texture. Keep it alive.
        if (video->cursor_texture) SDL_DestroyTexture(video->cursor_texture);
        video->cursor_texture = SDL_CreateTexture(video->renderer, SDL_PIXELFORMAT_RGBA32,
            SDL_TEXTUREACCESS_STREAMING, cursor_rect->w, cursor_rect->h);
        video->cursor_texture_width = cursor_rect->w;
        video->cursor_texture_height = cursor_rect->h;
        if (!video->cursor_texture || SDL_SetTextureBlendMode(video->cursor_texture, SDL_BLENDMODE_BLEND) != 0) {
            return -1;
        }
    }
    if (PortMaster_RefreshVideo(video) != 0) return -1;
    SDL_SetRenderDrawColor(video->renderer, 0, 0, 0, 255);
    SDL_Rect source = Frame_Source(video);
    SDL_bool const cropped = source.x != 0 || source.y != 0 || source.w != video->width || source.h != video->height;
    SDL_Texture *frame_texture = video->texture;
    const void *frame_pixels = pixels;
    if (cropped) {
        if (!video->presentation_texture || video->presentation_width != source.w || video->presentation_height != source.h) {
            if (video->presentation_texture) SDL_DestroyTexture(video->presentation_texture);
            video->presentation_texture = SDL_CreateTexture(video->renderer, SDL_PIXELFORMAT_RGB565,
                SDL_TEXTUREACCESS_STREAMING, source.w, source.h);
            video->presentation_width = source.w;
            video->presentation_height = source.h;
            if (!video->presentation_texture) return -1;
        }
        frame_texture = video->presentation_texture;
        frame_pixels = (const Uint8 *)pixels + (size_t)source.y * pitch + source.x * 2;
    }
    if (SDL_UpdateTexture(frame_texture, NULL, frame_pixels, pitch) != 0 ||
        (cursor_rgba && SDL_UpdateTexture(video->cursor_texture, NULL, cursor_rgba, cursor_pitch) != 0) ||
        SDL_RenderClear(video->renderer) != 0 ||
        SDL_RenderCopy(video->renderer, frame_texture, NULL,
            video->destination.w > 0 && video->destination.h > 0 ? &video->destination : NULL) != 0) return -1;
    if (!cropped && video->zoom_source.w > 0 &&
        SDL_RenderCopy(video->renderer, video->texture, &video->zoom_source, &video->zoom_destination) != 0) {
        return -1;
    }
    if (Present_Tactical_UI(video, source)) return -1;
    if (cursor_rgba) {
        SDL_Rect cursor_destination = {
            video->destination.x + (cursor_rect->x - source.x) * video->destination.w / source.w,
            video->destination.y + (cursor_rect->y - source.y) * video->destination.h / source.h,
            SDL_max(1, cursor_rect->w * video->destination.w / source.w),
            SDL_max(1, cursor_rect->h * video->destination.h / source.h)};
        if (SDL_RenderSetClipRect(video->renderer, &video->destination) != 0 ||
            SDL_RenderCopy(video->renderer, video->cursor_texture, NULL, &cursor_destination) != 0 ||
            SDL_RenderSetClipRect(video->renderer, NULL) != 0) return -1;
    }
    SDL_RenderPresent(video->renderer);
    return 0;
}

void PortMaster_CloseVideo(PortMasterVideo *video)
{
    if (video->ui_texture) SDL_DestroyTexture(video->ui_texture);
    if (video->cursor_texture) SDL_DestroyTexture(video->cursor_texture);
    if (video->presentation_texture) SDL_DestroyTexture(video->presentation_texture);
    if (video->texture) SDL_DestroyTexture(video->texture);
    if (video->renderer) SDL_DestroyRenderer(video->renderer);
    if (video->window) SDL_DestroyWindow(video->window);
    SDL_zero(*video);
}
