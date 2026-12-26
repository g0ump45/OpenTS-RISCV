/*******************************************************************************
 *                                O P E N  T S
 *******************************************************************************
 * SPDX-License-Identifier: GPL-3.0-or-later
 ******************************************************************************/

#include "always.h"
#include "tactical_controls.h"
#include "portmaster_touch.h"
#include <cmath>
#include "video.h"

#include "_keyboar.h"
#include "_surface.h"
#include "_rect.h"
#include "_map.h"
#include "_convert.h"
#include "draw.h"
#include "shapeset.h"
#include "mouse.h"
#include "dbgprint.h"
#include "dsurface.h"
#include "globals.h"
#include "keyboard.h"
#include "misc.h"
#include "portmaster_input.h"
#include "portmaster_display.h"
#include "portmaster_presentation.h"
#include "rect.h"
#include "../platform/portmaster/video.h"

#include <memory>
#include <vector>

int VideoModeWidth = 0;
int VideoModeHeight = 0;

namespace {
int FrameWidth = 640;
int FrameHeight = 480;
PortMasterVideo Presenter{};
VideoScaleInfo ScaleInfo{};
bool FrameDirty = false;
std::unique_ptr<DSurface> CursorSurface;
std::vector<uint8_t> CursorFrameRGBA;
SDL_Rect CursorOverlayRect{};
double ZoomLevel = 1.0;
PortMasterPresentation Presentation;

Rect Zoom_Crop()
{
	if (ZoomLevel == 1.0 || !ScenarioActive || !TacticalActive || TacticalRect.Width <= 0 || TacticalRect.Height <= 0)
		return Rect(0, 0, 0, 0);
	int const width = int(TacticalRect.Width / ZoomLevel);
	int const height = int(TacticalRect.Height / ZoomLevel);
	return Rect(TacticalRect.X + (TacticalRect.Width - width) / 2,
		TacticalRect.Y + (TacticalRect.Height - height) / 2, width, height);
}

Rect Battlefield_Crop()
{
	return Presentation.Mode == PortMasterPresentationMode::Game && PortMaster_Battlefield_Input_Active()
		? Zoom_Crop() : Rect(0, 0, 0, 0);
}

Point2D Map_Pointer(Point2D point, Rect const & from, Rect const & to)
{
	if (!from.Is_Point_Within(point)) return point;
	return Point2D(to.X + (point.X - from.X) * to.Width / from.Width,
		to.Y + (point.Y - from.Y) * to.Height / from.Height);
}
Uint32 LastPresent = 0;
unsigned PresentInterval = 16;
Uint32 LastPresentError = 0;
bool PresentErrorLogged = false;
bool LogFrameTiming = false;
Uint32 FrameWindowStart = 0;
unsigned PresentedFrames = 0;
unsigned LongFrameGaps = 0;
Uint32 MaxFrameGap = 0;

void Record_Frame_Timing(Uint32 now)
{
	if (!LogFrameTiming || !ScenarioActive) {
		FrameWindowStart = 0;
		return;
	}
	if (FrameWindowStart == 0) {
		FrameWindowStart = now;
		PresentedFrames = 0;
		LongFrameGaps = 0;
		MaxFrameGap = 0;
		return;
	}

	Uint32 const gap = now - LastPresent;
	++PresentedFrames;
	LongFrameGaps += gap > 33;
	MaxFrameGap = std::max(MaxFrameGap, gap);
	if (now - FrameWindowStart >= 5000) {
		DebugString("PortMaster frame timing: %u presents in %u ms, %u gaps over 33 ms, longest %u ms.\n",
			PresentedFrames, now - FrameWindowStart, LongFrameGaps, MaxFrameGap);
		FrameWindowStart = now;
		PresentedFrames = 0;
		LongFrameGaps = 0;
		MaxFrameGap = 0;
	}
}

}

bool Video_Init(NativeWindow const &, int, int, int refreshrate)
{
	auto const setting = PortMaster_Load_Display();
	FrameWidth = setting.Mode == PortMasterDisplayMode::Custom ? setting.Width : 640;
	FrameHeight = setting.Mode == PortMasterDisplayMode::Custom ? setting.Height : 480;
	char const * layouts[] = {"auto", "safe", "native", "custom"};
	Presenter.requested_layout = layouts[static_cast<int>(setting.Mode)];
	if (PortMaster_OpenVideo(&Presenter, "OpenTS-A", FrameWidth, FrameHeight) != 0) {
		DebugString("SDL video initialization failed: %s\n", SDL_GetError());
		return false;
	}

	SDL_ShowCursor(SDL_DISABLE);
	LogFrameTiming = SDL_getenv("OPENTS_FRAME_TIMING") != nullptr;
	FrameWidth = Presenter.width;
	FrameHeight = Presenter.height;
	VideoModeWidth = FrameWidth;
	VideoModeHeight = FrameHeight;
	int width = FrameWidth;
	int height = FrameHeight;
	SDL_GetRendererOutputSize(Presenter.renderer, &width, &height);
	Video_On_Resize(width, height);
	Video_Set_Refresh_Rate(refreshrate);
	PortMaster_Open_Input();
	return true;
}

