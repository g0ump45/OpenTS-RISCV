#include "buffer_sizing.h"
static_assert(VQABufferSizing::Codebook_Groups(6,0) == 5);
static_assert(VQABufferSizing::Codebook_Groups(6,1) == 5);
static_assert(VQABufferSizing::Codebook_Groups(6,8) == 1);
static_assert(VQABufferSizing::Codebook_Groups(1,0) == 0);
int main() { return 0; }
