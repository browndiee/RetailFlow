# Đo lường bán lẻ và dự báo

## Quy tắc nghiệp vụ

Thời gian báo cáo là tháng đặt. Một đơn 100 và 50 BRL, phí 12 BRL đóng góp 150 BRL và một đơn vào giá trị trung bình nếu đã giao. Nếu hủy, đơn chỉ góp vào tổng đơn và số hủy. Tiền hàng khác lợi nhuận và không phản ánh hoàn tiền. Trễ khi ngày nhận lớn hơn ngày dự kiến, bỏ giờ. Tỷ lệ chỉ dùng đơn đã giao đủ cả hai ngày. Mẫu số bằng 0 hiển thị trống hoặc dấu gạch ngang.

## Dự báo tại cuối ngày

Một mẫu là ngày mục tiêu t toàn Brazil. Đầu vào dùng số đơn phát sinh theo ngày, không dùng giao hàng, trạng thái hay tổng thanh toán. Giả định chốt đủ dữ liệu đến t−1 trước khi bố trí ca cho t. Lấy toàn bộ lịch sử 28 ngày trước t theo thứ tự. Ngày bị thiếu trong chuỗi nguồn được gán 0. Đầu vào dự đoán do người dùng cung cấp phải đủ lịch liên tục, tránh hiểu nhầm thiếu dòng là 0.

| Biến | Giá trị | Có thể biết lúc nào |
|---|---|---|
| lag7, lag1 | Số đơn của t−7, t−1 | Sau khi chốt ngày tương ứng |
| mean7, mean28 | Trung bình của 7 hoặc 28 ngày kết thúc tại t−1 | Cuối ngày t−1 |
| mon đến sat | Sáu cờ thứ trong tuần cho t, Chủ nhật là mốc | Biết trước từ lịch |

Ví dụ lịch sử ngày 1–28/01/2024 có lần lượt 1–28 đơn. Dự báo thứ Hai 29/01 dùng lag7 = 22, lag1 = 28, hai trung bình 25 và 14,5. Cờ thứ Hai bằng 1. Ca này được kiểm bằng tay trong `tests/unit/test_data.py`.

Mẫu chia theo ngày đích, các tập không trùng ngày. Dự báo cuốn chiếu một ngày. Giá trị thực đã chốt của ngày Test trước được phép làm đầu vào cho ngày kế tiếp. Không dùng nhãn cùng ngày hoặc sau ngày đích. Không fit lại. Không hiểu 61 dự báo này là dự báo một lượt cho 61 ngày.

Ma trận N × 10 dạng float64. Chuẩn hóa bằng trung bình và độ lệch chuẩn tổng thể trên Train, thay độ lệch bằng 1 nếu cột hằng. Ridge có 10 trọng số và hệ số chặn, giải hệ tuyến tính một lần để tối thiểu hóa tổng bình phương sai số cộng 10 lần tổng bình phương trọng số. Không phạt hệ số chặn. Đầu ra N số thực không âm theo đơn/ngày, cắt phần âm tại 0. Dừng khi có giá trị không hữu hạn. Không có epoch, gradient hay trạng thái optimizer. Mô hình rút gọn chỉ dùng lag7 để đo đóng góp chung của nhóm biến bổ sung trên Validation.

Cùng thứ tuần trước dự báo đúng giá trị lag7. Mỗi ngày có trọng số bằng nhau. MAE là trung bình trị tuyệt đối của dự báo trừ thực tế. RMSE là căn trung bình bình phương sai số. R² bằng 1 trừ tỷ lệ tổng bình phương sai số trên tổng bình phương độ lệch so với trung bình thực tế. R² không xác định khi nhãn không đổi. Mức cải thiện bằng 1 − MAE Ridge / MAE mốc, không xác định nếu mốc bằng 0. Nhóm hai đầu lấy tròn lên 10% số ngày theo số đơn, phá hòa theo ngày.

Các tệp [quyết định](decisions.md) và [chỉ mục](../experiments/registry.csv) ghi giao thức và lần chạy. Seed 42 được ghi nhận. Thuật toán xác định, không cần lặp seed. Thư viện đại số tuyến tính hoặc máy khác có thể làm thay đổi vài chữ số cuối. Dung sai so khớp dự đoán sau nạp là 10⁻⁸ đơn. Không áp dụng phân loại, thị giác máy tính, NLP, GPU, notebook hoặc triển khai dịch vụ.
