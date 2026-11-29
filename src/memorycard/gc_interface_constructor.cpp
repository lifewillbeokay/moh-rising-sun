// AI-assisted reconstruction; see docs/research/card-interface-lifecycle.md.
#include "RealmcInterface.h"
namespace Realmc {
#ifdef DECOMP_COMPARE
GCInterface::GCInterface(const ConfigSettings &config) : InterfaceImp(config) {
    memset(mCardName, 0, sizeof(mCardName));
    mpDriver = 0; mUserMsg = UserMessage_None;
    memset(mMCardThread, 0, sizeof(mMCardThread));
    memset(mMutex, 0, sizeof(mMutex));
    mMsgTimer.limit = 3;
    mStackBuffer = 0; mStackSize = 0; mExitThread = 0;
    mReadFailed = 0; mWriteFailed = 0;
    mpLocale = &locale;
    mTaskMsg.Clear(); mTaskMsg.locale = &locale;
    memset(&mFindResult, 0, sizeof(mFindResult));
    mFindResult.message.Clear(); mFindResult.message.locale = &locale;
    mpDriver = new GCDriver(&settings);
    mStackSize = 4096;
    mStackBuffer = AllocateMem("Memcard Stack", mStackSize, 16, 0, 0);
    MUTEX_create(mMutex);
    THREAD_create(mMCardThread, GCMCThread, mStackBuffer, mStackSize, -2);
    CardID card = {0, 0};
    mBlockCalculator.Init(mpDriver, mpDriver->GetSectorSize(card));
}
#endif
}
