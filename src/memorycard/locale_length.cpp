// AI-assisted reconstruction; the original helper scans 32-bit wchar_t words.
#include "RealmcLocale.h"
namespace Realmc {
int Locale::GetWstrLength(const wchar_t *text) {
    int length = 0;
    if (text) while (*text++) length++;
    return length;
}
}
