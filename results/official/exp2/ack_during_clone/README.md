# Exp2 cải tiến chính — ACK trong lúc chờ cold clone

Chọn cả ba treatment của [trial](../../../trial/exp2/ack_during_clone_20261026/README.md).
Ba control cùng image/config blocking gốc tại trial/control; không trộn cohort WSL
hoặc ba lượt mask/repack trước. Promotion chỉ đổi tên thư mục blocking_rN thành
blocking_ack_rN; raw/meta/events giữ byte gốc, hash ở promotion.json.

Kỹ thuật ngoài bài: khi clone chưa sẵn sàng, tách ACK thật khỏi clientrequest
đang buffer rồi gửi ACK-only tới victim + IDS. Request payload vẫn chờ clone;
không ACK hộ cho byte client chưa xác nhận, không prewarm/snapshot. Giữ noLLM,
KVM coldboot/CoW/2048MiB/1vCPU, image mask chờ ISO + repack đã chọn trước.

Control4 retrans/lượt → treatment0/lượt, ba cặp; đủ125reply/alert100/cut101,
noRST/IP-MAC-TTL-header giữ nguyên. Boot và blockingpause vẫn ~3.9s; không
tuyên bố ACKsplitting tăng tốcboot hoặc tái lập đường latency phẳng Fig.5.
no_server_retrans là diagnostic bổ sung, không đổi ngưỡng paper. Đích100, hiệnN3.

Runner/campaign chọn mode blocking_ack và root này. Mode blocking vẫn giữ
buffering gốc, không thay dữ liệu baseline. Testhandler và full TCPstack đã kiểm.
