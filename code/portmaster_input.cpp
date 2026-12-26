/*******************************************************************************
 *                                O P E N  T S
 *******************************************************************************
 * SPDX-License-Identifier: GPL-3.0-or-later
 ******************************************************************************/

#include "always.h"
#include "tactical_controls.h"
#include "route_toolbar.h"
#include "portmaster_input.h"
#include "android_lan_game.h"
#include "portmaster_menu.h"
#include "portmaster_presentation.h"

#include "_keyboar.h"
#include "_rect.h"
#include "_tactica.h"
#include "_map.h"
#include "dbgprint.h"
#include "globals.h"
#include "init.h"
#include "movies.h"
#include "tactical.h"
#include "keyboard.h"
#include "video.h"
#include "gamedirs.h"
#include "sidebar.h"
#include "android_controls.h"
#include "android_shortcuts.h"
#include "portmaster_touch.h"
#include "android_options.h"
#include "special.hh"

#include <SDL.h>

namespace {
SDL_GameController *Controller = nullptr;
SDL_JoystickID ControllerId = -1;
Uint32 LastMove = 0;
bool LeftHeld = false;
bool RightHeld = false;
bool QuitRequested = false;
bool KeysHeld[256]{};
bool CapsLock=false;
bool ChatPressed=false;
int ControlButtons[PM_CONTROL_COUNT] = {SDL_CONTROLLER_BUTTON_A, SDL_CONTROLLER_BUTTON_B,
	SDL_CONTROLLER_BUTTON_BACK, SDL_CONTROLLER_BUTTON_START, SDL_CONTROLLER_BUTTON_X,
	SDL_CONTROLLER_BUTTON_Y, SDL_CONTROLLER_BUTTON_LEFTSHOULDER, SDL_CONTROLLER_BUTTON_RIGHTSHOULDER, -1, -1, -1};
int CursorSpeed = 6;
int CaptureAction = -1;
int CapturedButton = -1;
bool ControlsLoaded = false;
bool NameEntryActive = false;
int NameEntryLetter = 0;
int NameEntryPendingKey = 0;
SDL_FingerID ActiveFinger = -1;
constexpr int RawJoystickButtonCount = 256;

void Load_Controls()
{
	if (ControlsLoaded) return;
	ControlsLoaded = true;
	FILE *file = std::fopen(User_File_Write_Name("PORTMASTER-CONTROLS.cfg").c_str(), "r");
	if (!file) return;
	int version = 0, values[PM_CONTROL_COUNT]{};
	bool valid = std::fscanf(file, "%d", &version) == 1 && (version >= 1 && version <= 3);
	for (int i = 0; i < (version == 1 ? 8 : version == 2 ? 9 : PM_CONTROL_COUNT); ++i)
		valid = valid && std::fscanf(file, "%d", &values[i]) == 1;
	int speed = CursorSpeed;
	valid = valid && std::fscanf(file, "%d", &speed) == 1;
	std::fclose(file);
	if (!valid) return;
	for (int i = 0; i < (version == 1 ? 8 : version == 2 ? 9 : PM_CONTROL_COUNT); ++i)
		if (values[i] == -1 || (values[i] >= 0 && values[i] < SDL_CONTROLLER_BUTTON_MAX + RawJoystickButtonCount)) ControlButtons[i] = values[i];
	for (int i = 0; i < PM_CONTROL_COUNT; ++i) {
		if (ControlButtons[i] < 0) continue;
		for (int earlier = 0; earlier < i; ++earlier) {
			if (ControlButtons[earlier] == ControlButtons[i]) {
				ControlButtons[i] = -1;
				break;
			}
		}
	}
	CursorSpeed = std::clamp(speed, 1, 16);
}

unsigned short Virtual_Key(SDL_Keycode key)
{
	if (key >= SDLK_a && key <= SDLK_z) return 'A' + key - SDLK_a;
	if (key >= SDLK_0 && key <= SDLK_9) return '0' + key - SDLK_0;
	if (key >= SDLK_F1 && key <= SDLK_F12) return VK_F1 + key - SDLK_F1;
	switch (key) {
		case SDLK_MINUS:return 0xbd;case SDLK_EQUALS:return 0xbb;
        case SDLK_LEFTBRACKET:return 0xdb;case SDLK_RIGHTBRACKET:return 0xdd;
        case SDLK_BACKSLASH:return 0xdc;case SDLK_SEMICOLON:return 0xba;
        case SDLK_QUOTE:return 0xde;case SDLK_COMMA:return 0xbc;case SDLK_PERIOD:return 0xbe;
        case SDLK_SLASH:return 0xbf;case SDLK_BACKQUOTE:return 0xc0;
        case SDLK_KP_0:return 0x60;case SDLK_KP_1:return 0x61;case SDLK_KP_2:return 0x62;
        case SDLK_KP_3:return 0x63;case SDLK_KP_4:return 0x64;case SDLK_KP_5:return 0x65;
        case SDLK_KP_6:return 0x66;case SDLK_KP_7:return 0x67;case SDLK_KP_8:return 0x68;case SDLK_KP_9:return 0x69;
        case SDLK_KP_PLUS:return 0x6b;case SDLK_KP_MINUS:return 0x6d;case SDLK_KP_MULTIPLY:return 0x6a;case SDLK_KP_DIVIDE:return 0x6f;case SDLK_KP_PERIOD:return 0x6e;
		case SDLK_ESCAPE: return VK_ESCAPE;
		case SDLK_SPACE: return VK_SPACE;
		case SDLK_BACKSPACE: return VK_BACK;
		case SDLK_TAB: return VK_TAB;
		case SDLK_RETURN: case SDLK_KP_ENTER: return VK_RETURN;
		case SDLK_LEFT: return VK_LEFT;
		case SDLK_RIGHT: return VK_RIGHT;
		case SDLK_UP: return VK_UP;
		case SDLK_DOWN: return VK_DOWN;
		case SDLK_HOME: return VK_HOME;
		case SDLK_END: return VK_END;
		case SDLK_PAGEUP: return VK_PRIOR;
		case SDLK_PAGEDOWN: return VK_NEXT;
		case SDLK_INSERT: return VK_INSERT;
		case SDLK_DELETE: return VK_DELETE;
		case SDLK_LSHIFT: return VK_SHIFT;
		case SDLK_RSHIFT: return VK_SHIFT;
		case SDLK_LCTRL: return VK_CONTROL;
		case SDLK_RCTRL: return VK_CONTROL;
		case SDLK_LALT: return VK_MENU;
		case SDLK_RALT: return VK_MENU;
		default: return 0;
	}
}

void Update_Keyboard(SDL_KeyboardEvent const & event)
{
	unsigned short key = Virtual_Key(event.keysym.sym);
	if (!Keyboard || !key) return;
	bool const pressed = event.type == SDL_KEYDOWN;
	KeysHeld[key] = pressed;
	auto const mods = event.keysym.mod;
    CapsLock=(mods&KMOD_CAPS)!=0;
	if (mods & KMOD_SHIFT) key |= WWKEY_SHIFT_BIT;
	if (mods & KMOD_CTRL) key |= WWKEY_CTRL_BIT;
	if (mods & KMOD_ALT) key |= WWKEY_ALT_BIT;
	if (!pressed) key |= WWKEY_RLS_BIT;
	Keyboard->Put(key);
}

void Set_Pointer_From_Frame(int x, int y)
{
    PortMaster_Use_Mouse_Pointer();
	if (!Keyboard) return;
	auto const & scale = Video_Get_Scale_Info();
	if (scale.GameWidth <= 0 || scale.GameHeight <= 0) return;
	int left, top, width, height;
	PortMaster_Presentation_Bounds(left, top, width, height);
	Point2D const point = PortMaster_Pointer_From_Frame(
		Point2D(std::clamp(x, left, left + width - 1), std::clamp(y, top, top + height - 1)));
	Keyboard->Set_Mouse_Position(point.X, point.Y);
	Video_Mark_Dirty();
}

bool Set_Pointer_From_Window(float x, float y)
{
	int frame_x = 0, frame_y = 0;
	if (!PortMaster_Map_Window_To_Frame(x, y, frame_x, frame_y)) return false;
	Set_Pointer_From_Frame(frame_x, frame_y);
	return true;
}

bool FieldInput(touch_shortcuts::Phase phase, int x,int y) {
    using touch_shortcuts::Phase;
    if(touch_shortcuts::menuDepth.load() || !ScenarioActive || !GameInFocus || Movie_Is_Playing())return false;
    auto& bar=route_ui::bar;
    static bool routeTouch=false;
    if(phase==Phase::Down)routeTouch=bar.visible&&Map.IsWaypointMode&&bar.down(x,y);
    if(routeTouch){
        if(phase==Phase::Up){bar.up(x,y);routeTouch=false;}
        if(phase==Phase::Extra||phase==Phase::Cancel){bar.pressed=route_ui::None;if(phase==Phase::Cancel)routeTouch=false;}
        return true;
    }
    if(field2::open||field2::line||field2::consume){
        using namespace field2;
        if(phase==Phase::Cancel||phase==Phase::Extra){reset();return true;}
        if(phase==Phase::Down){x0=x;field2::y0=y;drag=true;}
        x1=x;field2::y1=y;
        if(phase==Phase::Up){
            if(drag&&open){
                if(abs(x-cx)<34&&abs(y-cy)<18&&abs(x0-cx)<34&&abs(field2::y0-cy)<18)pending="@Visibility";
                for(int i=0;i<8;i++)if(abs(x-cx-dx[i])<35&&abs(y-cy-dy[i])<20)pending=orders[slots[i]];
            }else if(drag&&line&&abs(x1-x0)+abs(field2::y1-field2::y0)>16)pending="@Form";
            drag=open=line=consume=false;
        }
        return true;
    }
    return false;
}

void SendClick(unsigned short key, bool pressed, bool &held)
{
    static bool uiHeld=false;
    if(key==KN_RMOUSE&&pressed&&touch_shortcuts::panel.cancel_target())return;
    if(Keyboard && key==KN_LMOUSE && (pressed || uiHeld)){
        auto point=PortMaster_Pointer_To_Frame(Keyboard->Get_Mouse_Position());
        bool handled=FieldInput(pressed?touch_shortcuts::Phase::Down:touch_shortcuts::Phase::Up,point.X,point.Y) || touch_shortcuts::panel.touch(pressed?touch_shortcuts::Phase::Down:touch_shortcuts::Phase::Up,
            point.X,point.Y,std::int64_t(SDL_GetTicks())*1000000LL);
        if(!pressed)uiHeld=false;
        if(handled){uiHeld=pressed;Video_Mark_Dirty();return;}
    }

    if(Keyboard && key==KN_LMOUSE && !AndroidMenuActive.load()) {
        auto p=PortMaster_Pointer_To_Frame(Keyboard->Get_Mouse_Position());int chatX;
        bool over=Android_Match_Chat_Button(chatX)&&p.Y>=0&&p.Y<16&&p.X>=chatX&&p.X<chatX+64;
        if(pressed&&over){ChatPressed=true;return;}
        if(!pressed&&ChatPressed){ChatPressed=false;if(over)SpecialDialog=SDLG_CHAT;return;}
    }
	if(Keyboard && key==KN_LMOUSE && !AndroidMenuActive.load()) {
        auto p=PortMaster_Pointer_To_Frame(Keyboard->Get_Mouse_Position());
        if(touch_shortcuts::panel.touch(pressed?touch_shortcuts::Phase::Down:touch_shortcuts::Phase::Up,p.X,p.Y,SDL_GetTicks64()*1000000))return;
    }
    if (pressed == held || !Keyboard) {
		return;
	}

	Point2D const point = Keyboard->Get_Mouse_Position();
	if (Keyboard->Put_Mouse_Message(key, point.X, point.Y, !pressed)) {
		held = pressed;
		UINT const message = key == KN_LMOUSE
			? (pressed ? WM_LBUTTONDOWN : WM_LBUTTONUP)
			: (pressed ? WM_RBUTTONDOWN : WM_RBUTTONUP);
		Map.Message_Handler(nullptr, message, 0, MAKELPARAM(point.X, point.Y));
	}
}

void ReleaseClicks()
{
    field2::reset();route_ui::bar.hide();
	touch_shortcuts::panel.touch(touch_shortcuts::Phase::Cancel,0,0,0);
    ChatPressed=false;
	SendClick(KN_LMOUSE, false, LeftHeld);
	SendClick(KN_RMOUSE, false, RightHeld);
}

void FindController()
{
	SDL_JoystickEventState(SDL_ENABLE);
	SDL_GameControllerEventState(SDL_ENABLE);
	for (int index = 0; index < SDL_NumJoysticks(); ++index) {
		if (!SDL_IsGameController(index)) {
			continue;
		}
		Controller = SDL_GameControllerOpen(index);
		if (Controller) {
			ControllerId = SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(Controller));
			DebugString("PortMaster controller: %s\n", SDL_GameControllerName(Controller));
			return;
		}
	}
}

