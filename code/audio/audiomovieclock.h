/*******************************************************************************
 *                                O P E N  T S
 *******************************************************************************
 * SPDX-License-Identifier: GPL-3.0-or-later
 * Copyright 2026 OpenTS contributors
 *
 * See LICENSE.md for applicable additional terms and warranty disclaimers.
 ******************************************************************************/

// The clock a movie's picture follows: the sound heard so far, in ticks, from
// what the mixer has taken of the sound track. While the sound stands still
// the clock runs on wall time, so a track that ends early or a device being
// recovered does not freeze the picture.

#pragma once

#include <cstdint>


class AudioMovieClockClass
{
	public:
		AudioMovieClockClass(void) { Reset(1, 1, 0, 60); }

		// blockframes is one pushed block; latencyframes what the device holds
		// beyond the mixer; tickrate the ticks per second the caller wants back.
		void Reset(unsigned rate, unsigned blockframes, unsigned latencyframes, unsigned tickrate)
		{
			Rate = rate > 0 ? rate : 1;
			BlockFrames = blockframes;
			Latency = latencyframes;
			TickRate = tickrate;
			LastPosition = 0;
			LastWall = 0;
			TickCount = 0;
			PauseAdjust = 0;
			Paused = false;
			WallReady = false;
			OriginWall = 0;
		}

		// consumed: frames the mixer has taken; repeated: blocks the player fed
		// twice while starved; wall: the caller's wall clock in ticks.
		unsigned long Ticks(uint32_t consumed, unsigned repeated, unsigned long wall)
		{
			if (Paused) {
				return(TickCount);
			}
			unsigned long t = wall - PauseAdjust;
			uint32_t behind = Latency + repeated * BlockFrames;
			uint32_t heard = consumed > behind ? consumed - behind : 0;
			if (!WallReady) {
				OriginWall = LastWall = t;
				WallReady = true;
			}

			// Starvation can increase the repeated-buffer debt beyond all frames
			// consumed so far. Zero must still use the wall-clock fallback; resetting
			// to zero here deadlocks WALK playback and prevents the loader refilling.
			if (heard <= LastPosition) {
				if (t > LastWall) {
					if (LastPosition > 0) {
						TickCount += t - LastWall;
					} else {
						unsigned long grace = ((uint64_t)Latency * TickRate + Rate - 1) / Rate;
						unsigned long elapsed = t - OriginWall;
						unsigned long fallback = elapsed > grace ? elapsed - grace : 0;
						if (fallback > TickCount) TickCount = fallback;
					}
				}
			} else {
				LastPosition = heard;
				unsigned long audio = (unsigned long)((uint64_t)heard * TickRate / Rate);
				if (audio > TickCount) TickCount = audio;
			}
			if (t > LastWall) LastWall = t;
			return(TickCount);
		}

		void Pause(void) { Paused = true; }

		// Picks the clock up where it stopped, so the pause is not counted.
		void Resume(unsigned long wall)
		{
			if (Paused) {
				PauseAdjust = wall - LastWall;
				Paused = false;
			}
		}

		bool Is_Paused(void) const { return(Paused); }
		unsigned long Pause_Adjust(void) const { return(PauseAdjust); }

	private:
		unsigned Rate;
		unsigned BlockFrames;
		unsigned Latency;
		unsigned TickRate;
		uint32_t LastPosition;
		unsigned long LastWall;
		unsigned long TickCount;
		unsigned long PauseAdjust;
		bool Paused;
		bool WallReady;
		unsigned long OriginWall;
};
