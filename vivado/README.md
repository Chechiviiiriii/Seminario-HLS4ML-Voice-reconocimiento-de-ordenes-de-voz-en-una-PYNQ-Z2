# Vivado

Cómo montar el diseño para la PYNQ-Z2 desde la ventana de **Vivado 2024.2**. Hay dos diseños:

| Diseño | Contenido | Para qué sirve |
|---|---|---|
| `fifo` | Zynq + DMA + FIFO | Probar el camino ARM ↔ FPGA sin la red |
| `red` | Zynq + DMA + IP de hls4ml + TLAST | Diseño con la red |

Antes de empezar:

- Los ficheros de la placa (`pynq-z2`) deben estar en `<Vivado>/data/boards/board_files`.
- El proyecto se crea **fuera del repositorio** y en una ruta corta, por ejemplo `C:\hls4ml-build`,
  porque Vivado falla en Windows con rutas largas.
- Conviene tener memoria libre: con poca, Vivado puede dar errores al abrir el diagrama.

## 1. Diseño con la FIFO

### Crear el proyecto

1. **Create Project**. Nombre `voicefpga`, carpeta `C:/hls4ml-build/vivado_fifo` y **desmarcar**
   *Create project subdirectory*.
2. Tipo **RTL Project**, marcando *Do not specify sources at this time*.
3. En **Boards**, elegir `pynq-z2`.

### Montar el diagrama

1. **Create Block Design**, con nombre `sistema`.
2. Con el botón **+**, añadir **ZYNQ7 Processing System** y pulsar **Run Block Automation**, dejando
   marcado *Apply Board Preset*.
3. Doble clic en el Zynq y configurar:
   - *PS-PL Configuration* → *HP Slave AXI Interface*: activar **S AXI HP0 interface**, de 64 bits.
   - *PS-PL Configuration* → *AXI Non Secure Enablement* → *GP Master AXI Interface*: comprobar que
     **M AXI GP0 interface** está activado (ya viene así).
   - *Clock Configuration* → *PL Fabric Clocks*: comprobar que **FCLK_CLK0** está a 100 MHz (ya viene así).

   Al aceptar salen cuatro avisos críticos `[PSU-1]` a `[PSU-4]` sobre *DQS skew*. Vienen de la
   configuración de la placa y no impiden seguir: cerrar con **OK**. Vuelven a salir al validar.
4. Añadir **AXI Direct Memory Access**, seleccionarlo y cambiarle el nombre a **`axi_dma`** en
   *Block Properties → Name* (los scripts de Python lo buscan por ese nombre). Doble clic y configurar:
   - Desmarcar **Enable Scatter Gather Engine**.
   - *Width of Buffer Length Register*: **23** bits (por defecto solo admite 16 KB por transferencia).
   - Canal de lectura (MM2S): *Stream Data Width* de **32**.
5. Añadir **AXI4-Stream Data FIFO**, con profundidad **1024**.
6. Conectar a mano, arrastrando de un pin al otro:
   - `M_AXIS_MM2S` del DMA → `S_AXIS` de la FIFO.
   - `M_AXIS` de la FIFO → `S_AXIS_S2MM` del DMA.
7. Pulsar **Run Connection Automation**, marcar *All Automation* y aceptar. Añade las interconexiones, el
   bloque de reset y los relojes. Hay que **pulsarlo una segunda vez**, porque la primera solo conecta
   `M_AXI_MM2S` y falta `M_AXI_S2MM`. Los dos deben acabar en `S_AXI_HP0`.
8. **Validate Design** (F6) y guardar.

### Generar el bitstream

1. En *Sources*, clic derecho en `sistema` → **Create HDL Wrapper** → *Let Vivado manage wrapper*.
2. **Generate Bitstream** y aceptar que lance antes la síntesis y la implementación.
3. En **Design Runs**, comprobar que `WNS` y `WHS` de `impl_1` no son negativos. Si alguno lo es, el
   bitstream no se debe usar.

### Copiar los ficheros para la placa

PYNQ necesita el `.bit` y el `.hwh` **en la misma carpeta y con el mismo nombre**. Dentro del proyecto están en:

