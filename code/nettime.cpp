/*******************************************************************************
 *                                O P E N  T S
 *******************************************************************************
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright 2026 OpenTS contributors
 *
 * See LICENSE.md for applicable additional terms and warranty disclaimers.
 ******************************************************************************/


#include "nettime.h"

#ifdef OPENTS_PORTMASTER
#include <chrono>
#else
#include <windows.h>
#include <mmsystem.h>
#endif


namespace NetTiming
{
	namespace
	{
		class SystemMillisecondClock final : public MillisecondClock
		{
			public:
				Milliseconds Now(void) const override;
		};
	}


	/// <summary>Reads the system's wrapping millisecond clock.</summary>
	Milliseconds SystemMillisecondClock::Now(void) const
	{
#ifdef OPENTS_PORTMASTER
		auto const elapsed = std::chrono::steady_clock::now().time_since_epoch();
		return static_cast<Milliseconds>(std::chrono::duration_cast<std::chrono::milliseconds>(elapsed).count());
#else
		return(static_cast<Milliseconds>(::timeGetTime()));
#endif
	}


	/// <summary>Returns the process-wide network clock.</summary>
	MillisecondClock const & Default_Clock(void)
	{
		static SystemMillisecondClock clock;
		return(clock);
	}
}
