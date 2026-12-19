# Vivado

`build.tcl` crea el proyecto en `../hls4ml-build/vivado_prj` con el block design:
Zynq PS + IP de hls4ml + AXI DMA. Ejecutar con:

```
vivado -mode batch -source build.tcl
```

Subir a Git solo los scripts, el `.xdc` y, opcionalmente, el `.bit` y el `.hwh` finales.
