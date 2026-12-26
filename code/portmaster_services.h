// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <string>
std::string PortMaster_Service(std::string const& operation, std::string const& value = {});
void PortMaster_Init_Services(char const* executable);
#ifdef OPENTS_PREHARDWARE_TESTS
int PortMaster_Lab_Services();
#endif
