// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

enum class PortMasterPresentationMode { Game, MenuCentered, MenuTop, Movie };

struct PortMasterPresentation {
	PortMasterPresentationMode Mode = PortMasterPresentationMode::Game;
	int X = 0;
	int Y = 0;
	int Width = 0;
	int Height = 0;
};

class PortMasterPresentationScope {
	PortMasterPresentation Previous;
public:
	explicit PortMasterPresentationScope(PortMasterPresentationMode mode, int x = 0, int y = 0, int width = 0, int height = 0);
	~PortMasterPresentationScope();
	PortMasterPresentationScope(PortMasterPresentationScope const &) = delete;
	PortMasterPresentationScope & operator=(PortMasterPresentationScope const &) = delete;
};

bool PortMaster_Presentation_Is_Game();
void PortMaster_Presentation_Bounds(int & x, int & y, int & width, int & height);
