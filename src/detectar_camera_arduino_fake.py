import cv2
import time
import numpy as np
from ultralytics import YOLO


# ==========================
# ARDUINO FAKE
# ==========================

class ArduinoFake:
    def __init__(self):
        self.disparando = False
        self.inicio_disparo = 0
        self.servo_acionado = False

    def write(self, comando):
        comando = comando.decode("utf-8")

        if comando == "H":
            if not self.disparando:
                self.disparando = True
                self.inicio_disparo = time.time()
                self.servo_acionado = False
                print("[ARDUINO FAKE] HOSTIL detectado -> MOTOR LIGADO por 5 segundos")
            else:
                print("[ARDUINO FAKE] Disparo ignorado -> ja existe disparo em andamento")

        elif comando == "N":
            if not self.disparando:
                print("[ARDUINO FAKE] Nenhum disparo autorizado")

        else:
            print(f"[ARDUINO FAKE] Comando desconhecido: {comando}")

    def atualizar(self):
        if not self.disparando:
            return

        agora = time.time()
        tempo_decorrido = agora - self.inicio_disparo

        if tempo_decorrido >= 1 and not self.servo_acionado:
            self.servo_acionado = True
            print("[ARDUINO FAKE] 1 segundo passou -> SERVO LIBEROU A BOLINHA")

        if tempo_decorrido >= 5:
            self.disparando = False
            self.servo_acionado = False
            print("[ARDUINO FAKE] 5 segundos passaram -> MOTOR DESLIGADO")

    def close(self):
        print("[ARDUINO FAKE] Conexao encerrada")


# ==========================
# CONFIGURAÇÕES
# ==========================

CAMINHO_MODELO = "runs/classify/boneco_de_neve_mobs_v6/weights/best.pt"

MOBS_HOSTIS = ["creeper", "enderman", "esqueleto", "zumbi"]
MOBS_PACIFICOS = ["vaca", "ovelha", "aldeao", "burro"]

LIMIAR_CONFIANCA = 0.80
FRAMES_NECESSARIOS = 5

TEMPO_COOLDOWN_ENVIO = 0.8

# Se detectar mob mesmo vazio, aumente: 25, 30...
# Se não detectar quando coloca mob, diminua: 10, 12...
LIMIAR_MOVIMENTO = 18.0

# Tempo inicial para capturar o fundo vazio automaticamente
TEMPO_CALIBRACAO_FUNDO = 2

INDICE_CAMERA = 1
LARGURA_CAMERA = 1920
ALTURA_CAMERA = 1080
FPS_CAMERA = 30

USAR_GPU = True


# ==========================
# MELHORIA LEVE DA CÂMERA
# ==========================

def melhorar_frame_leve(frame):
    frame = cv2.convertScaleAbs(frame, alpha=1.10, beta=5)

    kernel = np.array([
        [0, -0.5, 0],
        [-0.5, 3, -0.5],
        [0, -0.5, 0]
    ])

    frame = cv2.filter2D(frame, -1, kernel)
    return frame


# ==========================
# RECORTE CENTRAL
# ==========================

def recortar_area_central(frame, escala_largura=0.40, escala_altura=0.80):
    altura, largura = frame.shape[:2]

    nova_largura = int(largura * escala_largura)
    nova_altura = int(altura * escala_altura)

    x1 = (largura - nova_largura) // 2
    y1 = (altura - nova_altura) // 2

    x2 = x1 + nova_largura
    y2 = y1 + nova_altura

    roi = frame[y1:y2, x1:x2]

    return roi, (x1, y1, x2, y2)


# ==========================
# CALIBRAÇÃO AUTOMÁTICA DO FUNDO
# ==========================