int AxisMovement(Sint16 value)
{
	return std::abs(static_cast<int>(value)) >= 8192 ? value / (16000 / CursorSpeed) : 0;
}

void MovePointer()
{
	Uint32 const now = SDL_GetTicks();
	if (!Controller || !Keyboard || now - LastMove < 16) {
		return;
	}
	LastMove = now;

	int const dx = AxisMovement(SDL_GameControllerGetAxis(Controller, SDL_CONTROLLER_AXIS_LEFTX)) +
		CursorSpeed * (SDL_GameControllerGetButton(Controller, SDL_CONTROLLER_BUTTON_DPAD_RIGHT) -
		     SDL_GameControllerGetButton(Controller, SDL_CONTROLLER_BUTTON_DPAD_LEFT));
	int const dy = AxisMovement(SDL_GameControllerGetAxis(Controller, SDL_CONTROLLER_AXIS_LEFTY)) +
		CursorSpeed * (SDL_GameControllerGetButton(Controller, SDL_CONTROLLER_BUTTON_DPAD_DOWN) -
		     SDL_GameControllerGetButton(Controller, SDL_CONTROLLER_BUTTON_DPAD_UP));

	auto const &scale = Video_Get_Scale_Info();
	if ((dx || dy) && scale.GameWidth > 0 && scale.GameHeight > 0) {
		Point2D const point = PortMaster_Pointer_To_Frame(Keyboard->Get_Mouse_Position());
		Set_Pointer_From_Frame(point.X + dx, point.Y + dy);
	}

	if (PortMaster_Battlefield_Input_Active() && !LeftHeld && !RightHeld) {
		int pan_x = AxisMovement(SDL_GameControllerGetAxis(Controller, SDL_CONTROLLER_AXIS_RIGHTX));
		int pan_y = AxisMovement(SDL_GameControllerGetAxis(Controller, SDL_CONTROLLER_AXIS_RIGHTY));
		if (pan_x) {
			int distance = std::abs(pan_x) * 2;
			Map.Scroll_Map(pan_x > 0 ? FACING_E : FACING_W, distance, true);
		}
		if (pan_y) {
			int distance = std::abs(pan_y) * 2;
			Map.Scroll_Map(pan_y > 0 ? FACING_S : FACING_N, distance, true);
		}
	}
}

