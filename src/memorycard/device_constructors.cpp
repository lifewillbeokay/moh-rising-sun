// AI-assisted reconstruction; see docs/research/card-interface-lifecycle.md.
#include "MemoryCardDeviceLifecycle.h"
CMCDevice::CMCDevice() : interface(0), status(1), justInserted(false), justRemoved(false) {}
#ifdef DECOMP_COMPARE
CMCDevice::CMCDevice(Realmc::Interface *p, unsigned int index, unsigned int slot) {
    interface=p; status=1;
    card=Realmc::CardID(slot,0);
    totalBlocks=0; justInserted=false; justRemoved=false; freeBlocks=0;
}
#endif
