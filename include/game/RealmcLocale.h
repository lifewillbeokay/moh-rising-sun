// AI-assisted scoped views; names/width distinctions are documented in card-support.md.
#ifndef GAME_REALMC_LOCALE_H
#define GAME_REALMC_LOCALE_H
namespace Realmc {
class Locale {
public:
    const void *file;
    Locale();
    virtual ~Locale();
    void SetTrcFile(const void *);
    unsigned short *GetString(int, char *, ...);
    static int GetWstrLength(const wchar_t *);
};
class Message {
public:
    int id, result, textID;
    unsigned short *text;
    int optionCount, optionIDs[4];
    unsigned short *optionText[4];
    unsigned char unknown34[0x6c - 0x34];
    Locale *locale;
    int args[8];
};
class GCMessage : public Message {
public:
    virtual ~GCMessage();
    unsigned short *LcGetSlotString(int);
    void LC_SetOptions(int, int, char *);
};
}
#endif
