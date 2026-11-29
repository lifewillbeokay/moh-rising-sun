// AI-assisted reconstruction; see docs/research/card-support.md.
#include "RealmcDriverLifecycle.h"
extern "C" void CARDInit();
namespace Realmc {
#ifdef DECOMP_COMPARE
GCDriver::GCDriver(const ConfigSettings *settings) {
    sectorSize = MEMCARD_SECTOR_SIZE;
    config = settings;
    mIsCardPresent = 0; mMounted = 0;
    workArea = settings->memAlloc("GC Memcard Wrk", 0xa000, 32, 0, 0);
    buffer = settings->memAlloc("GC Memcard I/O", sectorSize, 32, 0, 0);
    CARDInit();
}
GCDriver::~GCDriver() {
    config->memFree(workArea);
    config->memFree(buffer);
}
#endif
}
