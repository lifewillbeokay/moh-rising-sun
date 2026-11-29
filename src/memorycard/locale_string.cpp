// AI-assisted reconstruction; see docs/research/card-support.md.
#include "RealmcLocale.h"
#include <stdarg.h>
extern "C" unsigned int strlen(const char *);
extern "C" int atoi(const char *);
extern "C" unsigned short *LOCALE_getstr(const void *, int);
namespace Realmc {
extern unsigned short gTrcMsgBuffer[5][2048];
extern int gTrcMsgBufferIndex;
#ifdef DECOMP_COMPARE
unsigned short *Locale::GetString(int id, char *signature, ...) {
    va_list input;
    va_start(input, signature);
    va_list values;
    __va_copy(values, input);
    int arguments[7];
    int count = signature ? strlen(signature) : 0;
    for (int i = 0; i < count; i++) {
        switch (signature[i]) {
        // The original legacy va-ppc.h reads char directly despite default
        // argument promotion; retain that target ABI behavior.
        case 'c': arguments[i] = va_arg(values, char); break;
        case 'd': arguments[i] = va_arg(values, int); break;
        case 'p': arguments[i] = (int)va_arg(values, void *); break;
        case 's': arguments[i] = (int)va_arg(values, unsigned short *); break;
        }
    }
    va_end(values);
    va_end(input);
    unsigned short *source = LOCALE_getstr(file, id);
    if (!source) return 0;
    unsigned short *buffer = gTrcMsgBuffer[gTrcMsgBufferIndex];
    unsigned short *out = buffer;
    bool substitution = false;
    unsigned short character;
    do {
        if (substitution) {
            int index = atoi((const char *)source + 1) - 1;
            if (signature[index] == 'd') {
                int number = arguments[index];
                if (number < 0) { number = -number; *out++ = '-'; }
                char digits[28];
                int length = 0, remaining = number;
                do { length++; remaining /= 10; } while (remaining);
                digits[length] = 0;
                do {
                    digits[--length] = number % 10 + '0';
                    number /= 10;
                } while (length);
                const char *digit = digits;
                while (*digit) *out++ = *digit++;
            } else if (signature[index] == 's') {
                const unsigned short *text = (const unsigned short *)arguments[index];
                while (*text) *out++ = *text++;
            }
            substitution = false;
        } else {
            if (*source == '%') substitution = true;
            else if (*source != '"') *out++ = *source;
        }
        character = *source++;
    } while (character);
    *out = 0;
    gTrcMsgBufferIndex = (gTrcMsgBufferIndex + 1) % 5;
    return buffer;
}
#endif
}
