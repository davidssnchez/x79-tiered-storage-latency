# x79-tiered-storage-latency
El problema (3-4 líneas): Cómo eliminar cuellos de botella de E/S, bus PCIe y latencia de planificación en hardware legado (Xeon Ivy Bridge + RDNA1 + almacenamiento mecánico) bajo un presupuesto mínimo.
Diagrama rápido: Un esquema visual en Mermaid o ASCII de tu jerarquía de memoria (L1 40 GB RAM → L2 256 GB SSD → L3 9 TB HDD Storage Spaces).
Tabla de resultados clave (Antes vs. Después): 4 o 5 filas con tus números reales (ej. lectura aleatoria 64K en MB/s, latencia DPC p99 en µs, temperatura de Hotspot en °C, varianza de frametime).
Índice navegable: Enlaces directos a architecture.md, decisions/ y benchmarks/
