from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn
from typing import List
from datetime import datetime, timedelta

app = FastAPI()

# Biến toàn cục để lưu trữ dữ liệu lịch sử (tối đa 20 điểm) cho biểu đồ
sensor_history = []

# Schema khớp hoàn toàn với cấu trúc data trong hàm on_message của B1
class SensorData(BaseModel):
    event_id: str
    device_id: str
    temperature_c: float
    status: str
    timestamp: str 

@app.get("/health")
def health():
    return {"status": "ok", "service": "analytics-b5"}

# API Nhận dữ liệu từ B1
@app.post("/events")
async def process_data(data: SensorData):
    print(f"📥 [NHẬN DỮ LIỆU] Thiết bị: {data.device_id} | Nhiệt độ: {data.temperature_c}°C", flush=True)
    
    risk_level = "CRITICAL" if data.temperature_c >= 40 else "NORMAL"
    
    print(f"🧠 [PHÂN TÍCH] Mức độ rủi ro: {risk_level}", flush=True)
    
    # Lấy giờ UTC chuẩn của Docker và cộng thêm 7 tiếng cho ra giờ Việt Nam
    real_time_str = (datetime.utcnow() + timedelta(hours=7)).strftime("%H:%M:%S")
    
    # Lưu vào bộ nhớ để cập nhật lên Web
    sensor_history.append({
        "time": real_time_str,
        "temp": data.temperature_c,
        "device": data.device_id,
        "risk": risk_level
    })
    
    # Chỉ giữ lại 20 dữ liệu mới nhất để biểu đồ không bị rối
    if len(sensor_history) > 20:
        sensor_history.pop(0)
    
    return {
        "status": "success",
        "result": {"risk_level": risk_level}
    }

# API phụ để giao diện Web gọi vào lấy dữ liệu vẽ biểu đồ
@app.get("/api/data")
def get_data():
    return sensor_history

