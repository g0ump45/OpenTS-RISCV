#include "portmaster_display.h"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>
#include <unistd.h>

std::filesystem::path TestDirectory;
std::string User_File_Write_Name(char const * name) { return (TestDirectory / name).string(); }

int main()
{
    TestDirectory = std::filesystem::path("/tmp") / ("opents-display-settings-" + std::to_string(getpid()));
    assert(std::filesystem::create_directory(TestDirectory));
    assert(PortMaster_Load_Display().Mode == PortMasterDisplayMode::Auto);
    for (auto mode : {PortMasterDisplayMode::Auto, PortMasterDisplayMode::Safe, PortMasterDisplayMode::Native, PortMasterDisplayMode::Custom}) {
        assert(PortMaster_Save_Display({mode, 1280, 720}));
        auto const setting = PortMaster_Load_Display();
        assert(setting.Mode == mode);
        if (mode == PortMasterDisplayMode::Custom) assert(setting.Width == 1280 && setting.Height == 720);
    }
    assert(PortMaster_Valid_Display_Size(640, 480));
    assert(PortMaster_Valid_Display_Size(3840, 2160));
    assert(!PortMaster_Valid_Display_Size(3840, 2400));
    assert(!PortMaster_Valid_Display_Size(480, 800));
    assert(!PortMaster_Save_Display({PortMasterDisplayMode::Custom, 0, 0}));
    assert(PortMaster_Load_Display().Width == 1280);
    for (auto const * invalid : {"custom 0 0", "custom 9999999999999999999 720", "custom 640 480 extra", "garbage", "safe extra"}) {
        std::ofstream(User_File_Write_Name("display.cfg")) << invalid << '\n';
        assert(PortMaster_Load_Display().Mode == PortMasterDisplayMode::Auto);
    }
    assert(PortMaster_Save_Display({PortMasterDisplayMode::Safe}));
    assert(std::filesystem::create_directory(TestDirectory / "display.cfg.tmp"));
    assert(!PortMaster_Save_Display({PortMasterDisplayMode::Native}));
    assert(PortMaster_Load_Display().Mode == PortMasterDisplayMode::Safe);
    std::filesystem::remove_all(TestDirectory);
    std::cout << "PASS display configuration round trips, validation, corrupt-file fallback and failed-save preservation\n";
}
