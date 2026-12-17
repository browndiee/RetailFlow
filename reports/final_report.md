# RetailFlow · Báo cáo bàn giao ngày 16/12/2026

[Power BI](../powerbi/README.md) · [Đóng gói và xem nhật ký](../docs/local_workflow.md) · [Mã dashboard](../dashboard/) · [Lệnh tái lập](../README.md)

## Kết quả kinh doanh

Trong 99.441 đơn có 96.478 đơn đã giao và 625 đơn hủy. Tổng tiền hàng đã giao là **13.221.498,11 BRL**. Đơn trung bình là 137,04 BRL, chưa tính phí giao, chi phí hoặc hoàn tiền. Tháng có doanh số cao nhất là 11/2017 với 987.765,37 BRL. Nhóm `beleza_saude` đứng đầu với 1.233.131,72 BRL. Có thể đối chiếu ở [bảng tháng](evidence/mart_monthly.csv) và trang Danh mục trong [Power BI](../powerbi/README.md).

Trong 96.470 đơn đã giao đủ ngày, 6.534 đơn trễ, tương đương **6,77%**. Với ngưỡng tối thiểu 500 đơn đủ ngày, 03/2018 có tỷ lệ cao nhất, 1.328 / 7.003 = 18,96%. Ở bang SP cùng kỳ, 280 / 2.971 = 9,42%. Chênh lệch này mô tả dữ liệu quan sát, chưa xác định nguyên nhân. Sau khi xây kho, xem `output/mart_state_month.csv` hoặc trang Giao hàng trong Power BI.

## Dự báo để lập kế hoạch

Mã lần chạy đầy đủ **`20261215T113702Z_ridge_42_bbef0495`**, split `5b1294edeaccd1dc`. Đã [khóa cấu hình](../docs/decisions.md) trước khi mở Test. Đối chiếu [mốc chia và dấu vân tay dữ liệu](evidence/split.json), [cấu hình](evidence/config.yaml) và [dự báo từng ngày](evidence/test/predictions.csv). Gói mã và danh sách checksum của mỗi lần chạy được lưu cục bộ.

| Tập và mô hình | Ngày | MAE ↓ | RMSE ↓ | R² ↑ |
|---|---:|---:|---:|---:|
| Validation · cùng thứ tuần trước | 92 | 39,33 | 54,33 | 0,1908 |
| Validation · Ridge | 92 | 28,14 | 36,42 | 0,6364 |
| Test · cùng thứ tuần trước | 61 | 46,46 | 58,01 | −0,2609 |
| Test · Ridge | 61 | 26,69 | 34,62 | 0,5510 |

Đơn vị MAE và RMSE là đơn/ngày, R² không có đơn vị. Mức giảm MAE **28,46% trên Validation** và **42,54% trên Test** vượt tiêu chí 5% đặt trước. Kết luận chỉ áp dụng cho dự báo từng ngày với lịch sử cập nhật. Đây là một kỳ đánh giá lịch sử. Bảng tháng có sẵn trước dự án đã tổng hợp cả giai đoạn này, còn việc fit và lựa chọn không dùng nhãn ngày Test.

![Dự báo Test từ 01/06 đến 31/07/2018, toàn Brazil](evidence/figures/test.svg)

Ví dụ 18/07/2018, dự báo 194,33 so với thực tế 307 đơn. Mô hình có thể làm thiếu công suất vào ngày cao điểm. [Phân tích lỗi](error_analysis.md) và [báo cáo thí nghiệm](experiment_report.md) nêu cả biến thể không cải thiện và giới hạn suy rộng. Chưa có xác thực trên dữ liệu vận hành hiện tại.

## Checklist nghiệm thu