void Video_Shutdown()
{
	if (Presenter.window) {
		PortMaster_Close_Input();
	}
	PortMaster_CloseVideo(&Presenter);
	FrameDirty = false;
	LastPresent = 0;
}

bool Video_Set_Mode(int width, int height)
{
	return Presenter.texture && width == FrameWidth && height == FrameHeight;
}

void Video_On_Resize(int width, int height)
{
	if (!Presenter.renderer || PortMaster_RefreshVideo(&Presenter) != 0) return;
	width = Presenter.output_width;
	height = Presenter.output_height;
	auto const & dest = Presenter.destination;
	ScaleInfo = {FrameWidth, FrameHeight, width, height, dest.x, dest.y, dest.w, dest.h,
		static_cast<float>(dest.w) / FrameWidth, static_cast<float>(dest.h) / FrameHeight};
	Video_Mark_Dirty();
}

bool PortMaster_Map_Window_To_Frame(float x, float y, int & frame_x, int & frame_y)
{
	return PortMaster_MapWindow(&Presenter, x, y, &frame_x, &frame_y) == SDL_TRUE;
}

void Video_Set_Refresh_Rate(int refreshrate)
{
	PresentInterval = 1000U / static_cast<unsigned>(refreshrate > 0 ? refreshrate : 60);
}

void Video_Mark_Dirty()
{
	FrameDirty = true;
}

void PortMaster_Adjust_Zoom(int step)
{
	Point2D const cursor = PortMaster_Pointer_To_Frame(Keyboard->Get_Mouse_Position());
	ZoomLevel = std::clamp(ZoomLevel + step*0.5, 1.0, 3.0);
	Point2D const adjusted = PortMaster_Pointer_From_Frame(cursor);
	Keyboard->Set_Mouse_Position(adjusted.X, adjusted.Y);
	Map.Flag_To_Redraw(GS_REDRAW_ALL);
	DebugString("PortMaster battlefield zoom: %d%%.\n", int(ZoomLevel*100));
	Video_Mark_Dirty();
}

Point2D PortMaster_Battlefield_View_Size()
{
	Rect const crop = Battlefield_Crop();
	return crop.Is_Valid() ? Point2D(crop.Width, crop.Height) : Point2D(TacticalRect.Width, TacticalRect.Height);
}

Point2D PortMaster_Pointer_To_Frame(Point2D point)
{
	Rect const crop = Battlefield_Crop();
	return crop.Is_Valid() ? Map_Pointer(point, crop, TacticalRect) : point;
}

Point2D PortMaster_Pointer_From_Frame(Point2D point)
{
	Rect const crop = Battlefield_Crop();
	return crop.Is_Valid() ? Map_Pointer(point, TacticalRect, crop) : point;
}