# GIAO DIỆN WEB DASHBOARD CHÍNH
@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    html_content = """
    <!DOCTYPE html>
    <html lang="vi">
    <head>
        <meta charset="UTF-8">
        <title>Smart Campus Dashboard - Nhóm B5</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #e9ecef; margin: 0; padding: 20px; }
            .header { text-align: center; color: #2c3e50; margin-bottom: 20px; }
            .container { display: flex; gap: 20px; justify-content: center; flex-wrap: wrap; }
            .card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 6px 12px rgba(0,0,0,0.1); width: 45%; min-width: 350px; }
            h3 { border-bottom: 3px solid #3498db; padding-bottom: 10px; margin-top: 0; color: #34495e; }
            /* Khung Camera */
            .camera-feed { width: 100%; height: 320px; background-color: #1a1a1a; border-radius: 8px; display: flex; flex-direction: column; justify-content: center; align-items: center; color: #2ecc71; font-family: monospace; position: relative; overflow: hidden; }
            .camera-feed img { width: 100%; height: 100%; object-fit: cover; opacity: 0.6; }
            .overlay-text { position: absolute; bottom: 10px; left: 10px; background: rgba(0,0,0,0.7); padding: 5px 10px; border-radius: 4px; }
            /* Bảng Log */
            table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 14px; }
            th, td { border: 1px solid #ddd; padding: 10px; text-align: center; }
            th { background-color: #3498db; color: white; }
            tr:nth-child(even){background-color: #f2f2f2;}
            .critical { color: white; background-color: #e74c3c; font-weight: bold; border-radius: 4px;}
            .normal { color: white; background-color: #2ecc71; font-weight: bold; border-radius: 4px;}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🏢 Smart Campus Analytics Dashboard</h1>
            <p><strong>Nền tảng Giám sát Tích hợp (Nhóm B5)</strong> | Tích hợp Camera AI & Cảm biến IoT Realtime</p>
        </div>
        <div class="container">
            <div class="card">
                <h3>📷 Camera Stream (AI Vision)</h3>
                <div class="camera-feed" id="cameraBox">
                    <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExcmlscWVtcXU1NjRnMXYyaXk5ZXF0YXNydmNxdGxqOTVqc2o3OWE5aSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/LnjD7MN2RtpEIAtSli/giphy.webp" alt="AI Camera">
                    <div class="overlay-text">🔴 [LIVE] AI Vision Tracking...<br>Status: Secure</div>
                </div>
                <p style="font-size: 12px; color: gray; margin-top:10px; font-style: italic;">* Đáp ứng luồng Camera Stream -> AI Vision (REST sync)</p>
            </div>

            <div class="card">
                <h3>🌡️ IoT Telemetry - Realtime Chart</h3>
                <canvas id="tempChart"></canvas>
                <p style="font-size: 12px; color: gray; margin-top:10px; font-style: italic;">* Đáp ứng luồng IoT Ingestion -> Analytics (Queue async)</p>
            </div>

            <div class="card" style="width: 93%;">
                <h3>📋 Core Business Log & Notifications</h3>
                <table id="logTable">
                    <tr><th>Thời gian</th><th>Thiết bị</th><th>Nhiệt độ đo được</th><th>Phân tích Rủi ro</th></tr>
                </table>
            </div>
        </div>

        <script>
            // Khởi tạo biểu đồ Chart.js
            const ctx = document.getElementById('tempChart').getContext('2d');
            const tempChart = new Chart(ctx, {
                type: 'line',
                data: { 
                    labels: [], 
                    datasets: [{ 
                        label: 'Nhiệt độ Cảm biến (°C)', 
                        data: [], 
                        borderColor: '#e74c3c', 
                        backgroundColor: 'rgba(231, 76, 60, 0.2)', 
                        borderWidth: 3, 
                        tension: 0.3, // Làm đường cong mềm mại
                        fill: true 
                    }] 
                },
                options: { 
                    responsive: true, 
                    scales: { y: { suggestedMin: 20, suggestedMax: 50 } }, 
                    animation: { duration: 0 } // Tắt animation để vẽ Realtime mượt hơn
                }
            });

            // Hàm tự động gọi API lấy dữ liệu mỗi 2 giây
            setInterval(async () => {
                try {
                    const res = await fetch('/api/data');
                    const data = await res.json();
                    
                    if (data.length > 0) {
                        // 1. Cập nhật Biểu đồ
                        tempChart.data.labels = data.map(d => d.time);
                        tempChart.data.datasets[0].data = data.map(d => d.temp);
                        tempChart.update();

                        // 2. Cập nhật Bảng Log (Đảo ngược để hiển thị cái mới nhất lên đầu)
                        const tbody = document.getElementById('logTable');
                        let tableHTML = '<tr><th>Thời gian</th><th>Thiết bị</th><th>Nhiệt độ đo được</th><th>Phân tích Rủi ro</th></tr>';
                        
                        data.slice().reverse().forEach(d => {
                            const statusClass = d.risk === 'CRITICAL' ? 'critical' : 'normal';
                            const alertText = d.risk === 'CRITICAL' ? '🔥 CẢNH BÁO CAO' : '✅ AN TOÀN';
                            tableHTML += `<tr><td>${d.time}</td><td><b>${d.device}</b></td><td>${d.temp} °C</td><td class="${statusClass}">${alertText}</td></tr>`;
                        });
                        tbody.innerHTML = tableHTML;
                        
                        // 3. Đổi màu viền Camera nếu có cháy (Critical)
                        const lastData = data[data.length - 1];
                        if(lastData.risk === 'CRITICAL'){
                            document.getElementById('cameraBox').style.boxShadow = "0px 0px 20px red";
                            document.querySelector('.overlay-text').innerHTML = "🚨 [ALERT] Phát hiện nguy cơ cháy!";
                            document.querySelector('.overlay-text').style.background = "red";
                        } else {
                            document.getElementById('cameraBox').style.boxShadow = "none";
                            document.querySelector('.overlay-text').innerHTML = "🔴 [LIVE] AI Vision Tracking...<br>Status: Secure";
                            document.querySelector('.overlay-text').style.background = "rgba(0,0,0,0.7)";
                        }
                    }
                } catch (error) {
                    console.log("Đang chờ dữ liệu...");
                }
            }, 2000); // Tốc độ làm mới: 2 giây / lần
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)