# Khả năng cô lập RAM/cache/băng thông — 2026-11-06

Read-only audit,không đổi host/cgroup/bootparam/VM hoặc chạyworkloadđo.
CPUIDprobe trênP-coreCPU0/E-coreCPU8:user-level,CPUID7EBX12/15=false;
leaves0xF/0x10 trả0 cảhai. KernelCONFIG_X86_CPU_RESCTRL=y nhưngkhôngRDT
allocation/monitoring được expose,khôngresctrlregistered/mounted.
MáyhiệntạikhôngcóCAT/MBA interfaceđểchiaLLC hayquotalimitRAMbandwidth.
CPU2L1/L2 chung2–3 (siblingđãreserved);L3chung0–15;chỉ1NUMAnode0.

RAM:containercaps2/6/1GiB;rcd.slice memory.min9GiB,memory.max=max,
memory.swap.max=max. DockerMemorySwap4/12/2GiB (RAM+swapbudget),nênlabchưa
cấmswap. MemoryMin bảo vệactualusedmemory khỏireclaim,trongđiềukiệnhierarchy/
protectedbudget,khôngpreallocatepool9GiBkhôngchungvớihost.

Haihướng đềxuất,chưaapply:

1. GiữDocker:capCPU2–7nhưcũ,MemoryMin/Max9GiB ởparent,cấmswaplab bằng
   MemorySwapMax0 vàmemswap_limit=RAMlimit từngcontainer2/6/1GiB. Giữhostswap;
   khônghạRAMcapcủadesktop hoặcdiệtusertasks. Đây làcapacity/reclaimpolicy,
   khôngpreallocation9GiB vàkhôngtáchRAMbandwidth/cache. Cầnverifyactual
   cgroup+OOM/pressure trongtrialriêngtrướcfreshcampaign.
2. VM cóRAMcấpsẵn/hugetlb-backed:poolRAMphysicaldànhriêng,khôngswap,
   nhưngcầnthiếtkếVM/validationlạimôitrường vàvẫnchungLLC/RAMbandwidth/
   disk/power. Khôngđồngnghĩacáchlyhoàntoàn. KhôngtựtriểnkhaiVM.

HỗtrợCAT/MBAkhôngthểđượctạora bằngDocker/cgroup/VMnếuhostkhôngexpose.
NgaycảtrênmáycóMBA,CATcũngkhôngbảođảmthờigianđohoàntoànkhôngđổi.
Đểkhôngcótácvụđồngthờicủauser dùngchunghardware,cầnmáythựcnghiệmriêng;
khônghứakhửmọiyếutốngoạicảnh bằngcấuhìnhlaptopnày.

Nguồn: [cgroupv2](https://docs.kernel.org/admin-guide/cgroup-v2.html),
[resctrl](https://docs.kernel.org/filesystems/resctrl.html),
[HugeTLB](https://docs.kernel.org/admin-guide/mm/hugetlbpage.html).
[audit](audit.json),[CPUIDP](cpuid_pcore.json),[CPUIDE](cpuid_ecore.json),
[probeC](cpuid_probe.c). Khônglưubinaryvàokernel/khôngghiMSR.


## UserđãchọnDocker;trạngtháitriểnkhai

CodeđãchuẩnbịparentMemoryMin/Max9GiB+SwapMax0 vàoverlaymemswap=RAM;
guardskiểmactualparent+container.201testspass,bashsyntaxpass. Đãrecreate3
containerkhiđangdừng,verifyimageIDs/cpuset/RAM/swapđúng;khôngstarttraffic.
[Preparedreceipt](ram_profile_prepared.json). Parenthostvẫnchờuserchạy
`sudo bash scripts/lock_cpus.sh`;chưađượcgọilàđãapplyđủchođếnreadback.
KhôngđổiPerformance/governor/trần3,8GHz/CPUngoàilab. Mọiđo vẫnchờuserbáo
Kagglexong. ProfileRAMmớikhônggộprawcũ/freshconfirmationrootmới.


## Host đãapply21:17 và côngcụbổsung

Userchạylockscriptthànhcông. AgentverifyCPUlock/16policy3,8GHz,Dockerimage/
RAM/swap,parentMemoryMin=Max9663676416B/SwapMax0;3containersdừng.
[Receipt](ram_profile_applied.json). KhôngmeasurementtrướckhiuserbáoKagglexong.

ThiếuCAT/MBAkhôngcónghĩamọicáchsoftwaređềubấtkhảthi:

| Hướng | Khả năng / điều kiện |
|---|---|
| Intelpqos/resctrl | CầnRDTcapability;máyhiệntạikhôngexpose,thêmtoolkhôngtạoCAT/MBA |
| MemGuard | PMU-basedkernelmoduleđiềutiếtbăngthông;chưađượcverifytrênmáy/kernel7.0,phảikiểmPMUhybrid/overhead/throttlingtrước |
| PALLOC/pagecoloring | Thayđổiallocatorkernel,phụthuộcmappingcache/DRAM;khôngplug-and-playcontainer,chưaquyđịnhfullisolation |

Chưacài/clone/loadmodule/patchkernel. Khôngautothêmvàocampaign,khôngbiếnhạntầng
nàythànhmodulephươngpháp;mọiOScontrolnếudùngphảichungbaseline/full/ablation.
Nguồnprimary:[Inteltool](https://github.com/intel/intel-cmt-cat),
[MemGuard](https://github.com/heechul/memguard),
[MemGuardpaper](https://ittc.ku.edu/~heechul/papers/memguard-rtas13.pdf),
[PALLOC](https://github.com/heechul/palloc).
