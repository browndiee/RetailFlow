# Kiến trúc RetailFlow

```mermaid
flowchart LR
    A[5 CSV + manifest] --> B[Kiểm tra SHA-256 và schema]
    B --> C[SQLite raw → dim → fact]
    C --> D[5 mart + quality.json]
    D --> E[HTML ngoại tuyến + CSV]
    B --> F[Lịch đơn theo ngày]
    F --> G[Train và Validation]
    G --> H[Khóa rồi chấm Test]
    H --> I[Power BI Project]
    D --> I
    G --> J[Nhật ký tập trung]
    H --> J
    D --> J
```

## Đối chiếu dự án cũ với AGENTS_goc.md

| Vai trò chuẩn | Đường dẫn thật | Thiếu gì ở bản đầu | Bước xử lý |
|---|---|---|---|
| Điều phối | pipeline.py, src/main.py, src/config.py, configs/ | Chỉ có một lệnh xây kho | Giữ build và thêm CLI theo giai đoạn, 4 YAML |
| Dữ liệu gốc | data/olist_*_dataset.csv, data/manifest.json | Thiếu dấu vân tay và hồ sơ trường | Giữ nguyên vị trí, kiểm tra trước khi đọc |
| Nạp, kiểm tra, chia, biến đổi | src/data/ | Chưa có kiểm tra lịch và bộ chuẩn hóa | Dùng chung loader và validation, chia thời gian cho dự báo |
| Kho SQLite | warehouse.sql, output/retail.sqlite | Hai mart toàn quốc | Bổ sung ngày, bang và nhóm theo bang. Tám kiểm tra trước xuất |
| Đặc trưng và mô hình | src/features/, src/models/, src/training/ | Chưa có | Hàm tạo đặc trưng dùng chung, mốc tuần, Ridge và biến thể rút gọn |
| Đánh giá và suy luận | src/evaluation/, src/inference/ | Chưa có | Kiểm tra phiên bản, khóa, nạp lại và dự đoán từng ngày |
| Trực quan | report.py, dashboard/, src/visualization/, powerbi/ | HTML tĩnh | HTML có lọc, SVG từ bằng chứng và PBIP có mô hình riêng |
| Đầu ra và lịch sử | output/, experiments/, artifacts/runs/, logs/ | Ghi lại output mỗi lần xây | Tách đầu ra mới nhất khỏi bằng chứng bất biến, ghi cả lỗi và prompt |
| Hạ tầng dùng chung | src/utils/evidence.py, src/utils/journal.py | Thiếu phiên bản mã, log và checkpoint | Gói mã ZIP, JSON thay pickle, CSV chỉ mục, nhật ký cục bộ |
| Kiểm thử | test_pipeline.py, tests/unit/, tests/integration/, tests/smoke/ | Hai kiểm thử cơ bản | Kiểm thử dữ liệu giả, bản thật, CLI trong tiến trình mới và Power BI |
| Tài liệu | AGENTS.md, docs/, reports/, data/README.md | README cơ bản | Bổ sung phương pháp, giới hạn, quyết định khóa và kết quả |

Đơn có nhiều món được cộng tiền một lần theo order_id trước khi nối trái. Khách hàng được nối bằng customer_id, không dùng customer_unique_id để nối giao dịch. Mỗi đơn chỉ thuộc một tháng và một bang khách hàng. Khi cộng đơn theo danh mục, một đơn nhiều nhóm sẽ xuất hiện ở từng nhóm. Đếm đơn toàn cục bằng bảng Sales. Chỉ số DAX dùng tỷ lệ của các tổng, không lấy trung bình các phần trăm.

Chạy một tiến trình ghi tại một thời điểm. Kho được xây trong thư mục tạm. Nếu thay tệp sau bị lỗi, chương trình khôi phục các tệp đã thay từ bản sao tạm. Đây là bảo vệ khi có ngoại lệ I/O thông thường, không đảm bảo giao dịch nguyên tử cho cả thư mục khi mất điện. Trước nâng cấp, bản gốc gồm mã, tài liệu, kiểm thử và ba đầu ra được sao lưu riêng trong `artifacts/backups/before-upgrade/`. Muốn khôi phục, sao chép các tệp gốc sang thư mục mới cùng 5 CSV, không xóa các lần chạy hiện tại.
