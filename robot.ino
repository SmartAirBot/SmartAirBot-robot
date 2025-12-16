/*
  프로젝트명: SMART AIR Bot - 근육(모터) 제어 펌웨어
  작성일: 2023.XX.XX
  설명: 라즈베리파이로부터 시리얼 통신으로 단일 문자 명령(F, B, L, R, S)을 받아
        L298N 모터 드라이버를 제어하여 바퀴를 움직입니다.
*/// --- 핀 번호 설정 (배선과 반드시 일치해야 함) ---
// 왼쪽 모터 (Motor A) 제어 핀
const int ENA_L = 9;  // PWM 속도 제어 핀 (반드시 ~물결표시가 있는 PWM 핀 사용)
const int IN1_L = 8;  // 방향 제어 핀 1
const int IN2_L = 7;  // 방향 제어 핀 2// 오른쪽 모터 (Motor B) 제어 핀
const int ENA_R = 3;  // PWM 속도 제어 핀 (~물결표시 PWM 핀)
const int IN3_R = 4;  // 방향 제어 핀 1
const int IN4_R = 5;  // 방향 제어 핀 2

const int FAN_PIN = 6; //팬
// --- 기본 속도 설정 (0 ~ 255) ---
// 255가 최대 속도. 테스트하며 적절한 값을 찾음.
// 6V 모터에 7.4V 배터리를 쓰므로 180~200 정도가 적당함.
int speed = 180; 
int fanSpeed = 200;
void setup() {
  // 1. 시리얼 통신 시작 (라즈베리파이와 대화할 준비)
  // 통신 속도(Baud Rate)를 9600으로 설정. 파이 쪽도 맞춰야 함.
  Serial.begin(9600);
  
  // 2. 모든 제어 핀을 출력(OUTPUT) 모드로 설정
  pinMode(ENA_L, OUTPUT); pinMode(IN1_L, OUTPUT); pinMode(IN2_L, OUTPUT);
  pinMode(ENA_R, OUTPUT); pinMode(IN3_R, OUTPUT); pinMode(IN4_R, OUTPUT);
  pinMode(FAN_PIN, OUTPUT);
  
  // 3. 시작할 때는 안전하게 정지 상태로 초기화
  stopMotors();
  fanOff();
}

void loop() {
  // 시리얼 버퍼에 라즈베리파이가 보낸 데이터가 들어왔는지 확인
  if (Serial.available() > 0) {
    char cmd = Serial.read(); // 들어온 데이터를 문자(char) 하나로 읽음// 읽은 명령 문자에 따라 적절한 행동 함수 호출
    switch (cmd) {
      case 'F': forward(); break;	// Forward (직진)
      case 'B': backward(); break;	// Backward (후진)
      case 'L': left(); break;		// Left Turn (제자리 좌회전)
      case 'R': right(); break;		// Right Turn (제자리 우회전)
      case 'S': stopMotors(); break;// Stop (정지)
      case 'Y': fanOn();  break;
      case 'N': fanOff(); break;
      default:
        break;
    }
  }
}

// --- 동작을 수행하는 도우미 함수들 ---// 직진: 양쪽 바퀴 모두 정회전
void forward() {
  digitalWrite(IN1_L, HIGH); digitalWrite(IN2_L, LOW); analogWrite(ENA_L, speed);
  digitalWrite(IN3_R, HIGH); digitalWrite(IN4_R, LOW); analogWrite(ENA_R, speed);
}
// 후진: 양쪽 바퀴 모두 역회전
void backward() {
  digitalWrite(IN1_L, LOW); digitalWrite(IN2_L, HIGH); analogWrite(ENA_L, speed);
  digitalWrite(IN3_R, LOW); digitalWrite(IN4_R, HIGH); analogWrite(ENA_R, speed);
}
// 제자리 좌회전 (탱크턴): 왼쪽 바퀴 역회전, 오른쪽 바퀴 정회전
void left() {
  digitalWrite(IN1_L, HIGH); digitalWrite(IN2_L, LOW); analogWrite(ENA_L, speed);
  digitalWrite(IN3_R, LOW); digitalWrite(IN4_R, HIGH); analogWrite(ENA_R, speed);
}
// 제자리 우회전 (탱크턴): 왼쪽 바퀴 정회전, 오른쪽 바퀴 역회전
void right() {
  digitalWrite(IN1_L, LOW); digitalWrite(IN2_L, HIGH); analogWrite(ENA_L, speed);
  digitalWrite(IN3_R, HIGH); digitalWrite(IN4_R, LOW); analogWrite(ENA_R, speed);
}
// 정지: PWM 속도를 0으로 설정
void stopMotors() {
  analogWrite(ENA_L, 0); analogWrite(ENA_R, 0);
}

void fanOn() {
  analogWrite(FAN_PIN, fanSpeed);
}

void fanOff() {
  analogWrite(FAN_PIN, 0);
}