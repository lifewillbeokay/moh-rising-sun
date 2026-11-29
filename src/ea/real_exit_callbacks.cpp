// AI-assisted exit-callback registration; see docs/research/card-interface-lifecycle.md.
extern void (*exitfunctions[64])();
#ifdef DECOMP_COMPARE
extern "C" void REAL_addexit(void (*callback)()) {
    for (int i=0;i<64;i++) if (exitfunctions[i]==callback) return;
    for (int i=0;i<64;i++) if (!exitfunctions[i]) { exitfunctions[i]=callback; return; }
}
extern "C" void REAL_removeexit(void (*callback)()) {
    for (int i=0;i<64;i++) if (exitfunctions[i]==callback) { exitfunctions[i]=0; return; }
}
#endif
