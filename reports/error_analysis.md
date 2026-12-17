# Những ngày dễ dự báo thiếu

**20261215T113702Z_ridge_42_bbef0495 · Test · 01/06–31/07/2018 · 61 ngày**. Chênh lệch có dấu bằng dự báo trừ số đơn thực. Giá trị âm nghĩa là dự báo thiếu. Tính theo đơn/ngày từ [dự đoán đã lưu](evidence/test/predictions.csv) và [chỉ số nhóm](evidence/test/metrics.json).

| Nhóm | Ngày | MAE tuần trước | MAE Ridge | Chênh lệch trung bình Ridge |
|---|---:|---:|---:|---:|
| Tất cả | 61 | 46,46 | 26,69 | −8,62 |
| Thứ Hai đến thứ Sáu | 43 | 51,05 | 30,94 | −10,60 |
| Cuối tuần | 18 | 35,50 | 16,55 | −3,87 |
| 10% thấp nhất | 7 | 62,00 | 32,75 | +32,75 |
| 10% cao nhất | 7 | 67,14 | 54,91 | −54,91 |

Hai nhóm cực trị lấy tròn lên 10% và có thể trùng nhóm ngày thường hoặc cuối tuần. Không cộng các hàng. Mức giảm sai số trung bình trên Test đi kèm xu hướng dự báo thấp ở ngày đông đơn và cao ở ngày ít đơn. Cả 7 ngày đông nhất đều bị dự báo thiếu.

| Ngày | Thực tế | Tuần trước | Ridge | Sai số tuyệt đối Ridge |
|---|---:|---:|---:|---:|
| 24/07/2018 | 271 | 221 | 269,40 | 1,60 |
| 18/07/2018 | 307 | 127 | 194,33 | 112,67 |

Nếu bố trí công suất theo điểm dự báo ngày 18/07, phần thiếu tương đương khoảng 113 đơn. Không quy đổi thành số nhân viên vì chưa có năng suất theo ca. Nên giữ quyền điều chỉnh thủ công khi có chiến dịch bán hàng hoặc sự kiện lớn.

![Phân bố phần dư trên Test](evidence/figures/test_errors.svg)

**Giả thuyết cần kiểm tra**. Trung bình trượt có thể phản ứng chậm khi nhu cầu thay đổi đột ngột. Chưa có bằng chứng về nguyên nhân của từng ngày. Một thí nghiệm sau có thể so sánh thêm lịch sự kiện đã biết trước với cùng mô hình trên các cửa sổ Validation theo thời gian. Cần dữ liệu mới để đánh giá độc lập sau thay đổi. Không sửa trọng số hay ngưỡng dựa trên 61 ngày đã mở.