def calibrar_fundo_automatico(camera, segundos=2):
    print(f"Calibrando fundo vazio por {segundos} segundos...")
    print("Deixe a area analisada vazia.")

    frames_fundo = []
    inicio = time.time()

    while time.time() - inicio < segundos:
        ret, frame = camera.read()

        if not ret:
            continue

        frame = melhorar_frame_leve(frame)

        roi, caixa_roi = recortar_area_central(
            frame,
            escala_largura=0.40,
            escala_altura=0.80
        )

        roi_gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        frames_fundo.append(roi_gray)

        x1, y1, x2, y2 = caixa_roi

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (255, 255, 0),
            3
        )

        cv2.putText(
            frame,
            "CALIBRANDO FUNDO VAZIO...",
            (30, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 255),
            2
        )

        preview = cv2.resize(frame, (1280, 720))
        cv2.imshow("Detector de Mobs - Arduino Fake", preview)
        cv2.waitKey(1)

    if not frames_fundo:
        print("Erro: nao foi possivel calibrar o fundo.")
        return None

    fundo_medio = np.median(frames_fundo, axis=0).astype(np.uint8)

    print("Fundo calibrado automaticamente.")
    return fundo_medio


# ==========================
# DIFERENÇA DO FUNDO
# ==========================

def calcular_diferenca_fundo(roi_atual, fundo_gray):
    atual_gray = cv2.cvtColor(roi_atual, cv2.COLOR_BGR2GRAY)

    diferenca = cv2.absdiff(atual_gray, fundo_gray)
    media_diferenca = np.mean(diferenca)

    return media_diferenca


# ==========================
# ENVIO AO ARDUINO FAKE
# ==========================

def enviar_comando_arduino(arduino, comando, ultimo_comando):
    if comando != ultimo_comando:
        arduino.write(comando.encode("utf-8"))
        return comando

    return ultimo_comando


# ==========================
# PROGRAMA PRINCIPAL
# ==========================

