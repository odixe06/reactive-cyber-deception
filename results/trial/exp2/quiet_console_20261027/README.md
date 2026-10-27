# Exp2: direct boot + quiet console — thiết kế trước chạy

ACK splitting đã sửa starvation/retransmission, nhưng payload vẫn chờ VM coldboot.
Directkernel trước giảm trung bình nhưng RSS tăng, một cặp không nhanh; chưa chọn.
Bước mới kiểm chi phí console trước thêm cơ chế pool/prewarm ngoài phạm vi coldboot.

Boot screen:5cặp directserial/directquiet, đảo thứ tự. Cùng qcow2 CoW, kernel/initrd,
2048MiB/1vCPU/KVM, guest services và probe echo+SSH; không LLM/honey ISO. Quiet bỏ
`earlyprintk`, thêm `quiet loglevel=3 systemd.show_status=0 rd.systemd.show_status=0`.
Giữ console devices, không sửa rootfs hoặc tắt service. Bớt normal boot messages
có thể giảm serial emulation/VM exit/I/O; đây là giả thuyết, chưa đo được chi phí
VM exit riêng. Bundle nhiều tùy chọn nên không quy riêng từng flag.

Kỹ thuật ngoài bài: directkernel, console verbosity bundle và ACK splitting kế thừa.
Không gọi là cấu hình tác giả đã công bố. Coldboot là guest mới/overlay mới, host
pagecache có thể ấm; không phải reboot vật lý/diskcold, không prewarm VM/snapshot.

Khóa screen: quiet nhanh hơn ít nhất4/5 cặp và giảm median readiness>=10% mới mở
full. Đây là ngưỡng sàng lọc nội bộ, không ngưỡng bài. Nếu không đạt, giữ trial,
không cố chạy/chọn các lượt đẹp. Báo RSS/boot time/systemd/console bytes.

Full nếu đủ điều kiện:3cặp BIOS+ACK control và directquiet+ACK,125request,
alert100/cut101, noLLM, cùng image/dịch vụ/phần cứng. Đây là kết hợp hai kỹ thuật
boot, không quy mọi hiệu quả riêng cho quiet. Phải đủreply/noRST/no loss/no
server retrans/IP/MAC/TTL/header change; readiness/RSS/pause từng cặp và TB±SD.
Không chọn nếu tăng cost lớn hoặc timing chỉ tốt ở vài lượt. Official giữ nguyên
cho đến có full evidence và audit PCAP; boot-only không thay N fullExp2.

```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_quiet_boot_20261027.py --stage boot
```

Không chạy lại `--stage full` trên root này: có partial cần giữ. Dùng runner
cohort mới được liên kết bên dưới; runner mới từ chối mọi runfolder đã tồn tại.

## Kết quả screen và trạng thái full

Screen10boot hoàn tất: quiet thắng4/5, median reduction23.99%, đạt gate đã khóa.
[screen.json](screen.json) giữ từng delta; serial readiness4.291/4.206/4.205/3.207/4.218s,
quiet3.178/3.183/3.197/4.208/3.205s. Console serial~47–49kB, quiet69–120B.
Guest systemd kernel/userspace cùng giảm ở phần lớn cặp; không quy tác động riêng
cho ARP hay VM exits khi chưa đo. Readiness loop sleep50ms, sockettimeout200ms;
không phải polling1s. ARP management là giả thuyết chưa kiểm, không là kết luận.

Full bị dừng vận hành theo yêu cầu user: controlr1+quietr1/r2 cómeta,
controlr2partial. Giữ nguyên dữ liệu, chưa đủ3cặp và không chọn official.
[Full cohort mới cùng phiên](../quiet_console_resumed_20261027/README.md) giữ cùng
kỹ thuật/source, không ghép lượt qua reboot; trạng thái ởhandover.

## Bài học

Boot-only đủ gate chỉ cho phép mở full, không tự chứng minh giảm RTT/RSS hay
đủ khả năng chuyển phiên. Phải tách chi phí console và bước discovery/probe;
không sửa timer chỉ từ các bước~1s khi source thực dùng50ms.

