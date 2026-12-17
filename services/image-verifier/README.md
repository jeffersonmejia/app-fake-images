# Servicio local de verificación de imágenes

## Entrenamiento y evaluación

El [cuaderno para Colab](entrenamiento/Detector_CNN_Entrenamiento.ipynb), el [historial de 31 épocas](entrenamiento/historial_entrenamiento.csv) y las [200 predicciones de prueba](entrenamiento/predicciones.csv) proceden del [repositorio de Noelia Mendoza](https://github.com/NoeliaMendoza/detector-imagenes-ia-cnn/tree/be9f923d9f55ba06fbe57c2e299d2b95aa32b963). La [guía original](entrenamiento/README.md) describe la distribución del ZIP. Aquí el servicio usa el mismo archivo de pesos con el nombre `modelo.keras`.

Para ejecutar el script original de consola, extrae el ZIP enlazado en la guía en una carpeta aparte y ejecuta los comandos desde allí. El script espera encontrar juntos ambos módulos Python, `metricas.json` y `detector_cnn.keras`. Para repetir el entrenamiento se necesitan los conjuntos de imágenes indicados en la guía.

## Inferencia local

Servicio privado de inferencia para el modelo CNN de frecuencias. Escucha únicamente en `127.0.0.1:8090`; no publica el archivo del modelo ni guarda las imágenes recibidas.

## Iniciar

Desde esta carpeta, en PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python server.py
```

En otra terminal, inicia Next.js con `IMAGE_VERIFICATION_URL=http://127.0.0.1:8090/verify`. El endpoint `GET /health` permite comprobar que el modelo se cargó.

## Contrato HTTP

- `POST /verify`: recibe el archivo binario como cuerpo, su tipo MIME en `Content-Type` y el hash SHA-256 en `X-Image-SHA256`.
- Responde con el hash, `PROBABLE_REAL` o `PROBABLE_AI`, el puntaje, la latencia y la huella SHA-256 del modelo.
- Rechaza formatos distintos de JPEG, PNG y WebP, cuerpos mayores a 10 MB, hashes inconsistentes y dimensiones desproporcionadas.

El umbral proviene de `metricas.json` (`0.6144025325775146`); no se recalcula ni se redondea para decidir. El puntaje no se presenta como probabilidad calibrada. El resultado clasifica la imagen y no verifica la veracidad de una noticia.

## Archivos

- `modelo.keras`: pesos y arquitectura copiados del modelo facilitado por el usuario.
- `metricas.json`: umbral y métricas del conjunto de evaluación que acompaña al modelo.
- `detector_frecuencias.py`: preprocesamiento usado por el proyecto original.
