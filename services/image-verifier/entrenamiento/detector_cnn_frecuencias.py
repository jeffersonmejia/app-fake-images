import argparse
import json
from pathlib import Path
import shutil

import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.model_selection import train_test_split

from detector_frecuencias import (
    RADIAL_BINS, choose_threshold, evaluate, extract_path, feature_matrix, inventory,
)

SEED = 42
OUTPUT = Path("GenImage_CNN_Frecuencias_resultados")


def frequency_maps(features):
    # Each statistic contains two DCT grids. DC was omitted during extraction.
    start = len(RADIAL_BINS)
    stop = start + 2 * 63
    mean, std = np.split(features, 2, axis=1)
    channels = np.stack([mean[:, start:stop], std[:, start:stop]], axis=-1)
    channels = channels.reshape(-1, 2, 63, 2)
    channels = np.pad(channels, ((0, 0), (0, 0), (1, 0), (0, 0)))
    return channels.reshape(-1, 2, 8, 8, 2).transpose(0, 2, 3, 1, 4).reshape(-1, 8, 8, 4)


def build_model(train_maps):
    layers = tf.keras.layers
    inputs = tf.keras.Input((8, 8, 4), name="mapas_dct")
    normalizer = layers.Normalization(axis=(1, 2, 3))
    normalizer.adapt(train_maps)
    x = normalizer(inputs)
    x = layers.Conv2D(24, 3, padding="same", activation="relu")(x)
    x = layers.Conv2D(32, 3, padding="same", activation="relu")(x)
    x = layers.Flatten()(x)
    x = layers.Dropout(.35)(x)
    x = layers.Dense(24, activation="relu", kernel_regularizer=tf.keras.regularizers.l2(.01))(x)
    outputs = layers.Dense(1, activation="sigmoid", name="puntuacion_ia")(x)
    model = tf.keras.Model(inputs, outputs, name="CNN_Frecuencias_DCT")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(.001),
        loss="binary_crossentropy",
        metrics=["accuracy", tf.keras.metrics.AUC(name="auc", num_thresholds=500)],
    )
    return model


def train():
    tf.keras.utils.set_random_seed(SEED)
    development = inventory(Path("GenImage/Tiny-GenImage/train"))
    train, valid = train_test_split(
        development, test_size=.2, stratify=development.label, random_state=SEED,
    )
    print(f"Desarrollo: {len(train)} entrenamiento y {len(valid)} validacion", flush=True)
    train_maps = frequency_maps(feature_matrix(train))
    valid_maps = frequency_maps(feature_matrix(valid))
    OUTPUT.mkdir(exist_ok=True)
    model_path = OUTPUT / "detector_cnn.keras"
    model = build_model(train_maps)
    model.fit(
        train_maps, train.label.to_numpy(),
        validation_data=(valid_maps, valid.label.to_numpy()), epochs=60, batch_size=32,
        callbacks=[
            tf.keras.callbacks.ModelCheckpoint(
                model_path, monitor="val_auc", mode="max", save_best_only=True,
            ),
            tf.keras.callbacks.EarlyStopping(monitor="val_auc", mode="max", patience=10),
            tf.keras.callbacks.CSVLogger(OUTPUT / "historial_entrenamiento.csv"),
        ],
        verbose=2,
    )
    reloaded = tf.keras.models.load_model(model_path, compile=False)
    valid_scores = reloaded.predict(valid_maps, verbose=0).ravel()
    threshold = choose_threshold(valid.label, valid_scores)

    test = inventory(Path("GenImage_Prueba_CNN"))
    prior = pd.concat([
        inventory(Path("GenImage/Tiny-GenImage/val")),
        inventory(Path("GenImage_Prueba_Nueva")),
    ])
    test = test[~test.sha256.isin(pd.concat([development.sha256, prior.sha256]))]
    test_scores = reloaded.predict(frequency_maps(feature_matrix(test)), verbose=0).ravel()
    recompressed = reloaded.predict(frequency_maps(feature_matrix(test, quality=85)), verbose=0).ravel()
    report = {
        "modelo": reloaded.name, "dataset": "TheKernel01/Tiny-GenImage",
        "entrada": "8 x 8 x 4, estadisticas de coeficientes DCT en parches de luminancia",
        "train_count": len(train), "validation_count": len(valid), "test_count": len(test),
        "threshold": threshold,
        "validation": evaluate(valid.label, valid_scores, threshold),
        "test": evaluate(test.label, test_scores, threshold),
        "test_jpeg_85": evaluate(test.label, recompressed, threshold),
    }
    (OUTPUT / "metricas.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    test.assign(score=test_scores, score_jpeg_85=recompressed).to_csv(
        OUTPUT / "predicciones.csv", index=False,
    )
    print(json.dumps(report, indent=2))
    for name in ("detector_cnn_frecuencias.py", "detector_frecuencias.py"):
        shutil.copy2(name, OUTPUT / name)
    shutil.make_archive("Detector_CNN_Frecuencias", "zip", root_dir=OUTPUT)


def predict(path):
    colocated = Path(__file__).resolve().parent
    model_dir = colocated if (colocated / "metricas.json").is_file() else colocated / OUTPUT
    report = json.loads((model_dir / "metricas.json").read_text(encoding="utf-8"))
    model = tf.keras.models.load_model(model_dir / "detector_cnn.keras", compile=False)
    maps = frequency_maps(extract_path(path)[None, :])
    value = float(model(maps, training=False).numpy()[0, 0])
    print(json.dumps({"puntuacion_ia": value, "clase": "IA" if value >= report["threshold"] else "REAL"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--imagen", type=Path)
    args = parser.parse_args()
    if args.imagen is None:
        train()
    else:
        predict(args.imagen)
