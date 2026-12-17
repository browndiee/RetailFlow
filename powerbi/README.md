# RetailFlow · Mở dự án Power BI

1. Giải nén trọn thư mục vào đường dẫn ngắn nếu dùng ZIP. Giữ `RetailFlow.pbip`, `RetailFlow.Report/` và `RetailFlow.SemanticModel/` cạnh nhau.
2. Dùng Power BI Desktop trên Windows, mở [RetailFlow.pbip](RetailFlow.pbip). Có thể mở trực tiếp [definition.pbir](RetailFlow.Report/definition.pbir) bằng Desktop. Xem [hướng dẫn PBIR của Microsoft](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report).
3. Chọn **Home → Refresh** để Power Query nạp dữ liệu từ bản chụp đã nhúng. Dự án không kèm bộ nhớ đệm `cache.abf`, nên khi mới mở biểu đồ có thể trống. [Microsoft mô tả cách nạp dữ liệu dự án](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset).
4. Đợi tải xong, bỏ lọc, kiểm tra số bên dưới. Nếu muốn một tệp duy nhất, lưu bản sao bằng **Save As** và chọn định dạng Power BI Desktop (.pbix). [Hướng dẫn dự án Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview).

## Bốn trang nên xem

| Trang | Cách đọc | Giá trị để đối chiếu |
|---|---|---|
| 01 · Tổng quan kinh doanh | Lọc theo tháng đặt và bang khách hàng. Doanh số chỉ gồm giá trị hàng đã giao. | Toàn kỳ có 99.441 đơn, 13.221.498,11 BRL và trung bình 137,04 BRL mỗi đơn đã giao. |
| 02 · Chất lượng giao hàng | Chọn tháng 2018-03 và bang SP. Tỷ lệ tính lại theo tổng đơn đủ ngày. | 280 / 2.971 = 9,42%. Bỏ bộ lọc bang để thấy 1.328 / 7.003 = 18,96%. |
| 03 · Danh mục sản phẩm | Xóa lọc. Chọn nhóm trên biểu đồ thanh để theo dõi doanh số các tháng. | `beleza_saude` dẫn đầu với 1.233.131,72 BRL. Một đơn nhiều nhóm được tính một lần trong từng nhóm. |
| 04 · Dự báo đơn ngày kế tiếp | Trang riêng cho 61 ngày Test toàn Brazil. Lọc theo tháng dự báo hoặc ngày thường và cuối tuần. | MAE Ridge 26,69 đơn/ngày, mốc cùng thứ tuần trước 46,46. Giảm 42,54%. |

Ba trang đầu dùng chung bộ lọc tháng và bang. Trang dự báo dùng mô hình toàn quốc nên không áp bộ lọc bang. Dự báo ngày 18/07/2018 thấp hơn thực tế 112,67 đơn. Khi lập ca nên xem thêm ngày cao điểm.

## Phạm vi và cách cập nhật

Mô hình Import chứa 5 bảng, 24 measure DAX và 4 quan hệ một chiều. `Months` và `States` lọc hai bảng `Sales` và `Categories`. `Forecast` đứng riêng. Dữ liệu trong các truy vấn M được nén từ 565 dòng theo tháng và bang, 11.672 dòng theo tháng, bang và nhóm, cùng kết quả Test của lần chạy `20261215T113702Z_ridge_42_bbef0495`. Không có ID đơn, người mua, người bán, đường dẫn cá nhân hay yêu cầu kết nối đám mây.

**Refresh đọc lại bản chụp nhúng.** Khi cần thay số liệu, từ thư mục gốc RetailFlow, chạy lệnh xuất sang thư mục mới như trong README gốc. Không ghi đè bản đã chỉnh trong Desktop. Nếu chuyển sang nguồn khác, cần kiểm tra lại manifest, phép chia và kết quả dự báo trên cùng nguồn.

Đã kiểm tra 50 tệp dự án theo lược đồ Microsoft, nạp mô hình bằng Microsoft Analysis Services Tabular Object Model 19.120.4 ở chế độ Power BI, đối chiếu dữ liệu với SQLite và kiểm tra tham chiếu cột, measure, kích thước và vị trí biểu đồ. Chưa chạy Power Query, DAX và kết xuất trong Power BI Desktop trên máy tạo dự án. Các giá trị đối chiếu được tính từ dữ liệu nguồn và dự đoán lưu sẵn.

Dữ liệu từ [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), bản tổng hợp và dự báo do RetailFlow thực hiện theo [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
