import cv2
import time
import serial
import numpy as np
from ultralytics import YOLO


# ==========================
# CONFIGURAÇÕES
# ==========================

CAMINHO_MODELO = "runs/classify/boneco_de_neve_mobs_v6/weights/best.pt"

PORTA_ARDUINO = "COM6" # Ajuste conforme sua porta
BAUD_RATE = 9600

MOBS_HOSTIS = ["creeper", "enderman", "esqueleto", "zumbi"]
MOBS_PACIFICOS = ["vaca", "ovelha", "aldeao", "burro"]

LIMIAR_CONFIANCA = 0.80
FRAMES_NECESSARIOS = 5

TEMPO_COOLDOWN_ENVIO = 0.8

INDICE_CAMERA = 1
LARGURA_CAMERA = 1920
ALTURA_CAMERA = 1080
FPS_CAMERA = 30

DEVICE = "cpu"  # use 0 se quiser GPU


# ==========================
# MELHORIA LEVE DO FRAME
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

def recortar_area_central(frame, escala_largura=0.45, escala_altura=0.55):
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
# ENVIO AO ARDUINO
# ==========================

def enviar_comando_arduino(arduino, comando, ultimo_comando):
    if comando != ultimo_comando:
        arduino.write(comando.encode("utf-8"))
        print(f"Enviado ao Arduino: {comando}")
        return comando

    return ultimo_comando


# ==========================
# PROGRAMA PRINCIPAL
# ==========================

def main():
    print("Carregando modelo...")
    model = YOLO(CAMINHO_MODELO)

    print("Conectando ao Arduino...")
    try:
        arduino = serial.Serial(PORTA_ARDUINO, BAUD_RATE, timeout=0)
        time.sleep(3)
        arduino.reset_input_buffer()
        print(f"Arduino conectado em {PORTA_ARDUINO}")
    except Exception as erro:
        print(f"Erro ao conectar no Arduino: {erro}")
        print("Verifique a porta COM e feche a IDE Arduino/Monitor Serial.")
        return

    print("Abrindo câmera...")
    camera = cv2.VideoCapture(INDICE_CAMERA, cv2.CAP_DSHOW)

    if not camera.isOpened():
        print("Erro: não foi possível abrir a câmera.")
        arduino.close()
        return

    camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, LARGURA_CAMERA)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, ALTURA_CAMERA)
    camera.set(cv2.CAP_PROP_FPS, FPS_CAMERA)

    largura_real = int(camera.get(cv2.CAP_PROP_FRAME_WIDTH))
    altura_real = int(camera.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps_real = int(camera.get(cv2.CAP_PROP_FPS))

    print(f"Câmera iniciada em {largura_real}x{altura_real} @ {fps_real} FPS")
    print("Pressione Q para sair.")

    ultima_classe = None
    contador_classe = 0
    classe_confirmada = None

    ultimo_comando_enviado = None
    ultimo_envio = 0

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
            escala_largura=0.45,
            escala_altura=0.55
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

        # ==========================
        # CLASSIFICA SOMENTE A ROI
        # ==========================

        results = model(imagem_modelo, verbose=False, device=DEVICE)
        result = results[0]

        class_id = result.probs.top1
        confidence = result.probs.top1conf.item()
        classe_detectada = result.names[class_id]

        comando_para_arduino = "N"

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
        # ENVIO AO ARDUINO
        # ==========================

        agora = time.time()

        if agora - ultimo_envio >= TEMPO_COOLDOWN_ENVIO:
            ultimo_comando_enviado = enviar_comando_arduino(
                arduino,
                comando_para_arduino,
                ultimo_comando_enviado
            )
            ultimo_envio = agora

        # ==========================
        # INTERFACE VISUAL
        # ==========================

        texto_1 = f"Detectado: {classe_detectada} ({confidence:.2f})"
        texto_2 = f"Status: {status}"

        if comando_para_arduino == "H":
            texto_3 = "Arduino: DISPARO AUTORIZADO"
        else:
            texto_3 = "Arduino: AGUARDANDO"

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

        preview = cv2.resize(frame, (1280, 720))
        cv2.imshow("Detector de Mobs - Area Central", preview)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    print("Encerrando...")

    try:
        arduino.write(b"N")
        time.sleep(0.2)
        arduino.close()
    except:
        pass

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()