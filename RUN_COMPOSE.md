# Hướng dẫn khởi chạy Analytics Service (Nhóm B5)

## 1. Yêu cầu hệ thống
- Đã cài đặt Docker và Docker Compose.
- Đã cài đặt Radmin VPN và join mạng lớp.

## 2. Các bước chạy
1. Đổi tên file `.env.example` thành `.env` và điền IP Radmin thực tế của nhóm.
2. Mở terminal tại thư mục này, chạy lệnh:
   `docker compose up -d --build`
3. Kiểm tra container:
   `docker compose ps`
4. Kiểm tra service:
   `curl http://localhost:8000/health`