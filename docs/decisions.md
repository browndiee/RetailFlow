# Nhật ký quyết định

## Giao thức v1 · 2026-12-15

Quyết định trước khi đo điểm. Giữ nguyên kho Olist, bổ sung dự báo khối lượng đơn đặt toàn Brazil tại cuối ngày cho ngày kế tiếp. Nhãn là số đơn được tạo, gồm cả đơn sau đó bị hủy. Không dùng trạng thái giao hàng, tiền cuối kỳ hay nhãn tương lai.

- Dùng lịch liên tục từ 01/01/2017 đến 31/07/2018. Bỏ giai đoạn đầu 2016 thưa dữ liệu và các tháng biên từ 08/2018 để tránh tháng hoạt động cuối có thể không trọn vẹn. Lịch sử 28 ngày. Train kết thúc 28/02/2018. Validation từ 01/03 đến 31/05/2018. Test từ 01/06 đến 31/07/2018. Chốt tại cuối mỗi ngày, giả định dữ liệu được công bố ngay.
- Baseline lấy số đơn cùng thứ tuần trước. Ứng viên Ridge, alpha 10, chuẩn hóa bằng Train, không phạt intercept. So sánh thêm Ridge chỉ dùng độ trễ 7 trên Validation. Giữ nguyên tham số sau Train. Mỗi ngày cập nhật lịch sử quan sát, không fit lại.
- MAE bình quân theo ngày là chỉ số chính, thấp hơn tốt hơn. Chỉ khóa ứng viên đầy đủ nếu giảm ít nhất 5% MAE so với baseline trên Validation. Chỉ kết luận đạt trên Test nếu cũng giảm ít nhất 5% ở đó. RMSE và R² để chẩn đoán. Không dùng điểm Test để chọn ứng viên. Ngân sách một cấu hình đầy đủ, một CPU, không cần GPU.
- Khóa một lần theo snapshot và cửa sổ Test bằng lệnh `lock`. Chỉ một lần chấm Test, mô hình và cấu hình được đối chiếu bằng SHA-256. Giữ mã chạy khi cần tái kiểm tra. Không có Git ở thư mục ban đầu nên sử dụng SHA-256 các tệp mã và lưu bản sao trong thư mục run.

## Các bản khóa

### 20261215T113702Z_ridge_42_bbef0495 · 2026-12-15T11:37:24.572+00:00

Ridge α=10.0, chuẩn hóa Train, MAE giảm 28.46% trên Validation. Ngưỡng tối thiểu 5.00%. Mã chia `5b1294edeaccd1dc`. SHA-256 của danh mục cấu hình, mã, bộ chuẩn hóa, trọng số và điểm Validation là `a61096912409e4e5e0bbd8b5b61321f04176689de2b9345202c3fece75160244`. [Bản khóa](../experiments/locks/10765b72bf4e97c2d2585a31384147b8b6536a91da10fc3013c22da3a5fbb2b7.json).
