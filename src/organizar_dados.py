from pathlib import Path
import shutil
import random

# Pastas de origem
PASTAS_ORIGEM = [
    Path("../dataset"),           # prints/imagens do jogo
    Path("../capturas_camera")    # imagens capturadas pela câmera
]

# Pasta final para o YOLO
PASTA_DESTINO = Path("../dataset_mobs")

MOBS = [
    "creeper",
    "enderman",
    "esqueleto",
    "zumbi",
    "vaca",
    "ovelha",
    "aldeao",
    "burro"
]

EXTENSOES = {".jpg", ".jpeg", ".png", ".webp"}

PORCENTAGEM_TREINO = 0.7

# Se True, apaga dataset_mobs antigo antes de recriar
LIMPAR_DESTINO = True

random.seed(42)


def limpar_dataset_destino():
    if PASTA_DESTINO.exists() and LIMPAR_DESTINO:
        print(f"Apagando pasta antiga: {PASTA_DESTINO}")
        shutil.rmtree(PASTA_DESTINO)


def buscar_imagens_do_mob(mob):
    imagens = []

    for pasta_origem in PASTAS_ORIGEM:
        pasta_mob = pasta_origem / mob

        if not pasta_mob.exists():
            print(f"Aviso: pasta não encontrada: {pasta_mob}")
            continue

        for arquivo in pasta_mob.iterdir():
            if arquivo.is_file() and arquivo.suffix.lower() in EXTENSOES:
                imagens.append(arquivo)

    return imagens


def copiar_imagem(imagem, destino, mob, contador):
    destino.mkdir(parents=True, exist_ok=True)

    origem_nome = imagem.stem
    extensao = imagem.suffix.lower()

    novo_nome = f"{mob}_{contador}_{origem_nome}{extensao}"
    caminho_destino = destino / novo_nome

    shutil.copy2(imagem, caminho_destino)


def organizar_dataset():
    limpar_dataset_destino()

    total_treino = 0
    total_val = 0

    for mob in MOBS:
        imagens = buscar_imagens_do_mob(mob)

        if not imagens:
            print(f"\n{mob}: nenhuma imagem encontrada.")
            continue

        random.shuffle(imagens)

        limite_treino = int(len(imagens) * PORCENTAGEM_TREINO)

        imagens_treino = imagens[:limite_treino]
        imagens_validacao = imagens[limite_treino:]

        pasta_train = PASTA_DESTINO / "train" / mob
        pasta_val = PASTA_DESTINO / "val" / mob

        contador = 1

        for imagem in imagens_treino:
            copiar_imagem(imagem, pasta_train, mob, contador)
            contador += 1

        for imagem in imagens_validacao:
            copiar_imagem(imagem, pasta_val, mob, contador)
            contador += 1

        total_treino += len(imagens_treino)
        total_val += len(imagens_validacao)

        print(
            f"{mob}: {len(imagens_treino)} treino, "
            f"{len(imagens_validacao)} validação "
            f"(total: {len(imagens)})"
        )

    print("\nDataset organizado com sucesso!")
    print(f"Saída: {PASTA_DESTINO}")
    print(f"Total treino: {total_treino}")
    print(f"Total validação: {total_val}")
    print(f"Total geral: {total_treino + total_val}")


if __name__ == "__main__":
    organizar_dataset()