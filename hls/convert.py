"""Conversión del modelo con hls4ml (backend de Vitis).

La salida se genera FUERA del repositorio, en ../hls4ml-build/hls4ml_prj
"""

OUTPUT_DIR = "../hls4ml-build/hls4ml_prj"
PART = "xc7z020clg400-1"  # Zynq-7020 (PYNQ-Z2)


def main():
    # TODO: cargar el modelo, config_from_keras_model, convert_from_keras_model(backend="Vitis"),
    #       compile() (C-sim), build() (síntesis)
    raise NotImplementedError


if __name__ == "__main__":
    main()
