/*
  Pemantauan Isi Tangki & Deteksi Bocor - Arduino Uno + HC-SR04 + buzzer
  Pin: TRIG=9, ECHO=10, BUZZER=8 (+), GND bersama.

  MODE_SIMULASI=1 menghasilkan DATA SINTETIS dari model Torricelli, bukan eksperimen.
  MODE_SIMULASI=0 membaca HC-SR04 sungguhan atau slider Wokwi.

  CSV: waktu_s,tinggi_cm,volume_L,debit_mL_s,bocor,alarm_status
  bocor        = event penurunan melebihi BATAS pada interval saat itu.
  alarm_status = status alarm persisten setelah KONFIRMASI_BOCOR event berturut-turut.
*/

#define MODE_SIMULASI 1

const int TRIG = 9, ECHO = 10, BUZZER = 8;
const float TINGGI_SENSOR = 30.0;   // H: jarak sensor ke pusat lubang (cm) [ukur sendiri]
const float LUAS = 300.0;           // A: luas penampang tangki (cm^2) [ukur sendiri]
const float BATAS = 0.5;            // penurunan tinggi per interval (cm) [kalibrasi]
const unsigned long SELANG = 5000;  // interval pembacaan (ms)
const bool ALARM_PERSISTEN = true;  // alarm tetap aktif sampai reset Arduino
const byte KONFIRMASI_BOCOR = 2;    // jumlah event berturut-turut sebelum latch

#if MODE_SIMULASI
const float G_CMS2 = 981.0;
const float H0 = 20.0;
const float CD = 0.60;
const float DIAM_LUBANG = 0.30;
const bool ADA_BOCOR = true;
const float T_BOCOR = 60.0;
const float DIAM_BOCOR = 0.80;
const float CD_BOCOR = 0.60;
const float DERAU_CM = 0.10;
const float H_MIN = 0.5;
bool infoBocorTercetak = false;
#endif

float hLama;
unsigned long tLama;
byte eventBerturut = 0;
bool alarmStatus = false;

#if MODE_SIMULASI
float luasLingkaran(float d) { return 3.14159265 * d * d / 4.0; }

float tinggiModel(float t) {
  float k1 = (CD * luasLingkaran(DIAM_LUBANG) / LUAS) * sqrt(G_CMS2 / 2.0);
  float k2 = ((CD * luasLingkaran(DIAM_LUBANG) + CD_BOCOR * luasLingkaran(DIAM_BOCOR)) / LUAS)
             * sqrt(G_CMS2 / 2.0);
  float akar;
  if (!ADA_BOCOR || t <= T_BOCOR) {
    akar = sqrt(H0) - k1 * t;
  } else {
    float akarBocor = sqrt(H0) - k1 * T_BOCOR;
    akar = akarBocor - k2 * (t - T_BOCOR);
  }
  float h = akar * akar;
  return (akar <= 0.0 || h < H_MIN) ? H_MIN : h;
}
#endif

float bacaJarak(unsigned long tMs) {
#if MODE_SIMULASI
  float h = tinggiModel(tMs / 1000.0);
  float derau = (random(-1000, 1001) / 1000.0) * DERAU_CM;
  return (TINGGI_SENSOR - h) + derau;
#else
  digitalWrite(TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG, LOW);
  unsigned long dur = pulseIn(ECHO, HIGH, 30000);
  if (dur == 0) return -1;
  return dur * 0.0343 / 2.0;
#endif
}

void setup() {
  Serial.begin(9600);
  pinMode(TRIG, OUTPUT);
  pinMode(ECHO, INPUT);
  pinMode(BUZZER, OUTPUT);
  randomSeed(42);
#if MODE_SIMULASI
  Serial.println(F("# DATA SINTETIS dari model Torricelli - BUKAN data eksperimen"));
  Serial.print(F("# metadata: H_cm=")); Serial.print(TINGGI_SENSOR);
  Serial.print(F("; A_cm2=")); Serial.print(LUAS);
  Serial.print(F("; h0_cm=")); Serial.print(H0);
  Serial.print(F("; d_lubang_cm=")); Serial.print(DIAM_LUBANG);
  Serial.print(F("; Cd=")); Serial.print(CD);
  Serial.print(F("; ada_bocor=")); Serial.print(ADA_BOCOR ? F("ya") : F("tidak"));
  Serial.print(F("; t_bocor_s=")); Serial.print(T_BOCOR);
  Serial.print(F("; d_bocor_cm=")); Serial.print(DIAM_BOCOR);
  Serial.print(F("; Cd_bocor=")); Serial.println(CD_BOCOR);
#endif
  float d = bacaJarak(0);
  hLama = (d < 0) ? 0 : TINGGI_SENSOR - d;
  tLama = millis();
  Serial.println(F("waktu_s,tinggi_cm,volume_L,debit_mL_s,bocor,alarm_status"));
}

void loop() {
  if (millis() - tLama < SELANG) return;
  unsigned long t = millis();
  float d = bacaJarak(t);
  if (d < 0) {
    Serial.println(F("# sensor tidak terbaca (timeout), sampel dilewati"));
    tLama = t;
    return;
  }

  float h = TINGGI_SENSOR - d;
  float dt = (t - tLama) / 1000.0;
  float turun = hLama - h;
  float debit = LUAS * turun / dt;
  bool eventBocor = turun > BATAS;
  if (eventBocor) {
    eventBerturut = eventBerturut < 255 ? eventBerturut + 1 : eventBerturut;
  } else {
    eventBerturut = 0;
  }
  if (eventBerturut >= KONFIRMASI_BOCOR) alarmStatus = true;
  if (!ALARM_PERSISTEN && !eventBocor) alarmStatus = false;
  if (alarmStatus) tone(BUZZER, 1000); else noTone(BUZZER);

#if MODE_SIMULASI
  if (ADA_BOCOR && !infoBocorTercetak && t / 1000.0 >= T_BOCOR) {
    Serial.println(F("# [SIM] kebocoran tambahan dimulai"));
    infoBocorTercetak = true;
  }
#endif

  Serial.print(t / 1000.0, 2);        Serial.print(",");
  Serial.print(h, 2);                 Serial.print(",");
  Serial.print(LUAS * h / 1000.0, 3); Serial.print(",");
  Serial.print(debit, 2);             Serial.print(",");
  Serial.print(eventBocor ? 1 : 0);   Serial.print(",");
  Serial.println(alarmStatus ? 1 : 0);
  hLama = h;
  tLama = t;
}