| Fichero | Se copia como |
|---|---|
| `voicefpga.runs/impl_1/sistema_wrapper.bit` | `fifo.bit` |
| `voicefpga.gen/sources_1/bd/sistema/hw_handoff/sistema.hwh` | `fifo.hwh` |

## 2. Diseño con la red

Es el mismo diseño, cambiando la FIFO por la red. Partir de una copia del proyecto: **File → Project →
Save As**, con el mismo nombre (`voicefpga`) y otra carpeta, por ejemplo `C:/hls4ml-build/vivado_red`.

1. **Settings → IP → Repository**: pulsar **+** y elegir la carpeta `solution1/impl/ip` que genera Vitis HLS.
   Si se escribe la ruta a mano, hay que pulsar **Intro** antes de *Select*. Debe avisar de que ha
   encontrado 1 IP.
2. Borrar la FIFO y añadir el IP de la red.
3. En el DMA, poner el *Stream Data Width* del canal de lectura al ancho de entrada de la red (16 bits en la
   red de prueba).
4. Añadir **Constant** (ya viene con valor 1 y 1 bit). Desplegar `ap_ctrl` en la red con el **+** y conectar
   la constante a `ap_start`: el IP no arranca solo.
5. Añadir **AXI4-Stream Subset Converter**, que pone la señal TLAST que hls4ml no genera. Sin ella, el DMA
   no da por terminada la lectura. Pasar de *Auto* a *Manual* solo estos campos:
   - *TDATA Width* de entrada (*Slave*) y de salida (*Master*): el ancho de salida de la red en bytes (32 en la
     red de prueba).
   - *Enable TKEEP* y *Enable TLAST* de salida (*Master*): **Yes**.

   Y en *Extra Settings*, escribir `1'b1` en **TLAST Remap String**. Los de TDATA y TKEEP se rellenan solos:
   comprobar que quedan en `tdata[255:0]` y en 32 unos (con 32 bytes).
6. Añadir **AXI4-Stream Data Width Converter**, con *Master Interface TDATA Width* de **4** bytes.
7. Conectar en este orden:

   ```
   DMA (M_AXIS_MM2S) → red → Subset Converter → Data Width Converter → DMA (S_AXIS_S2MM)
   ```

   Si los pines se ven muy pequeños, el botón **Regenerate Layout** reordena el diagrama.
8. **Run Connection Automation**, marcando todo, para los relojes y resets que faltan. Después,
   **Validate Design** y guardar.
9. En **Design Runs**, clic derecho en `impl_1` → **Change Run Settings** → *Strategy*:
   **Performance_ExplorePostRoutePhysOpt**, que optimiza más el timing: la red de prueba lo cumple con muy
   poco margen.
10. Generar el bitstream, aceptando que rehaga la síntesis, y copiar los ficheros como en el diseño anterior.

`TLAST` fijo a 1 es correcto porque la capa final entrega todas las clases en una sola palabra. Si el IP
definitivo las entrega en varias, hay que cambiarlo.

## Resultados

Implementación a 100 MHz. La red es una **red de prueba** de pesos aleatorios: no reconoce nada y no está en
el repositorio.

| | FIFO | Red de prueba | Disponible |
|---|---|---|---|
| WNS | 1,217 ns | 0,030 ns | |
| LUT | 2 742 (5,2 %) | 13 473 (25,3 %) | 53 200 |
| Registros | 3 702 (3,5 %) | 14 661 (13,8 %) | 106 400 |
| BRAM | 3,5 (2,5 %) | 38 (27,1 %) | 140 |
| DSP | 0 | 8 (3,6 %) | 220 |

## Probar el diseño `fifo` en la placa

1. Copiar a una misma carpeta de la placa `fifo.bit`, `fifo.hwh` y `board/prueba_dma.py`.
2. En un terminal de Jupyter: `sudo -E python3 prueba_dma.py`.
3. Debe acabar con `PRUEBA SUPERADA`.

## Qué se sube a Git

Este documento, el `.xdc` y, opcionalmente, el `.bit` y el `.hwh` finales. Los proyectos de Vivado no se suben.
