// SPDX-License-Identifier: GPL-3.0-or-later
#include "always.h"

#include "dbgprint.h"
#include "netdlg.h"
#include "netdlg2.h"
#include "ownrdraw.h"
#include "windlg.h"
#include "winfix.h"

COLORREF ODColorText = RGB(255, 255, 255);
unsigned short ODRComponentMask = 0xf800;
unsigned short ODGComponentMask = 0x07e0;
unsigned short ODBComponentMask = 0x001f;

// Win32 resource dialogs are unavailable on the SDL frontend.
namespace OwnerDraw {
CellData::CellData() : type(INVALID), color(-1), surf(nullptr), pingtime(-1) {}

HWND Begin_Dialog(int id, DLGPROC)
{
	DebugString("Win32 dialog %d is unavailable on the handheld.\n", id);
	return nullptr;
}

void Display_Dialog(HWND) {}
bool Dialog_Message_Handler() { return true; }
void End_Dialog(HWND) {}
INT_PTR Default_Dialog_Proc(HWND, UINT, WPARAM, LPARAM) { return FALSE; }
void Draw_Item(LPDRAWITEMSTRUCT) {}
bool Subclass_Dialog(HWND, LPARAM) { return false; }
void Draw_Dialog_Back(HWND) {}
int Capture_Mouse() { return 0; }
int Release_Mouse() { return 0; }
int Move_Dialog(HWND, int, int) { return 0; }

HWND Custom_Message_Box(char const *, char const *, bool *cancelled)
{
	if (cancelled) {
		*cancelled = true;
	}
	return nullptr;
}

void Set_Custom_Message_Box_Text(HWND, LPCSTR text)
{
	if (text) {
		DebugString("%s\n", text);
	}
}
}

bool WS_Destroy_Dialog(HWND, int) { return false; }
HWND WS_Create_Dialog(HINSTANCE, int id, HWND, DLGPROC proc, BOOL)
{
	return OwnerDraw::Begin_Dialog(id, proc);
}
HWND WS_Top_Window() { return nullptr; }
HWND WS_Find_Dialog(int) { return nullptr; }
HWND WS_Next_Lower_Dialog(HWND) { return nullptr; }
int WS_Wait_Dialog(HWND, bool (*)(), bool, bool) { return IDCANCEL; }
int WS_Top_Window_ID() { return 0; }
HFONT WS_Get_Font(HDC, char const *, int, int, int) { return nullptr; }

void Center_Window_Within_Window(HWND) {}
void Center_Window_Within_Window(HWND, HWND) {}
bool On_WM_MOVING(HWND, WPARAM, LPARAM) { return false; }
BOOL On_WM_CONTEXTMENU(WPARAM) { return FALSE; }
BOOL On_WM_HELP(LPARAM) { return FALSE; }
void On_WM_NCDESTROY(HWND) {}

int OD_Draw_Text(COLORREF, HFONT, Rect const &, char const *, int, int, int, Surface *) { return 0; }
int OD_Draw_Text_Remap(Surface &, char const *, Rect const &, char const *, COLORREF, int, int) { return 0; }
bool Delete_Files_Older_Than(char const *, char const *, unsigned) { return false; }

// The handheld menu only exposes offline sessions.
bool Process_Global_Packet(GlobalPacketType *, IPXAddressClass *) { return false; }
bool Net2Init_Network() { return false; }
bool Net2Remote_Connect() { return false; }
void Net2EncodeGameopt(char *out, int size)
{
	if (out && size > 0) {
		out[0] = '\0';
	}
}
unsigned int Compute_Name_CRC(char *) { return 0; }
void Net2SetAccept(char *, int) {}
int Net2SetHouseAndColor(char *, int, int) { return 0; }
int Net2GetAccept(char *) { return 0; }
void Net2DisplayUsers() {}
bool Net2Callback() { return false; }