constexpr int RawButtonBase = SDL_CONTROLLER_BUTTON_MAX;

bool Raw_Button_Is_Mapped(Uint8 button)
{
	if (!Controller) return false;
	for (int index = 0; index < SDL_CONTROLLER_BUTTON_MAX; ++index) {
		SDL_GameControllerButtonBind const bind = SDL_GameControllerGetBindForButton(
			Controller, static_cast<SDL_GameControllerButton>(index));
		if (bind.bindType == SDL_CONTROLLER_BINDTYPE_BUTTON && bind.value.button == button) return true;
	}
	return false;
}

void Handle_Button_Event(int button, bool pressed, bool &group_menu_open, bool &open_groups)
{
	if (!Keyboard) return;
	if (CaptureAction >= 0) {
		if (pressed) {
			for (int action = 0; action < PM_CONTROL_COUNT; ++action) {
				if (action != CaptureAction && ControlButtons[action] == button) ControlButtons[action] = -1;
			}
			ControlButtons[CaptureAction] = button;
			CapturedButton = button;
			CaptureAction = -1;
		}
		return;
	}
	if (NameEntryActive) {
		if (pressed) {
			switch (button) {
				case SDL_CONTROLLER_BUTTON_DPAD_LEFT: NameEntryLetter = (NameEntryLetter + 26) % 27; break;
				case SDL_CONTROLLER_BUTTON_DPAD_RIGHT: NameEntryLetter = (NameEntryLetter + 1) % 27; break;
				case SDL_CONTROLLER_BUTTON_DPAD_UP: NameEntryLetter = (NameEntryLetter + 13) % 27; break;
				case SDL_CONTROLLER_BUTTON_DPAD_DOWN: NameEntryLetter = (NameEntryLetter + 14) % 27; break;
				case SDL_CONTROLLER_BUTTON_A: NameEntryPendingKey = NameEntryLetter == 26 ? 32 : 'A' + NameEntryLetter; break;
				case SDL_CONTROLLER_BUTTON_B: NameEntryPendingKey = KN_BACKSPACE; break;
				default:
					if (button == ControlButtons[PM_CONTROL_OPTIONS]) NameEntryPendingKey = KN_RETURN;
					break;
			}
		}
		return;
	}
    if (button == ControlButtons[PM_CONTROL_OPTIONS]) {
		Keyboard->Put(pressed ? KN_ESC : KN_ESC | KN_RLSE_BIT);
		if (pressed) DebugString("PortMaster: Options button received (%d).\n", button);
		return;
	}
	if (button == ControlButtons[PM_CONTROL_LEFT_CLICK]) {
		SendClick(KN_LMOUSE, pressed, LeftHeld);
	} else if (button == ControlButtons[PM_CONTROL_RIGHT_CLICK] && !group_menu_open) {
		SendClick(KN_RMOUSE, pressed, RightHeld);
	} else if (button == ControlButtons[PM_CONTROL_GROUPS] ||
		(button == ControlButtons[PM_CONTROL_RIGHT_CLICK] && group_menu_open)) {
		if (pressed) {
			if (group_menu_open) Keyboard->Put(KN_ESC);
			else if (PortMaster_Battlefield_Input_Active() && !LeftHeld && !RightHeld) open_groups = true;
		}
	} else if (pressed && PortMaster_Battlefield_Input_Active() &&
		!LeftHeld && !RightHeld && !Map.PendingObjectPtr) {
		if (button == ControlButtons[PM_CONTROL_ALL_UNITS]) Execute_Command("AllUnits");
        else if (button == ControlButtons[PM_CONTROL_SCATTER]) Execute_Command("ScatterObject");
        else if (button == ControlButtons[PM_CONTROL_SELECT_TYPE]) {
			Execute_Command("SelectType");
		} else if (button == ControlButtons[PM_CONTROL_PLACE_READY_BUILDING]) {
			if (Map.Place_Ready_Building()) Video_Mark_Dirty();
		} else if (button == ControlButtons[PM_CONTROL_ATTACK_MOVE]) {
			Point2D const cursor = Keyboard->Get_Mouse_Position();
			if (TacticalRect.Is_Point_Within(cursor)) {
				Cell const cell = TacticalMap->Pixel_To_Cell(cursor);
				if (Map.In_Radar(cell)) Map.Active_Click(nullptr, cell, ACTION_PATROL_WAYPOINT);
			}
		} else if (button == ControlButtons[PM_CONTROL_ZOOM_OUT]) PortMaster_Adjust_Zoom(-1);
		else if (button == ControlButtons[PM_CONTROL_ZOOM_IN]) PortMaster_Adjust_Zoom(1);
	}
}
}

