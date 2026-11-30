// SPDX-License-Identifier: GPL-3.0-or-later

#pragma once

enum class PortMasterDisplayMode { Auto, Safe, Native, Custom };

struct PortMasterDisplaySetting {
	PortMasterDisplayMode Mode = PortMasterDisplayMode::Auto;
	int Width = 640;
	int Height = 480;
};

bool PortMaster_Valid_Display_Size(int width, int height);
PortMasterDisplaySetting PortMaster_Load_Display();
bool PortMaster_Save_Display(PortMasterDisplaySetting const & setting);
void PortMaster_Display_Size(int & width, int & height, int & drawable_width, int & drawable_height);
