# Thí nghiệm dự báo RetailFlow

Bản dữ liệu [olist-5csv-v1](../data/manifest.json), CPU, seed 42. Mã thực thi `670ec4bc0c9656edf96fa272b65f6f6e20981d8e739d10ef5c4f8dabca5fb2f0`. Đối chiếu [chỉ mục](../experiments/registry.csv) với mã chạy bên dưới.

| Chế độ và ID | Train | Validation | MAE tuần trước | MAE Ridge lag7 | MAE Ridge đầy đủ | Test |
|---|---:|---:|---:|---:|---:|---|
| [Quick · 20261215T113700Z_ridge_42_359c9cb7](evidence/quick_metrics.json) | 90 | 14 | 32,36 | 21,79 | 15,30 | Không được chấm |
| [Full · 20261215T113702Z_ridge_42_bbef0495](evidence/validation/metrics.json) | 396 | 92 | 39,33 | 44,91 | 28,14 | [61 ngày](evidence/test/metrics.json) |

Đơn vị MAE là đơn/ngày, thấp hơn tốt hơn. Hai chế độ có các khoảng ngày khác nhau. Quick chỉ kiểm tra đường chạy. Không xếp hạng giữa hai dòng.

Trên đủ 92 ngày Validation, hồi quy chỉ dùng lag7 kém hơn dự báo trực tiếp cùng thứ tuần trước 5,58 đơn/ngày. Khi dùng đồng thời lag1, hai trung bình và thứ trong tuần, MAE Ridge giảm từ 44,91 xuống 28,14. Phép so sánh đánh giá cả nhóm biến. Chưa tách đóng góp từng biến. Ridge đầy đủ giảm 28,46% so với mốc, vượt tiêu chí 5%. Đã [khóa trước khi chấm](../docs/decisions.md) và giữ nguyên scaler cùng trọng số. Cả hai lần huấn luyện thật thành công. Ca thất bại có chủ đích dùng dữ liệu giả chạy trong thư mục tạm của pytest.

## Phân bố Train

396 ngày mục tiêu, trung bình 147,62 đơn/ngày, trung vị 131,5, khoảng 35–1.176. Ngày cao nhất cách xa trung vị. Giữ các ngày cao điểm vì đây là khối lượng cần xử lý. Xem [mốc ngày và số mẫu](evidence/split.json). Sau huấn luyện, nhãn Train nằm trong `artifacts/runs/<run_id>/train.csv`.

![Phân bố số đơn Train](evidence/figures/train.svg)

Các file [dự đoán Validation](evidence/validation/predictions.csv), [chỉ số](evidence/validation/metrics.json) và [cấu hình](evidence/config.yaml) cho phép tính lại từng điểm. Xem [phương pháp](../docs/methodology.md) để tái lập.
