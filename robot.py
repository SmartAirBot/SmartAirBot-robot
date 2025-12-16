import asyncio
import json
import time
import serial
import sys
import base64

import websockets  # pip install websockets
import cv2
from picamera2 import Picamera2

# =========================================================
# ================== 설정 ================================
# =========================================================

# 아두이노 시리얼 포트
ARDUINO_PORT = "/dev/ttyACM0"
BAUD_RATE = 9600

# FastAPI 서버 WebSocket 주소
SERVER_ROBOT_URL = "ws://192.168.1.87:8000/ws/robot"
SERVER_CAMERA_URL = "ws://192.168.1.87:8000/ws/camera-upload"

# 카메라 프레임 전송 간격(초)
FRAME_INTERVAL = 0.12   # ~8fps

# =========================================================
# ================== 아두이노 초기화 ======================
# =========================================================

try:
    ser = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"[ROBOT] 아두이노 연결 성공! ({ARDUINO_PORT})")
except Exception as e:
    print(f"[ROBOT] 아두이노 연결 실패: {e}")
    sys.exit(1)


def send_serial_cmd(cmd: str):
    """아두이노에 명령 전송"""
    try:
        ser.write(cmd.encode())
        print(f"[ARDUINO] ← {cmd}")
    except Exception as e:
        print("[ARDUINO] 명령 전송 실패:", e)


KEY_TO_CMD = {
    "w": "F",
    "s": "B",
    "a": "L",
    "d": "R",
    " ": "S",
    "y": "Y",
    "n": "N",
}

# =========================================================
# ================== 카메라 초기화 ========================
# =========================================================

picam2 = Picamera2()
video_config = picam2.create_video_configuration(
    main={"size": (640, 480), "format": "RGB888"}
)
picam2.configure(video_config)
picam2.start()
print("[CAM] Picamera2 시작!")


def capture_frame_base64() -> str:
    """카메라 프레임 캡처 → JPEG → base64 문자열"""
    frame = picam2.capture_array()
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
    if not ok:
        raise RuntimeError("jpeg encode fail")
    return base64.b64encode(buf.tobytes()).decode("ascii")

# =========================================================
# ================== 서버 메시지 처리 =====================
# =========================================================

def handle_server_message(msg_text: str):
    """서버(/ws/robot)에서 받은 메시지 처리"""
    print(f"[WS-ROBOT] 서버 메시지:", msg_text)

    try:
        msg = json.loads(msg_text)
    except:
        handle_raw_key(msg_text)
        return

    mtype = msg.get("type")

    # manual 명령 처리
    if mtype == "manual":
        cmd = msg.get("cmd")
        key = msg.get("key")

        if cmd is None and key:
            cmd = KEY_TO_CMD.get(str(key)[0].lower())

        if cmd:
            print(f"[ROBOT] 이동명령 수신 → 아두이노: {cmd}")
            send_serial_cmd(cmd)
        return

    # alert 등은 무시
    if mtype == "alert":
        print("[ROBOT] alert 메시지 수신 → 무시")
        return


def handle_raw_key(msg_text: str):
    """서버가 그냥 한글자 보내는 경우(w,a,s,d 등) 처리"""
    if len(msg_text) != 1:
        return

    k = msg_text.lower()
    cmd = KEY_TO_CMD.get(k)

    if cmd:
        print(f"[ROBOT] RAW key {k} → 아두이노: {cmd}")
        send_serial_cmd(cmd)

# =========================================================
# ================== WebSocket 루프 =======================
# =========================================================

async def recv_loop(ws):
    """서버 → 로봇 제어 메시지 수신 루프"""
    while True:
        msg = await ws.recv()
        handle_server_message(msg)


async def send_camera_loop(cam_ws):
    """카메라 프레임을 서버로 지속적으로 전송"""
    while True:
        try:
            b64 = capture_frame_base64()
            await cam_ws.send(b64)
            await asyncio.sleep(FRAME_INTERVAL)
        except Exception as e:
            print("[CAM] 전송 오류:", e)
            await asyncio.sleep(1)


async def robot_main():
    """robot_ws + camera_ws 두 개를 동시에 유지"""
    while True:
        try:
            print(f"[ROBOT] 서버 연결 시도: {SERVER_ROBOT_URL}")
            async with websockets.connect(SERVER_ROBOT_URL, max_size=None) as robot_ws:

                print(f"[CAMERA] 서버 연결 시도: {SERVER_CAMERA_URL}")
                async with websockets.connect(SERVER_CAMERA_URL, max_size=None) as cam_ws:

                    print("[WS] 서버 WebSocket 2개 연결 성공!")
                    await robot_ws.send("robot-online")

                    # 병렬 작업 실행
                    recv_task = asyncio.create_task(recv_loop(robot_ws))
                    cam_task = asyncio.create_task(send_camera_loop(cam_ws))

                    done, pending = await asyncio.wait(
                        [recv_task, cam_task],
                        return_when=asyncio.FIRST_EXCEPTION,
                    )

                    for t in pending:
                        t.cancel()

        except Exception as e:
            print("[WS] 연결 오류:", e)

        print("[WS] 5초 후 재접속...")
        await asyncio.sleep(5)

# =========================================================
# ================== 메인 실행 ============================
# =========================================================

if __name__ == "__main__":
    try:
        asyncio.run(robot_main())
    except KeyboardInterrupt:
        print("종료 요청됨")
    finally:
        try:
            send_serial_cmd("S")
        except:
            pass
        if ser and ser.is_open:
            ser.close()
        picam2.stop()
        print("[ROBOT] 안전 종료 완료")
