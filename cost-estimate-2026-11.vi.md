# Dự toán sơ bộ — Phòng làm việc trên sân thượng + Điện mặt trời + Phòng pin (Đà Nẵng)

**Mặt bằng giá:** tháng 11/2026, đơn vị VNĐ, chưa gồm VAT.
**Phương án:** Phương án C (phương án triển khai), theo `design-notes.md` và `scripts/build_summary.json`.

**Tình trạng: dự toán sơ bộ để tham khảo ngân sách, không phải báo giá.** Không tìm được đơn giá hiện hành tại Đà Nẵng cho kết cấu thép, vách cemboard hay hệ điện mặt trời, nên các đơn giá dưới đây là giả định theo mặt bằng thị trường. Khối lượng thép phụ thuộc vào kích thước cấu kiện, hiện vẫn là kích thước tạm, nên đây là số GIẢ ĐỊNH. Cần thay từng hạng mục bằng báo giá của nhà thầu trước khi chốt.

## Tổng quan

**≈ 340–570 triệu đồng chưa VAT; nhiều khả năng khoảng 450 triệu.**

## Khối lượng sử dụng

| Hạng mục | Khối lượng | Nguồn |
| --- | --- | --- |
| Phần nhà kín | 14,5 m² xây dựng (phòng làm việc 7,9 m², phòng pin 3,96 m²) | `build_summary.json` |
| Mái dốc | ≈ 30 m² (chiều dài theo dốc 5,38 m × rộng ≈ 5,1 m) | số liệu mái trong `build_summary.json` |
| Vách bao ngoài | ≈ 45 m² (GIẢ ĐỊNH chiều cao trung bình ≈ 3,0 m) | mặt bằng mô hình |
| Kính | ≈ 2,2 m² (phía sau 1,4 m² + phía trục A 0,8 m²) | `design-notes.md` mục 5 |
| Cửa đi | phòng làm việc 900 mm, phòng pin 1.000 mm | `design-notes.md` mục 5 |
| Thép | 7 cột, 3 dầm chính, kèo, xà gồ, giằng, khung sàn nâng; ≈ 1,5 tấn (GIẢ ĐỊNH). Riêng khung mái khoảng 0,76 tấn theo kích thước thử từ bước kiểm tra sơ bộ (12/2026), chưa tính liên kết; phần còn lại dự phòng cho liên kết, bản đế và khung sàn nâng | `design-notes.md` mục 7, `analysis/frame_report.md` |
| Điện mặt trời | 8 tấm × 410 Wp = 3,28 kWp | `build_summary.json` |
| Pin lưu trữ | LFP 10–14 kWh, 1 tủ | `design-notes.md` mục 5 |

## Chi tiết (triệu đồng)

| # | Hạng mục | Cơ sở tính | Triệu đồng |
|---|---|---|---|
| **A** | **Kết cấu và bao che** | | |
| 1 | Khung thép và khung sàn nâng | ≈ 1,5 tấn × 40–55 nghìn/kg, gia công và lắp dựng | 60–80 |
| 2 | Mái tôn cách nhiệt, máng xối, 2 ống thoát, diềm mái, tôn chống thấm vào tường chắn mái tum thang | ≈ 30 m² | 15–24 |
| 3 | Vách bao ngoài: cemboard trên khung thép, bông khoáng, hoàn thiện | ≈ 45 m² × 650–950 nghìn | 29–43 |
| 4 | Ngăn cháy phòng pin (lớp ốp và vách ngăn) | quy cách chưa xác định | 8–15 |
| 5 | Mặt sàn nâng và lớp hoàn thiện, sàn lưới, bậc, lưới che chân | 14,5 m² và phụ kiện | 14–21 |
| 6 | Trần cách nhiệt | 14,5 m² | 4–7 |
| 7 | Cửa sổ nhôm kính và 2 tấm che nắng | 2,2 m² | 9–14 |
| 8 | Cửa phòng làm việc, và cửa thép phòng pin | cấp chống cháy chưa xác định | 16–28 |
| 9 | Chống thấm tại chân cột, bu lông neo và các lỗ xuyên sàn | | 6–12 |
| 10 | Chi phí công trường: vận chuyển vật tư lên cao độ +7,5 m, che chắn, dọn phế thải | | 8–15 |
| | *Cộng A* | | *≈ 170–260* |
| **B** | **Hệ thống kỹ thuật** | | |
| 11 | Chiếu sáng, ổ cắm, mạng, tủ điện nhánh | | 12–20 |
| 12 | Máy lạnh treo tường inverter 12.000 BTU, đã lắp | | 11–16 |
| 13 | Quạt hút phòng pin, cảm biến khói và nhiệt độ | | 4–8 |
| | *Cộng B* | | *≈ 27–44* |
| **C** | **Điện mặt trời và lưu trữ** | | |
| 14 | 8 tấm pin 410 Wp | | 13–18 |
| 15 | Ray và kẹp chịu gió bão | | 5–8 |
| 16 | Biến tần hybrid 5 kW | | 18–30 |
| 17 | Pin LFP 10–14 kWh | | 40–70 |
| 18 | Cáp DC/AC, cầu dao cách ly, chống sét lan truyền, tiếp địa | | 7–12 |
| 19 | Lắp đặt và chạy thử | | 6–10 |
| | *Cộng C* | | *≈ 90–150* |
| **D** | **Thiết kế và thủ tục** | | |
| 20 | Kỹ sư kết cấu: khảo sát, thiết kế, kiểm tra nhổ bu lông neo | | 15–30 |
| 21 | Hồ sơ và lệ phí xin phép, nếu cần giấy phép (`design-notes.md` mục 9, câu hỏi 6) | | 5–15 |
| | *Cộng D* | | *≈ 20–45* |
| | **Cộng** | | **≈ 305–500** |
| | Dự phòng 10–15% | | 30–70 |
| | **Tổng cộng, chưa VAT** | | **≈ 340–570** |