| Trạng thái | Hạng mục và bằng chứng |
|---|---|
| ĐẠT | Mô tả quyết định, nguồn, thời điểm dự đoán, tiêu chí và điểm đối chiếu trong [README](../README.md) và [phương pháp](../docs/methodology.md). |
| ĐẠT | Xác minh 5 SHA-256, kiểm tra miền, khóa, quan hệ và 8 phép đối soát. [Hồ sơ dữ liệu](../data/README.md) và [kết quả](evidence/quality.json). Giữ nguyên 5 CSV và hai mart ban đầu khớp từng byte. |
| ĐẠT | `python pipeline.py` xây lại kho. `python -m unittest -v` đạt cả 2 kiểm thử gốc. `python -m pytest -q` đạt **42/42**, không bỏ qua. Hai kiểm thử gốc nằm trong 42 kiểm thử này. |
| ĐẠT | Môi trường ảo Python 3.11.9 cài từ wheel có sẵn. `pip check` không phát hiện xung đột. Cài trực tiếp từ PyPI trên máy này gặp lỗi chứng chỉ. |
| ĐẠT | Đã chạy validate, prepare, train nhanh và đầy đủ, evaluate Validation, predict, lock, evaluate Test một lần và report. Hai run riêng, [registry.csv](../experiments/registry.csv). Train và Validation không nhận nhãn Test để fit hoặc chọn. |
| ĐẠT | [Ví dụ dự đoán](../examples/history.csv) nạp độc lập khớp 272,6850070114308 đơn cho 01/03/2018. Toàn bộ 92 ngày Validation được so trong dung sai 10⁻⁸. Nhật ký chi tiết nằm trong thư mục của lần chạy trên máy huấn luyện. |
| ĐẠT | Kiểm tra giao diện HTML trên desktop và chiều rộng 390 px, lọc 03/2018 và SP, đổi trang, tìm danh mục và kích hoạt xuất CSV, đối chiếu SQL. Đã thử tìm kiếm prompt riêng trong nhật ký. |
| ĐẠT | 50 tệp theo lược đồ Microsoft. Tabular Object Model đọc được 5 bảng, 4 quan hệ, 24 measure DAX. Đã kiểm tra 40 thành phần trên 4 trang, tham chiếu và tọa độ. Đã đối chiếu toàn bộ 565 + 11.672 dòng kinh doanh với SQLite và MAE của 61 ngày nhúng. Sau giải nén ZIP, 52 tệp khớp SHA-256 với bản tại chỗ. |
| CHƯA KIỂM TRA | Không tìm thấy Power BI Desktop trên máy. Chưa chạy Refresh bằng Power Query, thực thi DAX, xem hình hiển thị trong Desktop hoặc lưu thành PBIX. Sử dụng [hướng dẫn và mốc đối chiếu](../powerbi/README.md). |
| N/A | Không huấn luyện mạng neural, không cần GPU, không mở API, không lập lịch, không phát hành ra ngoài. |

## Kiểm chứng Power BI độc lập

Chạy từ gốc dự án. Phần kiểm tra JSON dùng Python có các gói tùy chọn trong [requirements-powerbi.txt](../requirements-powerbi.txt). Trên máy bàn giao, đây là trình thông dịch `python` hệ thống. Kiểm tra TOM dùng PowerShell 7 với thư viện [Microsoft.AnalysisServices 19.120.4](https://www.nuget.org/packages/Microsoft.AnalysisServices/19.120.4) trong `artifacts/tom/package/lib/net8.0`. Có thể truyền đường dẫn khác qua `-Library`. Các lệnh này chỉ cần khi kiểm định tệp.

```powershell
.\scripts\fetch_schemas.ps1
python -m scripts.validate_powerbi
.\scripts\verify_model.ps1
.\.venv\Scripts\python.exe -m pytest -q tests/integration/test_powerbi.py tests/integration/test_package.py
```

Bản ZIP cục bộ `RetailFlow-PowerBI.zip` đã kiểm tra ngày 16/12/2026 có SHA-256 `0c76798ce40e92125ff5794c92bf9c2ac801cc44265af07ca222c87d1ed5b476`. [Tạo gói mới](../docs/local_workflow.md) từ thư mục Power BI. ZIP chỉ chứa báo cáo, mô hình và hướng dẫn. Mã băm của gói mới có thể khác do thời gian sửa tệp. Nguồn [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), bản tổng hợp và dự báo theo [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
