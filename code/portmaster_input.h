#pragma once

#include "point.h"

void PortMaster_Open_Input();
void PortMaster_Poll_Input();
void PortMaster_Close_Input();
bool PortMaster_Quit_Requested();
bool PortMaster_Battlefield_Input_Active();
void PortMaster_Adjust_Zoom(int step);
bool PortMaster_Map_Window_To_Frame(float x, float y, int & frame_x, int & frame_y);
Point2D PortMaster_Battlefield_View_Size();
Point2D PortMaster_Pointer_To_Frame(Point2D point);
Point2D PortMaster_Pointer_From_Frame(Point2D point);

bool PortMaster_Key_Down(unsigned short key);
bool PortMaster_Caps_Lock();
enum PortMasterControlAction {
	PM_CONTROL_LEFT_CLICK, PM_CONTROL_RIGHT_CLICK, PM_CONTROL_GROUPS, PM_CONTROL_OPTIONS,
	PM_CONTROL_SELECT_TYPE, PM_CONTROL_ATTACK_MOVE, PM_CONTROL_ZOOM_OUT, PM_CONTROL_ZOOM_IN,
	PM_CONTROL_PLACE_READY_BUILDING, PM_CONTROL_ALL_UNITS, PM_CONTROL_SCATTER,
	PM_CONTROL_COUNT
};
void PortMaster_Begin_Button_Capture(int action);
void PortMaster_Cancel_Button_Capture();
int PortMaster_Captured_Button();
int PortMaster_Control_Button(int action);
bool PortMaster_Save_Controls();
int PortMaster_Cursor_Speed();
void PortMaster_Adjust_Cursor_Speed(int delta);
const char * PortMaster_Button_Name(int button);
void PortMaster_Set_Name_Entry(bool active);
int PortMaster_Name_Entry_Letter();
bool PortMaster_Name_Entry_Active();
int PortMaster_Take_Name_Entry_Key();
