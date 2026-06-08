#include <Servo.h>

// ==========================
// PINOS
// ==========================

const int PINO_MOTOR = 3;   // Pino que aciona o transistor/MOSFET do motor
const int PINO_SERVO = 9;   // Servo que libera a bolinha

// ==========================
// CONFIGURAÇÕES DO SERVO
// ==========================

Servo servoLiberador;

const int SERVO_FECHADO = 0;    // posição segurando a bolinha
const int SERVO_ABERTO = 90;    // posição liberando a bolinha

// ==========================
// TEMPOS
// ==========================

const unsigned long TEMPO_MOTOR_TOTAL = 5000;      // motor ligado por 5 segundos
const unsigned long TEMPO_ANTES_SERVO = 1000;      // servo aciona após 1 segundo
const unsigned long TEMPO_SERVO_ABERTO = 500;      // servo fica aberto por 0,5s
const unsigned long TEMPO_COOLDOWN = 4000;         // espera 4s antes de aceitar novo disparo

// ==========================
// CONTROLE INTERNO
// ==========================

bool disparando = false;
bool servoJaAcionado = false;
bool servoAberto = false;

unsigned long inicioDisparo = 0;
unsigned long momentoServoAbriu = 0;
unsigned long ultimoDisparoFinalizado = 0;

char comando;

// ==========================

void setup() {
  Serial.begin(9600);

  pinMode(PINO_MOTOR, OUTPUT);
  digitalWrite(PINO_MOTOR, LOW);

  servoLiberador.attach(PINO_SERVO);
  servoLiberador.write(SERVO_FECHADO);

  Serial.println("Arduino pronto.");
}

// ==========================

void loop() {
  lerComandoSerial();
  controlarDisparo();
}

// ==========================

void lerComandoSerial() {
  while (Serial.available() > 0) {
    comando = Serial.read();

    if (comando == 'H') {
      iniciarDisparo();
    }

    // P e N não acionam nada neste modelo
    else if (comando == 'P') {
      Serial.println("Mob pacifico recebido. Nenhuma acao.");
    }

    else if (comando == 'N') {
      Serial.println("Comando neutro recebido. Nenhuma acao.");
    }
  }
}

// ==========================

void iniciarDisparo() {
  unsigned long agora = millis();

  // Evita iniciar outro disparo enquanto um disparo ainda está acontecendo
  if (disparando) {
    Serial.println("Disparo ignorado: ja existe um disparo em andamento.");
    return;
  }

  // Evita disparos muito próximos um do outro
  if (agora - ultimoDisparoFinalizado < TEMPO_COOLDOWN) {
    Serial.println("Disparo ignorado: aguardando cooldown.");
    return;
  }

  disparando = true;
  servoJaAcionado = false;
  servoAberto = false;

  inicioDisparo = agora;

  servoLiberador.write(SERVO_FECHADO);

  digitalWrite(PINO_MOTOR, HIGH);

  Serial.println("HOSTIL detectado -> MOTOR LIGADO");
}

// ==========================

void controlarDisparo() {
  if (!disparando) {
    return;
  }

  unsigned long agora = millis();
  unsigned long tempoDecorrido = agora - inicioDisparo;

  // Após 1 segundo, libera a bolinha com o servo
  if (!servoJaAcionado && tempoDecorrido >= TEMPO_ANTES_SERVO) {
    servoLiberador.write(SERVO_ABERTO);

    servoJaAcionado = true;
    servoAberto = true;
    momentoServoAbriu = agora;

    Serial.println("Servo acionado -> BOLINHA LIBERADA");
  }

  // Fecha o servo após 0,5 segundo
  if (servoAberto && agora - momentoServoAbriu >= TEMPO_SERVO_ABERTO) {
    servoLiberador.write(SERVO_FECHADO);
    servoAberto = false;

    Serial.println("Servo fechado novamente.");
  }

  // Após 5 segundos, desliga o motor
  if (tempoDecorrido >= TEMPO_MOTOR_TOTAL) {
    digitalWrite(PINO_MOTOR, LOW);
    servoLiberador.write(SERVO_FECHADO);

    disparando = false;
    servoJaAcionado = false;
    servoAberto = false;

    ultimoDisparoFinalizado = agora;

    Serial.println("Disparo finalizado -> MOTOR DESLIGADO");
  }
}