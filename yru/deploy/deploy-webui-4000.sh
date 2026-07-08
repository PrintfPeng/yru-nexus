#!/usr/bin/env bash
# Deploy อิสระ: Open WebUI ใหม่ที่พอร์ต 4000 บน 10.20.41.108
# ไม่แตะต้อง container/volume/โฟลเดอร์เดิมใดๆ บนเครื่อง
set -euo pipefail

PROJECT_DIR=/home/yruadmin/open-webui-4000

echo "== Step 1: สร้างโฟลเดอร์โปรเจ็ค =="
mkdir -p "$PROJECT_DIR"
cd "$PROJECT_DIR"

echo "== Step 2: เขียน docker-compose.yml =="
cat > docker-compose.yml << 'EOF'
version: "3.8"

services:
  open-webui-4000:
    image: ghcr.io/open-webui/open-webui:main
    container_name: open-webui-4000
    restart: always
    ports:
      - "4000:8080"
    volumes:
      - open-webui-4000-data:/app/backend/data
    environment:
      - OPENAI_API_BASE_URL=http://10.20.41.108:8005/v1
      - OPENAI_API_KEY=dummy
      - WEBUI_NAME=YRU AI Assistant
      - WEBUI_URL=http://10.20.41.108:4000
      - ENABLE_SIGNUP=true
      - DEFAULT_USER_ROLE=user

volumes:
  open-webui-4000-data:
    name: open-webui-4000-data
EOF

echo "== Step 3: Pull image และเริ่ม container =="
if command -v docker-compose >/dev/null 2>&1; then
  DC="docker-compose"
else
  DC="docker compose"
fi
$DC pull
$DC up -d

echo "== Step 4: ตรวจสถานะ =="
docker ps | grep open-webui-4000 || { echo "ERROR: container ไม่ทำงาน"; exit 1; }

echo "-- รอ Open WebUI พร้อม (boot ครั้งแรกใช้เวลาสักครู่) --"
for i in $(seq 1 30); do
  code=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:4000 || true)
  if [ "$code" = "200" ]; then break; fi
  sleep 2
done
echo "HTTP status ที่ localhost:4000 = $code (คาดหวัง: 200)"

echo "== Step 5: Firewall (เฉพาะเมื่อ UFW เปิดอยู่) =="
if command -v ufw >/dev/null 2>&1 && sudo -n ufw status 2>/dev/null | grep -q "Status: active"; then
  sudo -n ufw allow 4000/tcp && sudo -n ufw reload
  echo "เปิดพอร์ต 4000/tcp ใน UFW แล้ว"
else
  echo "UFW ไม่ได้เปิดใช้ (หรือ sudo ต้องใส่รหัสผ่าน) — ข้ามขั้นตอนนี้"
fi

echo "== Step 6: ตรวจการเชื่อมต่อ backend จากใน container =="
docker exec open-webui-4000 curl -s --max-time 10 \
  http://10.20.41.108:8005/smart-router/health || echo "(ตรวจ health endpoint ไม่ผ่าน — ดูหมายเหตุ)"
echo

echo "== Isolation check: ทั้งสอง instance ต้องทำงานคู่กัน =="
docker ps --format 'table {{.Names}}\t{{.Ports}}\t{{.Status}}' | grep -i webui || true

echo "== DONE =="
