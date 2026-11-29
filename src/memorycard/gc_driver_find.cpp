// AI-assisted reconstruction; see docs/research/card-support.md.
#include "RealmcDriver.h"
extern "C" void *memset(void *, int, unsigned int);
extern "C" void THREAD_yield(int);
namespace Realmc {
struct FindInfoStruct {
    CardID card;
    const char *name;
    unsigned int length, time;
    int index;
    unsigned int game;
    unsigned short company;
};
int GCDriver::FindFirst(const CardID &card, FindInfoStruct *info) {
    findInfo = info;
    info->name = 0; info->length = 0; info->time = 0; info->index = 0;
    memset(&info->game, 0, 4);
    memset(&info->company, 0, 2);
    findInfo->card = card;
    return FindNext();
}
int GCDriver::FindNext() {
    static CARDStatView statInfo;
    while (findInfo->index <= 126) {
        int result;
        do {
            result = CARDGetStatus(findInfo->card.slot, findInfo->index, &statInfo);
            THREAD_yield(1);
        } while (result == CARD_RESULT_BUSY);
        findInfo->index++;
        if (!ConvertCardResult(result)) {
            findInfo->name = statInfo.fileName;
            findInfo->length = statInfo.length;
            findInfo->game = *(unsigned int *)statInfo.gameName;
            findInfo->company = *(unsigned short *)statInfo.company;
            findInfo->time = statInfo.time;
            return 0;
        }
    }
    return 4;
}
}
