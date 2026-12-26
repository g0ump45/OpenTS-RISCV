// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <SDL.h>
void PortMaster_Handle_Touch(SDL_TouchFingerEvent const&, unsigned type);
void PortMaster_Service_Touch();
void PortMaster_Cancel_Touch();
bool PortMaster_Touch_Left_Down();
bool PortMaster_Touch_Pointer_Active();
bool PortMaster_Touch_Held();
void PortMaster_Use_Mouse_Pointer();
double PortMaster_Get_Zoom();
void PortMaster_Set_Zoom(double);
