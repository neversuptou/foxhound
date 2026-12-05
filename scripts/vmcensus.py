# Census of a process's committed memory by type and size class (VirtualQueryEx), largest regions first.
import ctypes, ctypes.wintypes as w, sys, collections
k=ctypes.WinDLL("kernel32",use_last_error=True)
class MBI(ctypes.Structure):
    _fields_=[("BaseAddress",ctypes.c_void_p),("AllocationBase",ctypes.c_void_p),("AllocationProtect",w.DWORD),("PartitionId",w.WORD),
              ("RegionSize",ctypes.c_size_t),("State",w.DWORD),("Protect",w.DWORD),("Type",w.DWORD)]
k.OpenProcess.restype=ctypes.c_void_p
k.VirtualQueryEx.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.POINTER(MBI),ctypes.c_size_t]
pid=int(sys.argv[1]); h=k.OpenProcess(0x0410,False,pid)
if not h: sys.exit("open failed %d"%ctypes.get_last_error())
ws=ctypes.windll.psapi
addr=0; tot=collections.Counter(); big=[]
T={0x20000:"PRIVATE",0x40000:"MAPPED",0x1000000:"IMAGE"}
while addr<0x7fffffffffff:
    m=MBI()
    if not k.VirtualQueryEx(h,ctypes.c_void_p(addr),ctypes.byref(m),ctypes.sizeof(m)): break
    if m.State==0x1000:
        tot[T.get(m.Type,"?")]+=m.RegionSize; big.append((m.RegionSize,m.BaseAddress,T.get(m.Type,"?"),m.Protect))
    addr=(m.BaseAddress or 0)+m.RegionSize
print({k_:round(v/2**20) for k_,v in tot.items()},"MB committed")
big.sort(reverse=True)
for s,b,t,p in big[:14]: print("%7.0f MB  0x%x  %s prot=0x%x"%(s/2**20,b,t,p))
sizes=collections.Counter()
for s,b,t,p in big:
    sizes["<1MB" if s<2**20 else "1-64MB" if s<64*2**20 else ">=64MB"]+=s
print({k_:round(v/2**20) for k_,v in sizes.items()})