int PortMaster_Control_Button(int action) { Load_Controls(); return action >= 0 && action < PM_CONTROL_COUNT ? ControlButtons[action] : -1; }
int PortMaster_Captured_Button() { return CapturedButton; }
void PortMaster_Begin_Button_Capture(int action) { CaptureAction = action; CapturedButton = -1; }
void PortMaster_Cancel_Button_Capture() { CaptureAction = -1; }
int PortMaster_Cursor_Speed() { Load_Controls(); return CursorSpeed; }
void PortMaster_Adjust_Cursor_Speed(int delta) { Load_Controls(); CursorSpeed = std::clamp(CursorSpeed + delta, 1, 16); }
const char *PortMaster_Button_Name(int button)
{
	static const char *names[] = {"A", "B", "X", "Y", "Back", "Guide", "Start", "L3", "R3", "L1", "R1", "D-pad Up", "D-pad Down", "D-pad Left", "D-pad Right", "Misc", "Paddle 1", "Paddle 2", "Paddle 3", "Paddle 4", "Touchpad"};
	static char raw_name[32];
	if (button >= 0 && button < static_cast<int>(SDL_arraysize(names))) return names[button];
	if (button >= SDL_CONTROLLER_BUTTON_MAX && button < SDL_CONTROLLER_BUTTON_MAX + RawJoystickButtonCount) {
		std::snprintf(raw_name, sizeof(raw_name), "Button %d", button - SDL_CONTROLLER_BUTTON_MAX);
		return raw_name;
	}
	return button >= 0 ? "Other" : "Unassigned";
}
void PortMaster_Set_Name_Entry(bool active) { NameEntryActive = active; NameEntryLetter = 0; NameEntryPendingKey = 0; }
int PortMaster_Name_Entry_Letter() { return NameEntryLetter; }
bool PortMaster_Name_Entry_Active() { return NameEntryActive; }
int PortMaster_Take_Name_Entry_Key() { int key = NameEntryPendingKey; NameEntryPendingKey = 0; return key; }
bool PortMaster_Save_Controls()
{
	Load_Controls();
	std::string path = User_File_Write_Name("PORTMASTER-CONTROLS.cfg"), temporary = path + ".tmp";
	FILE *file = std::fopen(temporary.c_str(), "w");
	if (!file) return false;
	bool ok = std::fprintf(file, "3") > 0;
	for (int value : ControlButtons) ok = ok && std::fprintf(file, " %d", value) > 0;
	ok = ok && std::fprintf(file, " %d\n", CursorSpeed) > 0;
	bool closed = std::fclose(file) == 0;
	return ok && closed && std::rename(temporary.c_str(), path.c_str()) == 0;
}