void Video_Present()
{
	if (!Presenter.texture || !VisibleSurface) {
		return;
	}

	auto *surface = static_cast<DSurface *>(VisibleSurface);
	if (surface->Get_Width() != FrameWidth || surface->Get_Height() != FrameHeight) {
		if (!PresentErrorLogged) DebugString("PortMaster surface mismatch: %dx%d, expected %dx%d.\n",
			surface->Get_Width(), surface->Get_Height(), FrameWidth, FrameHeight);
		PresentErrorLogged = true;
		return;
	}

	Video_On_Resize(0, 0);
	Rect const crop = Battlefield_Crop();
	Presenter.zoom_source = {crop.X, crop.Y, crop.Width, crop.Height};
	Presenter.zoom_destination = {
		ScaleInfo.DestX + TacticalRect.X * ScaleInfo.DestWidth / FrameWidth,
		ScaleInfo.DestY + TacticalRect.Y * ScaleInfo.DestHeight / FrameHeight,
		TacticalRect.Width * ScaleInfo.DestWidth / FrameWidth,
		TacticalRect.Height * ScaleInfo.DestHeight / FrameHeight};
	Presenter.destination = {ScaleInfo.DestX, ScaleInfo.DestY, ScaleInfo.DestWidth, ScaleInfo.DestHeight};
    Presenter.ui_count=PortMaster_Presentation_Is_Game()&&touch_shortcuts::menuDepth.load()==0?touch_shortcuts::overlayCount:0;
    Presenter.ui_pixels=touch_shortcuts::overlayPixels;
    Presenter.ui_pitch=touch_shortcuts::overlayPitch;
    for(int i=0;i<Presenter.ui_count;++i){auto rect=touch_shortcuts::overlayRects[i];Presenter.ui_rects[i]={rect.x,rect.y,rect.w,rect.h};}
	Presenter.cursor_visible = SDL_FALSE;
	void const *cursor_rgba = nullptr;
	int cursor_pitch = 0;
	SDL_Rect const *cursor_rect = nullptr;
	if (Presentation.Mode != PortMasterPresentationMode::Movie && Keyboard && MouseClass::MouseShapes && MouseDrawer) {
		int const frame = Map.PortMaster_Current_Cursor_Frame();
		Rect const shape = MouseClass::MouseShapes->Get_Rect(frame);
		if (shape.Is_Valid()) {
			Point2D const cursor = PortMaster_Pointer_To_Frame(Keyboard->Get_Mouse_Position());
			Presenter.cursor = {cursor.X, cursor.Y};
			if (!CursorSurface || CursorSurface->Get_Width() != shape.Width || CursorSurface->Get_Height() != shape.Height)
				CursorSurface = std::make_unique<DSurface>(shape.Width, shape.Height);
			CursorSurface->Fill(0);
			Point2D const hotspot = Map.PortMaster_Current_Cursor_Hotspot();
			Draw_Shape(*CursorSurface, *MouseDrawer, MouseClass::MouseShapes, frame,
				Point2D(-shape.X, -shape.Y), CursorSurface->Get_Rect());
			CursorFrameRGBA.resize(static_cast<size_t>(shape.Width) * shape.Height * 4);
			auto const *cursor_data = static_cast<uint16_t const *>(CursorSurface->Get_Buffer());
			int const cursor_stride = CursorSurface->Stride() / 2;
			for (int y = 0; y < shape.Height; ++y) {
				for (int x = 0; x < shape.Width; ++x) {
					uint16_t const pixel = cursor_data[y * cursor_stride + x];
					uint8_t *rgba = CursorFrameRGBA.data() + (static_cast<size_t>(y) * shape.Width + x) * 4;
					uint8_t const red5 = static_cast<uint8_t>((pixel >> 11) & 0x1f);
					uint8_t const green6 = static_cast<uint8_t>((pixel >> 5) & 0x3f);
					uint8_t const blue5 = static_cast<uint8_t>(pixel & 0x1f);
					rgba[0] = static_cast<uint8_t>((red5 << 3) | (red5 >> 2));
					rgba[1] = static_cast<uint8_t>((green6 << 2) | (green6 >> 4));
					rgba[2] = static_cast<uint8_t>((blue5 << 3) | (blue5 >> 2));
					rgba[3] = pixel ? 255 : 0;
				}
			}
			CursorOverlayRect = {cursor.X - hotspot.X + shape.X, cursor.Y - hotspot.Y + shape.Y,
				shape.Width, shape.Height};
			cursor_rgba = CursorFrameRGBA.data();
			cursor_pitch = shape.Width * 4;
			cursor_rect = &CursorOverlayRect;
		}
	}

	if (PortMaster_PresentFrameWithCursor(&Presenter, surface->Get_Buffer(), surface->Stride(),
		cursor_rgba, cursor_pitch, cursor_rect) == 0) {
		Uint32 const now = SDL_GetTicks();
		Record_Frame_Timing(now);
		LastPresent = now;
		FrameDirty = false;
		PresentErrorLogged = false;
	} else {
		Uint32 const now = SDL_GetTicks();
		if (!PresentErrorLogged || now - LastPresentError >= 5000) {
			DebugString("PortMaster present failed: %s\n", SDL_GetError());
			LastPresentError = now;
			PresentErrorLogged = true;
		}
	}
}

void Video_Present_If_Dirty()
{
	if (Presenter.renderer) {
		int width = 0, height = 0;
		if (SDL_GetRendererOutputSize(Presenter.renderer, &width, &height) == 0 &&
			(width != ScaleInfo.DrawableWidth || height != ScaleInfo.DrawableHeight)) Video_On_Resize(width, height);
	}
	if (FrameDirty && SDL_GetTicks() - LastPresent >= PresentInterval) {
		Video_Present();
	}
}

