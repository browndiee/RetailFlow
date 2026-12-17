# RetailFlow · Phân tích bán lẻ và dự báo đơn hàng

**[Khánh Duyên](https://github.com/browndiee)** · Sinh viên Data Science

RetailFlow dùng **Python, SQLite và Power BI** để phân tích 99.441 đơn hàng của Olist tại Brazil. Dự án giúp người quản lý theo dõi giá trị hàng đã giao, tìm nơi có tỷ lệ giao trễ cao và ước tính số đơn cần xử lý vào ngày mai.

[Hướng dẫn Power BI](powerbi/README.md) · [Kiến trúc](docs/architecture.md) · [Kết quả](reports/final_report.md) · [Phân tích lỗi](reports/error_analysis.md)

![RetailFlow trên dữ liệu Olist từ tháng 9/2016 đến tháng 10/2018. Doanh số 13.221.498,11 BRL, tỷ lệ giao trễ 6,77%. MAE dự báo giảm từ 46,46 xuống 26,69 đơn mỗi ngày trên 61 ngày Test.](docs/images/retailflow.png)

## Ba câu hỏi kinh doanh

| Câu hỏi | Kết quả từ dữ liệu lịch sử |
|---|---|
| Tháng nào bán được nhiều nhất? | **11/2017** dẫn đầu với **987.765,37 BRL** tiền hàng đã giao, chưa tính phí vận chuyển hay hoàn tiền. |
| Khi nào cần xem kỹ khâu giao hàng? | Trong các tháng có ít nhất 500 đơn đủ ngày, **03/2018** có tỷ lệ trễ cao nhất, **18,96%** trên toàn Brazil và **9,42%** tại bang São Paulo. |
| Có thể dùng dự báo để xếp ca không? | Ridge giảm sai số tuyệt đối trung bình (MAE) **42,54%** so với lấy số đơn cùng thứ tuần trước. Tuy vậy, mô hình dự báo thiếu trung bình **54,91 đơn** trong 7 ngày đông nhất của tập Test. |

Có thể đối chiếu từng kết quả trong [bảng số liệu theo tháng](reports/evidence/mart_monthly.csv), [báo cáo Power BI](powerbi/) và [dự báo theo ngày](reports/evidence/test/predictions.csv).

## Xem báo cáo ngay sau khi tải mã nguồn

**Power BI Desktop trên Windows** · Giữ nguyên thư mục [powerbi/](powerbi/), mở `RetailFlow.pbip` và chọn **Home → Refresh**. Bốn trang gồm tổng quan, giao hàng, danh mục và dự báo. Dữ liệu tổng hợp được nhúng sẵn, nên bước này không cần Python hay CSV gốc. Thử lọc tháng `2018-03` và bang `SP` ở trang Giao hàng để đối chiếu **280 đơn trễ trên 2.971 đơn đủ ngày**.

**Ngay trên GitHub** · Xem [đồ thị dự báo và thực tế](reports/evidence/figures/test.svg), [kết quả thí nghiệm](reports/experiment_report.md) hoặc [SQL xây kho](warehouse.sql). Để dùng dashboard HTML tương tác, chạy bước xây kho bên dưới.

> Đã kiểm tra cấu trúc dự án Power BI, mô hình và số liệu nhúng. Chưa kiểm tra trực tiếp Power Query, DAX và hiển thị trong Power BI Desktop. [Chi tiết kiểm chứng](reports/final_report.md)

## Luồng xử lý

```mermaid
flowchart LR
    A["5 CSV Olist"] --> B["SHA-256 và kiểm tra dữ liệu"]
    B --> C["Kho SQLite"]
    C --> D["5 bảng tổng hợp"]
    D --> E["Dashboard HTML"]
    D --> F["Power BI"]
    B --> G["Số đơn theo ngày"]
    G --> H["Dự báo Ridge"]
    H --> F
```

- **Kho dữ liệu** · [pipeline.py](pipeline.py) và [warehouse.sql](warehouse.sql) giữ riêng đơn hàng và từng món hàng. Tiền được cộng theo đơn trước khi nối bảng để tránh đếm một đơn nhiều lần. Kho chỉ xuất kết quả sau 8 phép đối soát.
- **Báo cáo** · [Dashboard HTML](dashboard/) hỗ trợ lọc theo tháng, bang, tìm nhóm hàng và xuất CSV. [Power BI](powerbi/README.md) có 5 bảng, 4 quan hệ và 24 chỉ số DAX.
- **Dự báo** · [Mã nguồn ML](src/) dùng 28 ngày đã chốt để dự báo ngày tiếp theo trên toàn Brazil. Nhãn gồm cả các đơn bị hủy về sau. Chỉ dữ liệu Train được dùng để tính tham số chuẩn hóa và huấn luyện.

## Chạy trên máy cá nhân

Các lệnh dưới đây dùng PowerShell. Môi trường đã kiểm tra là Python 3.11.9 trên Windows x64, chạy CPU.

```powershell
git clone https://github.com/browndiee/RetailFlow.git
cd RetailFlow
```

Nếu đã tải mã nguồn dưới dạng ZIP, hãy giải nén và mở PowerShell trong thư mục chứa `pipeline.py`.

### 1. Cài đặt và thử nhanh với dữ liệu giả

```powershell
python --version
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m pytest -q tests/unit tests/smoke
```

### 2. Xây kho và mở dashboard ngoại tuyến

Tải [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) và đặt 5 CSV gốc trực tiếp trong `data/`. Xem [tên tệp và schema](data/README.md) cùng [SHA-256](data/manifest.json). Git bỏ qua các tệp CSV gốc.

```powershell
& $py pipeline.py
Start-Process .\output\dashboard.html
& $py -m pytest -q
```

Nếu chỉ cần xây kho và dashboard, có thể chạy `python pipeline.py` với Python 3.10+ và thư viện chuẩn. Thư mục `output/` sẽ có `retail.sqlite`, 5 bảng CSV, `quality.json` và `dashboard.html`.

### 3. Huấn luyện và dự báo một ngày

```powershell
& $py -m src.main --stage validate
& $py -m src.main --stage prepare
$run = (& $py -m src.main --stage train | ConvertFrom-Json).run_id
& $py -m src.main --stage evaluate --run-id $run
& $py -m src.main --stage predict --run-id $run --input examples/history.csv
& $py -m src.main --stage report --run-id $run
```

Lệnh huấn luyện tạo ID mới. Với [28 ngày tháng 02/2018](examples/history.csv), mô hình dự báo khoảng **273 đơn** cho ngày 01/03/2018. Thực tế có **277 đơn**. Tệp đầu vào phải có hai cột `day,orders` và 28 ngày liên tiếp. Ngày trùng, thiếu ngày hoặc số đơn âm đều bị từ chối.

## Đánh giá mô hình

Mỗi ngày, mô hình cập nhật lịch sử bằng số đơn đã quan sát rồi dự báo một ngày tiếp theo. Bản đầy đủ dùng 396 ngày Train. Tiêu chí đặt trước là giảm MAE ít nhất 5% so với cùng thứ tuần trước trên Validation và Test.

| Tập | Khoảng thời gian | Số ngày | MAE cùng thứ tuần trước | MAE Ridge | Mức giảm |
|---|---|---:|---:|---:|---:|
| [Validation](reports/evidence/validation/metrics.json) | 01/03–31/05/2018 | 92 | 39,33 | 28,14 | 28,46% |
| [Test](reports/evidence/test/metrics.json) | 01/06–31/07/2018 | 61 | 46,46 | 26,69 | 42,54% |

MAE tính bằng đơn/ngày, càng thấp càng tốt. Các lệnh trên chấm Validation. Kỳ Test đã được [khóa và đánh giá một lần](docs/decisions.md) với mã `20261215T113702Z_ridge_42_bbef0495`. Xem [phương pháp](docs/methodology.md) và [bằng chứng đã lưu](reports/evidence/) để kiểm tra kết quả lịch sử.

## Tài liệu và dữ liệu

- [Tổ chức mã nguồn](docs/architecture.md) · [Hướng dẫn vận hành và nhật ký cục bộ](docs/local_workflow.md) · [Kiểm thử](tests/)
- [Nguồn dữ liệu Olist](data/README.md) · [Giấy phép dữ liệu CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)

Các bảng tổng hợp, biểu đồ và dự báo trong dự án được tạo từ dữ liệu Olist và giữ cùng giấy phép dữ liệu. Nhật ký cá nhân, CSV gốc, kho SQLite và thư mục chạy thí nghiệm được [loại khỏi Git](.gitignore).