def main():
    print("Carregando modelo...")
    model = YOLO(CAMINHO_MODELO)

    print("Iniciando Arduino Fake...")
    arduino = ArduinoFake()

    print("Abrindo câmera...")
    camera = cv2.VideoCapture(INDICE_CAMERA)

    if not camera.isOpened():
        print("Erro: nao foi possivel abrir a camera.")
        arduino.close()
        return

    camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, LARGURA_CAMERA)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, ALTURA_CAMERA)
    camera.set(cv2.CAP_PROP_FPS, FPS_CAMERA)

    largura_real = int(camera.get(cv2.CAP_PROP_FRAME_WIDTH))
    altura_real = int(camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps_real = int(camera.get(cv2.CAP_PROP_FPS))

    print(f"Camera iniciada em {largura_real}x{altura_real} @ {fps_real} FPS")

    fundo_referencia = calibrar_fundo_automatico(
        camera,
        segundos=TEMPO_CALIBRACAO_FUNDO
    )

    if fundo_referencia is None:
        print("Nao foi possivel criar fundo de referencia.")
        camera.release()
        cv2.destroyAllWindows()
        arduino.close()
        return

    print("Sistema iniciado.")
    print("Pressione R para recalibrar o fundo.")
    print("Pressione Q para sair.")

    ultima_classe = None
    contador_classe = 0
    classe_confirmada = None

    ultimo_comando_enviado = None
    ultimo_envio = 0

    diferenca_fundo = 999.0

    device = 0 if USAR_GPU else "cpu"

    while True:
        ret, frame = camera.read()

        if not ret:
            print("Erro ao capturar frame.")
            break

        frame = melhorar_frame_leve(frame)

        # ==========================
        # RECORTA SOMENTE O CENTRO
        # ==========================

        imagem_modelo, caixa_roi = recortar_area_central(
            frame,
            escala_largura=0.40,
            escala_altura=0.80
        )

        x1, y1, x2, y2 = caixa_roi

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (255, 255, 0),
            3
        )

        cv2.putText(
            frame,
            "AREA ANALISADA",
            (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 0),
            2
        )

        comando_para_arduino = "N"

        # ==========================
        # VERIFICA SE A AREA ESTA VAZIA
        # ==========================

        diferenca_fundo = calcular_diferenca_fundo(
            imagem_modelo,
            fundo_referencia
        )

        if diferenca_fundo < LIMIAR_MOVIMENTO:
            classe_detectada = "vazio"
            confidence = 0.0
            status = f"AREA VAZIA - DIF {diferenca_fundo:.1f}"

            ultima_classe = None
            contador_classe = 0
            classe_confirmada = None
            comando_para_arduino = "N"

        else:
            # ==========================
            # CLASSIFICA SOMENTE A ROI
            # ==========================

            results = model(imagem_modelo, verbose=False, device=device)
            result = results[0]

            class_id = result.probs.top1
            confidence = result.probs.top1conf.item()
            classe_detectada = result.names[class_id]

            # ==========================
            # CONFIRMAÇÃO POR 5 FRAMES
            # ==========================

            if confidence < LIMIAR_CONFIANCA:
                ultima_classe = None
                contador_classe = 0
                classe_confirmada = None
                status = "INCERTO - AGUARDANDO"
                comando_para_arduino = "N"

            else:
                if classe_detectada == ultima_classe:
                    contador_classe += 1
                else:
                    ultima_classe = classe_detectada
                    contador_classe = 1

                if contador_classe >= FRAMES_NECESSARIOS:
                    classe_confirmada = classe_detectada

                    if classe_confirmada in MOBS_HOSTIS:
                        status = f"{classe_confirmada.upper()} CONFIRMADO - DISPARAR"
                        comando_para_arduino = "H"

                    elif classe_confirmada in MOBS_PACIFICOS:
                        status = f"{classe_confirmada.upper()} CONFIRMADO - PACIFICO"
                        comando_para_arduino = "N"

                    else:
                        status = "CLASSE DESCONHECIDA"
                        comando_para_arduino = "N"

                else:
                    status = f"ANALISANDO {classe_detectada}: {contador_classe}/{FRAMES_NECESSARIOS}"
                    comando_para_arduino = "N"

        # ==========================
        # ENVIO AO ARDUINO FAKE
        # ==========================

        agora = time.time()

        if agora - ultimo_envio >= TEMPO_COOLDOWN_ENVIO:
            ultimo_comando_enviado = enviar_comando_arduino(
                arduino,
                comando_para_arduino,
                ultimo_comando_enviado
            )
            ultimo_envio = agora

        arduino.atualizar()

        # ==========================
        # INTERFACE VISUAL
        # ==========================

        texto_1 = f"Detectado: {classe_detectada} ({confidence:.2f})"
        texto_2 = f"Status: {status}"

        if comando_para_arduino == "H":
            texto_3 = "Arduino Fake: MOTOR AUTORIZADO"
        else:
            texto_3 = "Arduino Fake: AGUARDANDO"

        texto_4 = f"Dif fundo: {diferenca_fundo:.1f} | R = recalibrar | Q = sair"

        cv2.putText(
            frame,
            texto_1,
            (30, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            texto_2,
            (30, 95),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            texto_3,
            (30, 140),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            texto_4,
            (30, 185),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 255),
            2
        )

        preview = cv2.resize(frame, (1280, 720))
        cv2.imshow("Detector de Mobs - Arduino Fake", preview)

        tecla = cv2.waitKey(1) & 0xFF

        if tecla == ord("r"):
            fundo_referencia = calibrar_fundo_automatico(
                camera,
                segundos=TEMPO_CALIBRACAO_FUNDO
            )

            ultima_classe = None
            contador_classe = 0
            classe_confirmada = None

            ultimo_comando_enviado = enviar_comando_arduino(
                arduino,
                "N",
                ultimo_comando_enviado
            )

            print("Fundo recalibrado.")

        elif tecla == ord("q"):
            break

    print("Encerrando...")

    try:
        arduino.write(b"N")
        arduino.close()
    except:
        pass

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()