VideoScaleInfo const & Video_Get_Scale_Info()
{
	return ScaleInfo;
}

int * EnumDisplayModes(int minwidth, int minheight, int maxwidth, int maxheight)
{
	if (FrameWidth < minwidth || FrameWidth > maxwidth ||
		FrameHeight < minheight || FrameHeight > maxheight) {
		return nullptr;
	}

	return new int[] {FrameWidth, FrameHeight, 0, 0};
}

void PortMaster_Display_Size(int & width, int & height, int & drawable_width, int & drawable_height)
{
	width = FrameWidth;
	height = FrameHeight;
	PortMaster_RefreshVideo(&Presenter);
	drawable_width = Presenter.output_width;
	drawable_height = Presenter.output_height;
}

namespace {
void Set_Presentation(PortMasterPresentation const & presentation)
{
	SDL_Rect const previous_source = Presenter.source.w > 0 ? Presenter.source : SDL_Rect{0, 0, FrameWidth, FrameHeight};
	SDL_Rect const previous_destination = Presenter.destination;
	Point2D point = Keyboard ? Keyboard->Get_Mouse_Position() : Point2D(0, 0);
	Rect const zoom = Zoom_Crop();
	if (Presentation.Mode == PortMasterPresentationMode::Game && zoom.Is_Valid())
		point = Map_Pointer(point, zoom, TacticalRect);
	double const screen_x = previous_destination.x + double(point.X - previous_source.x) * previous_destination.w / previous_source.w;
	double const screen_y = previous_destination.y + double(point.Y - previous_source.y) * previous_destination.h / previous_source.h;
	Presentation = presentation;
	if (presentation.Mode == PortMasterPresentationMode::Game) Presenter.source = {};
	else if (presentation.Mode == PortMasterPresentationMode::Movie) {
		SDL_Rect const frame = {0, 0, FrameWidth, FrameHeight};
		SDL_Rect const movie = {presentation.X, presentation.Y, presentation.Width, presentation.Height};
		if (!SDL_IntersectRect(&frame, &movie, &Presenter.source)) Presenter.source = {};
	} else {
		Presenter.source = {std::max(0, (FrameWidth - 640) / 2),
			presentation.Mode == PortMasterPresentationMode::MenuCentered ? std::max(0, (FrameHeight - 480) / 2) : 0,
			std::min(640, FrameWidth), std::min(480, FrameHeight)};
	}
	Video_On_Resize(0, 0);
	SDL_Rect const source = Presenter.source.w > 0 ? Presenter.source : SDL_Rect{0, 0, FrameWidth, FrameHeight};
	SDL_Rect const destination = Presenter.destination;
	if (Keyboard && destination.w > 0 && destination.h > 0) {
		point.X = source.x + std::clamp(int((screen_x - destination.x) * source.w / destination.w), 0, source.w - 1);
		point.Y = source.y + std::clamp(int((screen_y - destination.y) * source.h / destination.h), 0, source.h - 1);
		if (presentation.Mode == PortMasterPresentationMode::Game && zoom.Is_Valid())
			point = Map_Pointer(point, TacticalRect, zoom);
		Keyboard->Set_Mouse_Position(point.X, point.Y);
	}
	DebugString("PortMaster presentation: mode=%d source=%d,%d %dx%d game=%dx%d.\n",
		int(presentation.Mode), source.x, source.y, source.w, source.h, FrameWidth, FrameHeight);
}
}

PortMasterPresentationScope::PortMasterPresentationScope(PortMasterPresentationMode mode, int x, int y, int width, int height) :
	Previous(Presentation)
{
	Set_Presentation({mode, x, y, width, height});
}

PortMasterPresentationScope::~PortMasterPresentationScope()
{
	Set_Presentation(Previous);
}

bool PortMaster_Presentation_Is_Game()
{
	return Presentation.Mode == PortMasterPresentationMode::Game;
}

void PortMaster_Presentation_Bounds(int & x, int & y, int & width, int & height)
{
	SDL_Rect const source = Presenter.source.w > 0 ? Presenter.source : SDL_Rect{0, 0, FrameWidth, FrameHeight};
	x = source.x; y = source.y; width = source.w; height = source.h;
}

double PortMaster_Get_Zoom(){return ZoomLevel;}
void PortMaster_Set_Zoom(double value){if(!std::isfinite(value))return;ZoomLevel=std::clamp(value,1.0,3.0);Map.Flag_To_Redraw(GS_REDRAW_ALL);Video_Mark_Dirty();}
