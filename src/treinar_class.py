from multiprocessing import freeze_support
from ultralytics import YOLO


def main():
    model = YOLO("yolov8s-cls.pt")

    model.train(
        data="dataset_mobs",
        epochs=80,
        imgsz=384,
        batch=64,
        name="boneco_de_neve_mobs_v6",
        patience=20,
        augment=True,
        device=0,
        cache=True,
        workers=2,

        erasing=0.0,
        hsv_h=0.005,
        hsv_s=0.3,
        hsv_v=0.2,
        scale=0.25,
        translate=0.05,
        fliplr=0.5
    )

    print("\nTreinamento concluído!")
    print("Modelo salvo em: runs/classify/boneco_de_neve_mobs_v6/weights/best.pt")


if __name__ == "__main__":
    freeze_support()
    main()