## Chưa bao gồm

- VAT (8–10%, nếu nhà thầu xuất hóa đơn).
- Nội thất và thiết bị IT (bàn, ghế, kệ, màn hình): khoảng 20–40 triệu.
- Tủ pin thứ hai: thêm khoảng 40–70 triệu.
- Máy phát điện và ATS (bộ chuyển nguồn tự động); cả hai đều không nằm trong phương án hiện tại.
- Gia cường sàn, dầm hoặc tường chắn mái hiện hữu nếu kỹ sư thấy cần. Đây là ẩn số lớn nhất (`design-notes.md` mục 10).

## Các yếu tố quyết định chi phí và biên độ

- **Dung lượng và hãng pin.** Đây là yếu tố dao động lớn nhất. Lắp pin 5 kWh trước rồi bổ sung sau sẽ tiết kiệm khoảng 20–35 triệu.
- **Khối lượng thép.** Bước kiểm tra sơ bộ (12/2026) cho kích thước thử của khung mái khoảng 0,76 tấn, nằm trong mức dự phòng 1,5 tấn, nhưng con số cuối cùng do kỹ sư quyết định khi thiết kế (gió bão theo TCVN 2737, liên kết, bu lông neo). Mỗi 500 kg thép tăng thêm khoảng 20–28 triệu. Chưa tính chi phí gia cường dầm trục 4 chịu lực nhổ từ hệ giằng, nếu kỹ sư yêu cầu.
- **Cửa và vách chống cháy phòng pin.** Chi phí phụ thuộc vào hệ thống đã được thử nghiệm được chọn; chưa xác định cấp chống cháy.
- **Thi công trên sân thượng.** Vận chuyển vật tư lên cao và mặt bằng chật hẹp làm đơn giá theo m² cao, khoảng 12–18 triệu/m² riêng phần nhà. Mức này gấp khoảng đôi nhà ở thông thường tại Đà Nẵng (phần thô khoảng 4,5–6,5 triệu/m²).

## Bước tiếp theo

- Lấy 2–3 báo giá chi tiết: một từ nhà thầu kết cấu thép và bao che (sau khi kỹ sư đã tính khung) và một từ đơn vị lắp điện mặt trời.
- Yêu cầu đơn vị điện mặt trời ghi rõ hãng và model biến tần, pin, chế độ bảo hành và khả năng chịu gió của hệ khung.
- Cập nhật file này bằng số liệu báo giá và ghi lại ngày.

## Nguồn đã tham khảo

Các nguồn này chỉ cho thông tin nền; không nguồn nào cho đơn giá năm 2026 dùng được.

- [VietnamNet – chi phí xây nhà tại Đà Nẵng (phần thô 4,5–6,5 triệu/m²)](https://vietnamnet.vn/xay-nha-tron-goi-tai-da-nang-giai-phap-tiet-kiem-thoi-gian-chi-phi-2536377.html)
- [VietTimes – giá nhân công xây dựng Đà Nẵng 2026](https://viettimes.vn/da-nang-cong-bo-gia-nhan-cong-xay-dung-chua-theo-kip-thi-truong-post208865.html)
- [Alibaba VN – bộ hybrid kèm pin 10 kWh (≈ 63–68 triệu, chỉ thiết bị)](https://vietnamese.alibaba.com/g/hybrid-power-system-for-home.html)
- [Tuổi Trẻ – thị trường điện mặt trời áp mái 2026](https://tuoitre.vn/chao-moi-lap-dien-mat-troi-lai-soi-dong-du-goi-gia-nguoi-dan-thac-thom-chat-luong-20260404224958849.htm)
- [Deye – chi phí pin lưu trữ năng lượng mặt trời](https://deye.com/vi/blog/solar-battery-cost/)
