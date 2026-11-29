// Scoped constructor/destructor view; see docs/research/card-interface-lifecycle.md.
#ifndef GAME_MEMORY_CARD_DEVICE_LIFECYCLE_H
#define GAME_MEMORY_CARD_DEVICE_LIFECYCLE_H
namespace Realmc {
class Interface;
struct CardID {
    unsigned short slot, type;
    CardID() : slot(0), type(0) {}
    CardID(unsigned short s, unsigned short t) { slot=s; type=t; }
};
}
// A field-free virtual base expresses the observed vptr at +0. This is a
// construction view, not a claim about the original inheritance declaration.
class DeviceVirtualView {
public:
    virtual const char *GetName() const = 0;
    virtual int GetIndex() const = 0;
    virtual int IsAvailable() const = 0;
    virtual int WasJustInserted() const = 0;
    virtual int WasJustRemoved() const = 0;
    virtual void GetStats(unsigned int &, unsigned int &) const = 0;
    virtual int GetStatus() const = 0;
    virtual const char *GetStatusText() const = 0;
    virtual void IssueCache() = 0;
    virtual int CheckCache() = 0;
    virtual int IsSelectable() const = 0;
};
class CMCDevice : public DeviceVirtualView {
public:
    virtual const char *GetName() const;
    virtual int GetIndex() const;
    virtual int IsAvailable() const;
    virtual int WasJustInserted() const;
    virtual int WasJustRemoved() const;
    virtual void GetStats(unsigned int &, unsigned int &) const;
    virtual int GetStatus() const;
    virtual const char *GetStatusText() const;
    virtual void IssueCache();
    virtual int CheckCache();
    virtual int IsSelectable() const;
    virtual ~CMCDevice();
    Realmc::Interface *interface;
    Realmc::CardID card;
    int status;
    char name[128];
    unsigned int freeBlocks, totalBlocks;
    bool justInserted, justRemoved;
    CMCDevice();
    CMCDevice(Realmc::Interface *, unsigned int, unsigned int);
    static void Init(Realmc::Interface *);
};
extern CMCDevice gs_cards[2];
#endif
