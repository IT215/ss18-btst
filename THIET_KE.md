# BÁO CÁO THIẾT KẾ KIẾN TRÚC - BÀI TẬP 5
## Hệ Thống Đăng Ký Workshop Cho Sinh Viên

Báo cáo này trình bày phần phân tích nhu cầu, các quyết định nghiệp vụ và thiết kế cơ sở dữ liệu chi tiết cho hệ thống đăng ký workshop dành cho sinh viên.

---

## PHẦN 1: THIẾT KẾ KIẾN TRÚC

### 1.1. Phân tích nhu cầu

1. **Khách hàng đang gặp vấn đề gì?**
   - Quản lý thủ công bằng Google Form và Excel dẫn đến dữ liệu bị phân tán, mất tính toàn vẹn.
   - Sinh viên đăng ký trùng lặp một workshop nhiều lần.
   - Không kiểm soát được số lượng người tham gia tối đa của workshop (vượt giới hạn đăng ký).
   - Cho phép đăng ký vào các workshop đã đóng hoặc đã hết thời gian.
   - Khó khăn trong việc truy vấn chéo: Sinh viên đã tham gia những workshop nào, và một workshop cụ thể có những sinh viên nào tham gia.
   - Tốn nhiều thời gian và nhân lực để kiểm tra, chuẩn hóa và tổng hợp dữ liệu thủ công.

2. **Người dùng chính của hệ thống là ai?**
   - **Sinh viên:** Người thực hiện đăng ký tham gia các workshop, xem lịch sử và danh sách workshop đã đăng ký.
   - **Nhân viên quản lý đào tạo / Ban tổ chức:** Người tạo workshop, cập nhật trạng thái workshop, quản lý danh sách sinh viên, và xuất danh sách tham gia.

3. **Hệ thống cần giải quyết những chức năng nào?**
   - Quản lý danh sách sinh viên (Thêm, hiển thị).
   - Quản lý danh sách workshop (Thêm, hiển thị danh sách, hiển thị chi tiết).
   - Cho phép sinh viên đăng ký tham gia workshop với đầy đủ các bước kiểm tra hợp lệ.
   - Cho phép hủy đăng ký workshop.
   - Xem danh sách workshop của sinh viên và danh sách sinh viên của workshop.

4. **Chức năng quan trọng nhất là gì?**
   - **Đăng ký workshop (`POST /registrations`):** Đây là chức năng cốt lõi chứa hầu hết các quy tắc nghiệp vụ quan trọng (Business Rules validation) để giải quyết triệt để các vấn đề của khách hàng (tránh trùng lặp, tránh quá tải capacity, kiểm tra trạng thái workshop và sinh viên).

---

### 1.2. Các quyết định nghiệp vụ (Design Decisions)

Dựa trên yêu cầu tự phân tích, dưới đây là các quyết định nghiệp vụ được lựa chọn cho hệ thống:

| Câu hỏi quyết định | Giải pháp được chọn | Lý do quyết định |
| :--- | :--- | :--- |
| **Workshop có các trạng thái nào?** | `DRAFT` (Nháp), `OPEN` (Mở đăng ký), `CLOSED` (Đóng đăng ký), `COMPLETED` (Đã hoàn thành). | Giúp quản lý vòng đời của một workshop. Sinh viên chỉ được đăng ký khi workshop ở trạng thái `OPEN`. |
| **Sinh viên có các trạng thái nào?** | `ACTIVE` (Đang học), `INACTIVE` (Nghỉ học / Tạm dừng). | Để đảm bảo chỉ sinh viên đang hoạt động trong trường mới được đăng ký quyền lợi tham gia workshop. |
| **Khi hủy đăng ký thì xử lý ra sao?** | Đổi trạng thái `Registration` thành `CANCELLED`. Không xóa vật lý. | Giữ lại lịch sử đăng ký phục vụ thống kê, báo cáo tỷ lệ hủy, hành vi tham gia của sinh viên. |
| **Cho phép sinh viên inactive đăng ký?** | **Không**. | Tránh lãng phí suất tham gia của các sinh viên đang hoạt động thực tế. |
| **Cho phép đăng ký khi workshop đã bắt đầu?**| **Không**. Kiểm tra `start_time` với thời gian hiện tại. | Đảm bảo tính nghiêm túc. Đăng ký muộn làm ảnh hưởng đến chất lượng tổ chức workshop. |
| **Khi workshop bị hủy thì xử lý thế nào?** | Cập nhật tất cả các đăng ký của workshop đó sang trạng thái `CANCELLED`. | Để giải phóng sinh viên khỏi workshop đó và làm sạch trạng thái tham gia của sinh viên. |
| **Ràng buộc duy nhất của Email và Student Code?**| Cả `email` và `student_code` đều phải là **DUY NHẤT (UNIQUE)**. | `student_code` là mã định danh học thuật của trường, `email` để liên hệ tránh bị trùng tài khoản. |
| **API trả về dữ liệu phẳng hay lồng nhau?** | Lồng nhau (nested) ở các API truy vấn thông tin chi tiết và quan hệ. Phẳng (flat) ở API danh sách. | Dữ liệu lồng giúp Frontend lấy đủ thông tin trong 1 request (giảm tải số lượng API call). |
| **Chức năng nào cần tách thành Service?** | Nghiệp vụ Đăng ký (`create_registration`) và Hủy đăng ký (`cancel_registration`). | Do có nhiều logic kiểm tra cơ sở dữ liệu phức tạp cần đặt trong transaction để đảm bảo tính nhất quán (Atomicity). |

---

### 1.3. Thiết kế cơ sở dữ liệu

Hệ thống sử dụng cơ sở dữ liệu quan hệ MySQL với 3 bảng chính: `students`, `workshops` và `registrations`.

#### Sơ đồ thực thể mối quan hệ (ERD - Entity Relationship Diagram)

```mermaid
erDiagram
    students ||--o{ registrations : "registers"
    workshops ||--o{ registrations : "has"

    students {
        int id PK "Tự tăng"
        string student_code UK "Mã sinh viên (Duy nhất, Index)"
        string full_name "Họ tên"
        string email UK "Email sinh viên (Duy nhất)"
        string status "ACTIVE hoặc INACTIVE"
    }

    workshops {
        int id PK "Tự tăng"
        string title "Tiêu đề"
        string description "Mô tả chi tiết"
        int maximum_participants "Số lượng tham gia tối đa"
        string status "DRAFT, OPEN, CLOSED, COMPLETED"
        datetime start_time "Thời gian diễn ra"
    }

    registrations {
        int id PK "Tự tăng"
        int student_id FK "Khóa ngoại đến students.id"
        int workshop_id FK "Khóa ngoại đến workshops.id"
        datetime registered_at "Thời gian đăng ký"
        string status "REGISTERED hoặc CANCELLED"
    }
```

- **Mối quan hệ:**
  - `students` và `workshops` có quan hệ Nhiều - Nhiều (Many-to-Many) thông qua bảng trung gian `registrations`.
  - Một `Student` có thể đăng ký nhiều `Registration`.
  - Một `Workshop` có thể có nhiều `Registration`.
  - Ràng buộc kết hợp duy nhất: Tại một thời điểm, một cặp `(student_id, workshop_id)` chỉ được phép có tối đa một bản ghi ở trạng thái `REGISTERED` để tránh đăng ký trùng lặp.
