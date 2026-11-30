// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

namespace VQABufferSizing {
constexpr long Codebook_Groups(long frame_buffers, long group_size) noexcept
{
	// Zero denotes ungrouped codebooks; reserve capacity for one per buffered frame.
	return frame_buffers > 1 ? (frame_buffers - 2) / (group_size > 0 ? group_size : 1) + 1 : 0;
}
}
