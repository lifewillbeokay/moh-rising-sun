// Scoped message lifecycle/storage view; see docs/research/card-interface-lifecycle.md.
#ifndef GAME_REALMC_MESSAGE_DELIVERY_H
#define GAME_REALMC_MESSAGE_DELIVERY_H
#pragma interface
namespace Realmc {
struct CardID { unsigned short slot, type; CardID() : slot(0), type(0) {} };
class Message {
public:
    int id, result;
    unsigned char unknown08[0x34-8];
    CardID card;
    unsigned char unknown38[0x70-0x38];
    int args[8];
    Message() { id=0; result=0; }
};
class GCMessage : public Message {
public:
    virtual ~GCMessage() {}
    void Clear();
    GCMessage() { Clear(); }
    void Reset() {
        id = result = 0;
        args[0]=0;args[1]=0;args[2]=0;args[3]=0;
        args[4]=0;args[5]=0;args[6]=0;args[7]=0;
    }
};
struct MessageTimer { int active, elapsed, unknown08, limit; };
class GCInterface {
public:
    static MessageTimer mMsgTimer;
    static GCMessage *mpNewTaskMsg;
    static unsigned char mMutex[28];
    Message *GetMessage(int);
};
}
#endif