bool PortMaster_Battlefield_Input_Active()
{
	return PortMaster_Presentation_Is_Game() && GameActive && ScenarioActive && TacticalActive && TacticalMap &&
		SpecialDialog == SDLG_NONE && !IgnoreInput && !Movie_Is_Playing();
}

bool PortMaster_Key_Down(unsigned short key)
{
	switch (key) {
		case KN_LMOUSE: return LeftHeld || PortMaster_Touch_Left_Down();
		case KN_RMOUSE: return RightHeld;
		default: return key < 256 && KeysHeld[key];
	}
}
bool PortMaster_Caps_Lock(){return CapsLock;}

void PortMaster_Open_Input()
{
	Load_Controls();
	SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "1");
	if (SDL_InitSubSystem(SDL_INIT_GAMECONTROLLER) == 0) {
		FindController();
		if (!Controller) {
			DebugString("PortMaster: no SDL game controller detected (%d joystick devices).\n", SDL_NumJoysticks());
		}
	}
}

static void CloseController()
{
	ReleaseClicks();
	if (Controller) {
		SDL_GameControllerClose(Controller);
		Controller = nullptr;
		ControllerId = -1;
	}
}

void PortMaster_Close_Input()
{
	CloseController();
	SDL_QuitSubSystem(SDL_INIT_GAMECONTROLLER);
}

