// AI-assisted scoped reference-count and virtual-call view; see card-support.md.
namespace Realmc {
// Only the called slots are named descriptively. No complete class is claimed.
class InterfaceVirtualView {
public:
    virtual void Unknown08(); virtual void Unknown10(); virtual void Unknown18();
    virtual void Unknown20(); virtual void Unknown28(); virtual void Unknown30();
    virtual void Unknown38(); virtual void Unknown40(); virtual void Unknown48();
    virtual void Unknown50(); virtual void Unknown58(); virtual void Unknown60();
    virtual void Unknown68(); virtual void Unknown70(); virtual void Unknown78();
    virtual void Unknown80(); virtual void Unknown88(); virtual void Unknown90();
    virtual void Unknown98(); virtual void UnknownA0(); virtual void UnknownA8();
    virtual void UnknownB0(); virtual void UnknownB8(); virtual void UnknownC0();
    virtual void UnknownC8(); virtual void UnknownD0(); virtual void UnknownD8();
    virtual ~InterfaceVirtualView();
    virtual void UnknownE8(); virtual void UnknownF0(); virtual void BeforeRelease();
};
class InterfaceImp : public InterfaceVirtualView {
public:
    unsigned char unknown04[24];
    int references;
    int AddRef();
    int Release();
};
extern void *gInterface;
int InterfaceImp::AddRef() { return ++references; }
int InterfaceImp::Release() {
    BeforeRelease();
    references--;
    if (!references) {
        if (this == gInterface) gInterface = 0;
        if (this) delete this;
    }
    return references;
}
}
