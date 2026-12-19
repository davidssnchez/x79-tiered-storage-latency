Aquí explicas cómo funciona el sistema entero por capas, sin meterte en anécdotas:
Capa de almacenamiento: Por qué alineaste todo el camino de datos a 64 KB (entrelazado de Storage Spaces + clúster NTFS + bloque de PrimoCache) para que la CPU no se ahogue gestionando metadatos.
Capa de firmware y bus PCIe: Cómo pasa la GPU de negociar un bloque MMIO de 1 GB a direccionar los 6 GB completos en espacio de 64 bits.
Capa de kernel y planificador: Flujo de interrupciones (MSI High Priority), cambio de fuente de reloj (HPET → Invariant TSC) y control de cola de swapchain (límite de 1 frame).
