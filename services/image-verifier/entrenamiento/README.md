# Detector de imágenes generadas por IA con CNN

Este proyecto clasifica imágenes en dos categorías, **probable real** y **probable IA**. La red neuronal convolucional analiza patrones de frecuencia en parches de luminancia. El modelo obtuvo **98,0 % de exactitud** y **0,9963 de AUC ROC** en una prueba balanceada de 200 imágenes de Tiny-GenImage.

## Notebook principal

[**Detector_CNN_Entrenamiento.ipynb**](Detector_CNN_Entrenamiento.ipynb) es el archivo para presentar el proyecto. Contiene el código de preparación de datos, extracción DCT, arquitectura, entrenamiento y evaluación de la CNN, además de una demostración con el modelo publicado.

En el repositorio encontrarás tres archivos principales. El notebook muestra cómo se hizo el modelo, el ZIP contiene el checkpoint entrenado y este README describe el proyecto.
## Modelo entrenado disponible

**El modelo entrenado sí está publicado en este repositorio.** El archivo `detector_cnn.keras` se encuentra dentro de [Detector_CNN_Frecuencias.zip](https://github.com/NoeliaMendoza/detector-imagenes-ia-cnn/raw/refs/heads/main/Detector_CNN_Frecuencias.zip). Incluye la arquitectura, los pesos aprendidos y la normalización de entrada. Puedes cargarlo y hacer inferencia sin volver a entrenar la red ni descargar el dataset.

| Archivo dentro del ZIP | Contenido |
| --- | --- |
| `detector_cnn.keras` | CNN entrenada con el checkpoint seleccionado en validación |
| `metricas.json` | Umbral de decisión, métricas y tamaños de las particiones |
| `detector_cnn_frecuencias.py` | Arquitectura, entrenamiento e inferencia desde la terminal |
| `detector_frecuencias.py` | Preprocesamiento DCT y funciones de evaluación compartidas |
| `historial_entrenamiento.csv` | Pérdida, exactitud y AUC por época |
| `predicciones.csv` | Etiquetas y puntajes para el conjunto de prueba |

## Probar en Google Colab

1. Abre el [notebook principal en Colab](https://colab.research.google.com/github/NoeliaMendoza/detector-imagenes-ia-cnn/blob/main/Detector_CNN_Entrenamiento.ipynb).
2. Ejecuta las dos celdas de la **sección 1** para cargar el preprocesamiento.
3. Para una demostración, pasa a la **sección 6**. El notebook descarga el ZIP de GitHub, carga la CNN y permite subir una o varias imágenes. Verás la etiqueta, el puntaje y una vista previa.
4. Para entrenar de nuevo, prepara los datos indicados en la **sección 2** y continúa en orden hasta la **sección 5**.
El umbral guardado es aproximadamente **0,6144**. Un puntaje igual o superior produce **Probable IA**. Un puntaje inferior produce **Probable real**. Usa el valor completo de `metricas.json` al integrar la CNN. Interpreta el puntaje como una salida del clasificador, ya que no se ha comprobado su calibración como probabilidad.

## Cómo funciona

1. Se corrige la orientación EXIF, se convierte la imagen a RGB y se toman tres parches de **128 × 128**. Las imágenes con algún lado menor que 128 píxeles se ajustan y rellenan antes de recortar.
2. Cada parche se convierte a luminancia y se divide en bloques de **8 × 8**. Se aplica la transformada discreta del coseno (DCT) a cada bloque para representar sus frecuencias.
3. Se resumen la magnitud de los coeficientes y la proporción de coeficientes cercanos a cero. Se calculan la media y la desviación entre parches para formar los cuatro canales de un tensor de **8 × 8 × 4**.
4. La CNN normaliza los mapas con estadísticas de entrenamiento y los procesa con dos capas `Conv2D` de **24 y 32 filtros**, ambas con kernel **3 × 3**, relleno `same` y activación ReLU. Después aplica aplanado, dropout de 0,35, una capa densa de 24 unidades con regularización L2 y una salida sigmoide.

Para integrarla en una app, aplica `extract_image` y luego `frequency_maps` antes de llamar a la CNN. El archivo de Keras espera el tensor DCT con dimensión de lote, por ejemplo `(1, 8, 8, 4)` para una imagen.

## Entrenamiento y evaluación

Se usó un subconjunto balanceado de [Tiny-GenImage](https://huggingface.co/datasets/TheKernel01/Tiny-GenImage) con **800 imágenes de entrenamiento**, **200 de validación** y **200 de prueba**. La partición de desarrollo se dividió de forma estratificada con semilla 42. Se comprobaron duplicados exactos por SHA-256 para mantener la prueba separada del desarrollo y de las muestras de prueba anteriores.

El entrenamiento local usó TensorFlow/Keras, Adam con tasa de aprendizaje de 0,001, pérdida de entropía cruzada binaria y lotes de 32. El script permite hasta 60 épocas y aplica parada temprana con paciencia de 10. El AUC de validación determinó el checkpoint. También se usó validación para elegir el umbral que maximiza la exactitud balanceada. La prueba se evaluó con el modelo y el umbral ya fijados.

| Evaluación | Imágenes | Exactitud | AUC ROC | F1-score (IA) | Reales correctas | IA correctas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Validación | 200 | 96,0 % | 0,9855 | 0,9612 | 93/100 | 99/100 |
| Prueba | 200 | **98,0 %** | **0,9963** | **0,9802** | 97/100 | 99/100 |
| Misma prueba recomprimida a JPEG, calidad 85 | 200 | 98,0 % | 0,9969 | 0,9802 | 97/100 | 99/100 |

El F1-score combina la precisión y la exhaustividad de la clase IA.

La prueba original tuvo **3 falsos positivos** y **1 falso negativo**. La fila JPEG mide el efecto de una recompresión específica sobre las mismas imágenes. Estas pruebas corresponden a Tiny-GenImage. El rendimiento con otras fuentes, generadores o ediciones de imagen requiere evaluación adicional.

## Uso local

Con Python 3.11, extrae el ZIP y abre una terminal en la carpeta extraída. El comando imprime la clase y el puntaje en JSON.

```bash
python -m pip install "tensorflow==2.20.0" numpy pandas scipy Pillow scikit-learn joblib
python detector_cnn_frecuencias.py --imagen "ruta/a/imagen.jpg"
```

## Reproducir el entrenamiento

Ejecuta las secciones 1 a 5 del notebook principal. Cada carpeta indicada contiene las subcarpetas `ai/` y `nature/`. El notebook usa `train` para crear las particiones de entrenamiento y validación, y `GenImage_Prueba_CNN` para la prueba final. Las otras dos carpetas sirven para descartar duplicados de evaluaciones anteriores.
```text
GenImage/Tiny-GenImage/train/
GenImage/Tiny-GenImage/val/
GenImage_Prueba_Nueva/
GenImage_Prueba_CNN/
```

Los conjuntos de imágenes se obtienen por separado. Para reproducir exactamente las métricas de este README se necesitan las mismas imágenes de la ejecución original.
