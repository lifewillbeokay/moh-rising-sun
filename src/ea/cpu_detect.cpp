// AI-assisted target-specific CPU description; see docs/research/card-interface-lifecycle.md.
extern "C" char *strcpy(char *,const char *);
struct CPUInfoView { int unknown; unsigned int clock; char name[16]; };
extern CPUInfoView cpuinfo;
#ifdef DECOMP_COMPARE
extern "C" void CPU_detect() {
    unsigned int clock=*(unsigned int *)0x800000fc;
    cpuinfo.unknown=0;
    cpuinfo.clock=clock;
    strcpy(cpuinfo.name,"Gekko PowerPC");
}
#endif