bool PortMaster_Quit_Requested()
{
	return QuitRequested;
}

void PortMaster_Poll_Input()
{
    PortMaster_Service_Touch();
	static bool group_menu_open = false;
	bool open_groups = false;
	SDL_Event event;
	while (SDL_PollEvent(&event)) {
		switch (event.type) {
		case SDL_CONTROLLERDEVICEADDED:
			if (!Controller) {
				FindController();
			}
			break;
		case SDL_CONTROLLERDEVICEREMOVED:
			if (event.cdevice.which == ControllerId) {
				CloseController();
				FindController();
			}
			break;
		case SDL_CONTROLLERBUTTONDOWN:
		case SDL_CONTROLLERBUTTONUP:
			if (event.cbutton.which == ControllerId && Keyboard) {
				Handle_Button_Event(event.cbutton.button, event.type == SDL_CONTROLLERBUTTONDOWN,
					group_menu_open, open_groups);
			}
			break;
		case SDL_JOYBUTTONDOWN:
		case SDL_JOYBUTTONUP:
			if (event.jbutton.which == ControllerId && Keyboard && !Raw_Button_Is_Mapped(event.jbutton.button)) {
				Handle_Button_Event(RawButtonBase + event.jbutton.button,
					event.type == SDL_JOYBUTTONDOWN, group_menu_open, open_groups);
			}
			break;
		case SDL_KEYDOWN:
		case SDL_KEYUP:
			Update_Keyboard(event.key);
			break;
		case SDL_MOUSEWHEEL:
            if(ScenarioActive && !AndroidMenuActive.load() && PortMaster_Presentation_Is_Game()) {
                auto point=Keyboard->Get_Mouse_Position();int wheel=event.wheel.y;
                if(event.wheel.direction==SDL_MOUSEWHEEL_FLIPPED)wheel=-wheel;
                if(SidebarRect.Is_Point_Within(point))Map.Scroll(wheel>0,point.X>=SidebarRect.X+SidebarRect.Width/2?1:0);
                else if(TacticalRect.Is_Point_Within(point)&&wheel)PortMaster_Adjust_Zoom(wheel>0?1:-1);
            }
            break;
        case SDL_MOUSEMOTION:
			if (event.motion.which != SDL_TOUCH_MOUSEID)
				Set_Pointer_From_Window(event.motion.x, event.motion.y);
			break;
		case SDL_MOUSEBUTTONDOWN:
		case SDL_MOUSEBUTTONUP:
			if (event.button.which != SDL_TOUCH_MOUSEID) {
				bool const pressed = event.type == SDL_MOUSEBUTTONDOWN;
				bool const inside = Set_Pointer_From_Window(event.button.x, event.button.y);
				if (inside || !pressed) {
					if (event.button.button == SDL_BUTTON_LEFT) SendClick(KN_LMOUSE, pressed, LeftHeld);
					else if (event.button.button == SDL_BUTTON_RIGHT) SendClick(KN_RMOUSE, pressed, RightHeld);
				}
			}
			break;
        case SDL_FINGERDOWN:
        case SDL_FINGERMOTION:
        case SDL_FINGERUP:
            PortMaster_Handle_Touch(event.tfinger,event.type);
            break;
		case SDL_WINDOWEVENT:
			if (event.window.event == SDL_WINDOWEVENT_MINIMIZED) Android_LAN_Set_Foreground(false);
			if (event.window.event == SDL_WINDOWEVENT_RESTORED) Android_LAN_Set_Foreground(true);
			if (event.window.event == SDL_WINDOWEVENT_SIZE_CHANGED || event.window.event == SDL_WINDOWEVENT_RESIZED ||
				event.window.event == SDL_WINDOWEVENT_EXPOSED || event.window.event == SDL_WINDOWEVENT_RESTORED)
				Video_On_Resize(0, 0);
			if (event.window.event == SDL_WINDOWEVENT_FOCUS_LOST) {
                PortMaster_Cancel_Touch();
				ReleaseClicks();
				ActiveFinger = -1;
				std::fill_n(KeysHeld, 256, false);
			}
			break;
		case SDL_QUIT:
			QuitRequested = true;
			ReleaseClicks();
			GameActive = false;
			if (Keyboard) {
				Keyboard->Put(KN_ESC | KN_RLSE_BIT);
			}
			break;
		}
	}
	if (open_groups && PortMaster_Battlefield_Input_Active()) {
		group_menu_open = true;
		PortMaster_Group_Menu();
		group_menu_open = false;
	}
	MovePointer();
    if(Keyboard){auto p=PortMaster_Pointer_To_Frame(Keyboard->Get_Mouse_Position());
        if(!FieldInput(touch_shortcuts::Phase::Move,p.X,p.Y))touch_shortcuts::panel.touch(touch_shortcuts::Phase::Move,p.X,p.Y,std::int64_t(SDL_GetTicks())*1000000LL);}

	Video_Present_If_Dirty();
}
