// AI-assisted reconstruction; see docs/research/card-interface-lifecycle.md.
namespace RCMP {
struct SystemCallbacks { void *allocate; void (*free)(void *); void *unknown08, *unknown0c; };
extern SystemCallbacks rcmp_sys;
class CODEC {
public:
    virtual ~CODEC();
    virtual void Unknown10()=0; virtual void Unknown18()=0;
    virtual void Unknown20()=0; virtual void Unknown28()=0; virtual void Unknown30()=0;
    static void operator delete(void *p) { rcmp_sys.free(p); }
};
CODEC::~CODEC() {}
}
