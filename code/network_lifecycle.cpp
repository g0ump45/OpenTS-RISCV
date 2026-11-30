/*******************************************************************************
 *                                O P E N  T S
 *******************************************************************************
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright 2025 Electronic Arts Inc.
 * Copyright 2026 OpenTS contributors
 *
 * Contains material derived from Electronic Arts source code.
 * Modified by OpenTS contributors, 2026.
 * EA's GPLv3 Section 7 additional terms and supplemental warranty
 * disclaimers apply; see LICENSE.md.
 ******************************************************************************/

#include "always.h"

#include "netdlg.h"

#include "globals.h"
#include "ipxmgr.h"
#include "netglobal.h"
#include "queue.h"
#include "session.h"
#include "stimer.h"
#include "timer.h"
#include "wsproto.h"

#include <cstdio>

/***********************************************************************************************
 * Shutdown_Network -- shuts down network stuff                                                *
 *                                                                                             *
 * INPUT:                                                                                      *
 *      none.                                                                                  *
 *                                                                                             *
 * OUTPUT:                                                                                     *
 *      none.                                                                                  *
 *                                                                                             *
 * WARNINGS:                                                                                   *
 *      none.                                                                                  *
 *                                                                                             *
 * HISTORY:                                                                                    *
 *   02/14/1995 BR : Created.                                                                  *
 *=============================================================================================*/
void Shutdown_Network(void)
{
	//------------------------------------------------------------------------
	// If I was in a game, I'm not now, so clear the game name
	//------------------------------------------------------------------------
	Session.GameName[0] = 0;

	Ipx.Shutdown();

}


void Sign_Off_Match(void)
{
	if (Session.Players.Count() == 0) {
		return;
	}

	GlobalPacketType packet;
	NetGlobal::Initialize_Packet(packet, NET_SIGN_OFF);
	std::snprintf(packet.Name, sizeof(packet.Name), "%s", Session.Players[0]->Name);

	for (int index = 1; index < Session.Players.Count(); index++) {
		Ipx.Send_Global_Message(&packet, sizeof(packet), 1, &Session.Players[index]->Address);
		Ipx.Service();
	}

	CDTimerClass<SystemTimerClass> timer = TIMER_SECOND * 2;
	while (Ipx.Global_Num_Send() > 0 && timer > 0) {
		Ipx.Service();
	}
}
