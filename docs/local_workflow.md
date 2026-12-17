# Vận hành RetailFlow trên máy cá nhân

Bắt đầu với [README](../README.md). Các đường dẫn dưới đây được tính từ thư mục gốc. Thư mục đầu ra được tạo khi chạy từng bước. Một bản clone mới có sẵn [Power BI](../powerbi/README.md) và [số liệu tham chiếu](../reports/evidence/).

## Dữ liệu và kho SQLite

Giữ nguyên byte của CSV Olist. Nếu checksum khác, kiểm tra lại phiên bản và cách giải nén trước khi chạy tiếp. Chỉ chạy một tiến trình xây kho mỗi lần. Đóng tệp trong `output/` nếu Windows báo đang sử dụng. Kiểm thử gốc dùng `python -m unittest -v test_pipeline`. Bộ đầy đủ dùng `python -m pytest -q` trong môi trường đã cài [requirements.txt](../requirements.txt).

Trong `output/retail.sqlite`, truy vấn sau cho tháng 03/2018 đứng đầu trong các tháng có từ 500 đơn đủ ngày, với 1.328 trên 7.003 đơn.

```sql
SELECT month, late, measured, round(100.0 * late / measured, 2) AS late_pct
FROM mart_monthly WHERE measured >= 500
ORDER BY late_pct DESC LIMIT 3;
```

Các cột tiền có hậu tố `_cents`, chia 100 để ra BRL. Không cộng số đơn giữa danh mục vì một đơn có thể có nhiều nhóm. Tỷ lệ giao trễ là tổng đơn trễ chia tổng đơn đủ ngày. Các tháng biên có thể không đủ dữ liệu.

## Tái lập thí nghiệm

`validate` kiểm tra nguồn, trường, khóa và đối soát SQLite. `prepare` lưu chỉ mục ngày, bộ chuẩn hóa và số đơn Train theo `data/processed/<split_id>/`. Mỗi lần `train` kiểm tra nguồn, chuẩn bị dữ liệu và tạo thư mục `artifacts/runs/<run_id>/` mới. Thứ tự nạp [cấu hình](../configs/) là base, data, model, train, tệp ghi đè `--experiment` nếu có, sau cùng là tùy chọn CLI. Có thể dùng `--stage train --quick` để thử tối đa 90 ngày Train và 14 ngày Validation.

```powershell
$py = ".\.venv\Scripts\python.exe"
$run = (& $py -m src.main --stage train | ConvertFrom-Json).run_id
& $py -m src.main --stage evaluate --run-id $run
& $py -m src.main --stage predict --run-id $run --input examples/history.csv
& $py -m src.main --stage report --run-id $run
```

Mỗi ID trong [registry.csv](../experiments/registry.csv) trỏ đến thư mục cục bộ trên máy đã chạy. Bản clone mới không chứa trọng số, log hoặc gói mã của lần chạy cũ. Dùng ID vừa tạo để dự đoán. So với [kết quả tham chiếu](../reports/experiment_report.md) trên cùng số ngày.

Kỳ Test 06–07/2018 đã được chấm. Với kỳ mới và dữ liệu độc lập, áp dụng [giao thức](decisions.md). Chỉ dùng `--stage lock --run-id ID` cho lần huấn luyện đầy đủ đã đạt ngưỡng Validation. Sau khi khóa, lệnh `--stage evaluate --run-id ID --split test` được dùng một lần. Xem lại bằng `report`.

## Power BI

Từ bản clone, đóng gói [dự án có sẵn](../powerbi/) bằng lệnh sau. Chọn tên ZIP mới nếu đích đã có. Lệnh đối chiếu từng tệp sau khi giải nén.

```powershell
& $py -m scripts.package_powerbi --out output/RetailFlow-copy.zip
```

Để tái xuất từ kho, máy cần có cả `output/retail.sqlite`, `output/quality.json` và thư mục của **lần chạy đã khóa có kết quả Test** trên cùng dữ liệu. Khi đủ điều kiện, dùng `python -m scripts.build_powerbi --run-id ID --out output/PBI-copy` với thư mục mới. Các chỉnh sửa thủ công trong Desktop không tự chuyển sang bản sinh lại.

## Nhật ký riêng

Mở `logs/index.html` sau khi chạy. Nhật ký lấy từ `logs/activity.jsonl`, lưu thời gian UTC và hiển thị theo giờ Việt Nam. Lệnh xây kho, CLI dự báo, xuất, kiểm tra lược đồ, đóng gói Power BI và pytest tự ghi kết quả. Có thể ghi thêm yêu cầu và công việc ngoài CLI bằng [công cụ nhật ký](../src/utils/journal.py). Không có tiến trình thu thập cuộc trò chuyện ngoài dự án.

```powershell
$env:PYTHONUTF8 = "1"
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
"Nội dung yêu cầu đã bỏ thông tin nhạy cảm" | & $py -m src.utils.journal prompt
"Kết quả và lệnh đã chạy" | & $py -m src.utils.journal work
& $py -m src.utils.journal rebuild
```

Dùng loại `template` cho prompt mẫu. Mục hồi cứu ghi thời điểm bổ sung. Loại bỏ thông tin riêng trước khi ghi vì bộ lọc tự động chỉ nhận biết một số mẫu. Thư mục `logs/` được bỏ qua trong Git.
