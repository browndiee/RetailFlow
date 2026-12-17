# Hồ sơ dữ liệu Olist

Nguồn [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Theo README đi cùng dự án, 5 tệp thuộc [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). RetailFlow tổng hợp dữ liệu và tính dự báo, giữ ghi nguồn và cùng giấy phép dữ liệu. Không dùng cho mục đích thương mại.

**Bản `olist-5csv-v1`** được kiểm kê trong thư mục dự án ngày 15/12/2026. Ngày tải ban đầu và số phiên bản Kaggle không có trong hồ sơ. Nhận diện theo năm SHA-256 đầy đủ trong [manifest.json](manifest.json). Nếu thiếu, tải bộ dữ liệu từ trang nguồn và giải nén 5 tệp `olist_<tên>_dataset.csv` trực tiếp vào `data/`. Không mở rồi lưu lại bằng Excel. Đối chiếu bằng `python -m src.main --stage validate`. Sai dù một byte sẽ dừng. Với nguồn mới cần lập phiên bản mới và kiểm tra lại bộ số đối chiếu.

## Vị trí sau khi giải nén

```text
data/
├── manifest.json
├── olist_customers_dataset.csv
├── olist_orders_dataset.csv
├── olist_order_items_dataset.csv
├── olist_products_dataset.csv
└── olist_sellers_dataset.csv
```

## Hợp đồng tệp

CSV UTF-8, dấu phẩy, có tiêu đề, đúng thứ tự trong [validation.py](../src/data/validation.py). Mã định danh gồm 32 ký tự hex thường. Khóa bưu chính là chuỗi 5 chữ số, bang là mã 2 chữ. Thời gian giữ nguyên theo nguồn, không đổi múi giờ.

| Tệp | Dòng gốc | Khóa và trường chính | Thiếu hoặc bất thường |
|---|---:|---|---|
| customers | 99.441 | customer_id duy nhất, customer_unique_id nhận diện người mua, tiền tố ZIP, thành phố, bang | Không trống |
| sellers | 3.095 | seller_id duy nhất, tiền tố ZIP, thành phố, bang | Không trống |
| products | 32.951 | product_id duy nhất, nhóm, độ dài tên và mô tả, số ảnh, khối lượng g và kích thước cm | 610 thiếu nhóm, độ dài và số ảnh. 2 thiếu khối lượng và kích thước. Nhóm trống vào unknown. |
| orders | 99.441 | order_id duy nhất, customer_id, trạng thái, ngày giờ mua, duyệt, bàn giao, giao khách, hẹn giao | Ngày mua bắt buộc. Thiếu ngày nhận hoặc ngày hẹn thì không tính tỷ lệ trễ. Hai đơn có ngày bàn giao cho bên vận chuyển trước ngày mua được ghi cảnh báo. |
| order_items | 112.650 | order_id + order_item_id nguyên dương, product_id, seller_id, hạn gửi, price và freight_value bằng BRL | Tiền không âm, quy đổi chính xác sang centavo nguyên. Không có trường trống. |

Kiểm tra khóa, quan hệ, ngày không hợp lệ, trạng thái, số hữu hạn, số cột và số dòng trước xuất. Bảng raw giữ nguyên chuỗi. Kho giữ đủ 99.441 đơn và 112.650 dòng hàng. Có 110.197 sản phẩm thuộc đơn đã giao. Xem [quality.json của bản tham chiếu](../reports/evidence/quality.json) để tra số thiếu từng cột và số dòng từng mart.

Dự báo chỉ đọc ngày mua và khóa đơn chống trùng. Trong 99.441 đơn có 92.580 đơn thuộc khoảng nghiên cứu, 6.861 ngoài khoảng. Có 573 ngày phát sinh đơn trong 577 ngày lịch của khoảng nghiên cứu. Bốn ngày không thấy đơn được gán 0 với giả định nguồn đầy đủ. 28 ngày đầu làm lịch sử. Còn 549 ngày mục tiêu. Không có thông tin về thời gian hệ thống nguồn ghi nhận muộn.

Thư mục `processed/` chứa các tệp có thể tạo lại bằng `prepare`. Giữ bản nguồn ở vị trí hiện có để lệnh cũ tiếp tục chạy.
