from pathlib import Path
from ultralytics import YOLO
import torch

CAMINHO_MODELO = "../models/best.pt"
VAL_DIR = Path("../exemplos")

device = 0 if torch.cuda.is_available() else "cpu"

model = YOLO(CAMINHO_MODELO)

total = 0
acertos = 0
erros = []

for pasta_classe in sorted(VAL_DIR.iterdir()):
    if not pasta_classe.is_dir():
        continue

    classe_real = pasta_classe.name

    for imagem in pasta_classe.iterdir():
        if imagem.suffix.lower() not in [".jpg", ".jpeg", ".png", ".webp"]:
            continue

        result = model(str(imagem), verbose=False, device=device)[0]

        class_id = result.probs.top1
        confidence = result.probs.top1conf.item()
        classe_prevista = result.names[class_id]

        total += 1

        if classe_prevista == classe_real:
            acertos += 1
        else:
            erros.append((classe_real, classe_prevista, confidence, imagem.name))

print(f"Acurácia na validação: {acertos}/{total} = {(acertos / total) * 100:.2f}%")
print(f"Total de erros: {len(erros)}")

print("\nPrimeiros erros:")
for real, prevista, conf, nome in erros[:80]:
    print(f"Real: {real:10s} | Previsto: {prevista:10s} | Conf: {conf:.2f} | Arquivo: {nome}")