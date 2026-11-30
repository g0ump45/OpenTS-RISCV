#include <cstdarg>
#include <cstdio>
// Preserve diagnostics from the real decoder without linking unrelated engine globals.
void DebugString(char const *format, ...)
{
    va_list args;
    va_start(args, format);
    std::vfprintf(stderr, format, args);
    va_end(args);
}
