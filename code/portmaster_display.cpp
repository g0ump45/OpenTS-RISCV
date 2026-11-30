// SPDX-License-Identifier: GPL-3.0-or-later

#include "portmaster_display.h"
#include "gamedirs.h"

#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <string>

bool PortMaster_Valid_Display_Size(int width, int height)
{
	return width >= 640 && height >= 480 && width >= height && width <= 3840 && height <= 2400 &&
		static_cast<std::int64_t>(width) * height <= 8294400;
}

PortMasterDisplaySetting PortMaster_Load_Display()
{
	PortMasterDisplaySetting setting;
	std::ifstream input(User_File_Write_Name("display.cfg"));
	if (!input) return setting;
	std::string line, mode, extra;
	std::getline(input, line);
	std::istringstream values(line);
	values >> mode;
	if (mode == "safe") setting.Mode = PortMasterDisplayMode::Safe;
	else if (mode == "native") setting.Mode = PortMasterDisplayMode::Native;
	else if (mode == "custom" && (values >> setting.Width >> setting.Height) &&
		PortMaster_Valid_Display_Size(setting.Width, setting.Height)) setting.Mode = PortMasterDisplayMode::Custom;
	else if (mode != "auto") {
		std::fprintf(stderr, "OpenTS invalid display.cfg; using Auto.\n");
		return {};
	}
	if (values >> extra) {
		std::fprintf(stderr, "OpenTS unexpected display.cfg content; using Auto.\n");
		return {};
	}
	return setting;
}

bool PortMaster_Save_Display(PortMasterDisplaySetting const & setting)
{
	char const *mode = nullptr;
	switch (setting.Mode) {
	case PortMasterDisplayMode::Auto: mode = "auto"; break;
	case PortMasterDisplayMode::Safe: mode = "safe"; break;
	case PortMasterDisplayMode::Native: mode = "native"; break;
	case PortMasterDisplayMode::Custom:
		if (!PortMaster_Valid_Display_Size(setting.Width, setting.Height)) return false;
		mode = "custom";
		break;
	default: return false;
	}
	auto const path = User_File_Write_Name("display.cfg");
	auto const temporary = path + ".tmp";
	{
		std::ofstream output(temporary, std::ios::trunc);
		output << mode;
		if (setting.Mode == PortMasterDisplayMode::Custom) output << ' ' << setting.Width << ' ' << setting.Height;
		output << '\n';
		output.flush();
		if (!output) return false;
	}
	std::error_code error;
	std::filesystem::rename(temporary, path, error);
	return !error;
}
