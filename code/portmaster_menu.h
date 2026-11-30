#pragma once

#include <string>
#include <vector>

int PortMaster_Choose_Campaign(std::vector<std::string> const & names);
int PortMaster_Game_Options();
bool PortMaster_Has_Saved_Games();
bool PortMaster_Load_Game();
bool PortMaster_Skirmish();
void PortMaster_Main_Options();
bool PortMaster_Network(bool internet);
void PortMaster_Show_Network_Error();
void PortMaster_Group_Menu();
