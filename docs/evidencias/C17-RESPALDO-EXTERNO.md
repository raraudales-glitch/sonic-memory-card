# Evidencia C17 - Respaldo externo PostgreSQL

## Fecha
6 de diciembre de 2026.

## Infraestructura
- Oracle Cloud.
- Ubuntu.
- Docker Compose.
- PostgreSQL 16.
- Equipo externo Windows.

## Procedimiento
1. Generacion del respaldo mediante pg_dump en formato custom.
2. Proteccion del archivo mediante permisos 600.
3. Verificacion del catalogo mediante pg_restore -l.
4. Transferencia segura mediante SCP hacia Windows.
5. Comparacion SHA-256 entre origen y destino.

## Resultados
- Archivo: sonic-memory-card-2026-12-06_183749.dump
- Tamano: 95546 bytes.
- Transferencia: 100%.
- Catalogo: legible.
- SHA-256: 2768c21b418749bc6c429a2e4e2aad0fdeec30e7eeeb172d2542aedebb8d3ee8
- Integridad: verificada correctamente.
- Resultado C17: respaldo externo comprobado.

## Seguridad
El respaldo no se publica en GitHub porque contiene
informacion privada de los usuarios.

No se eliminaron usuarios, partidas ni estadisticas.
No se detuvo el servicio ni se restauro sobre produccion.
La verificacion de integridad no sustituye una prueba
completa de restauracion.

## Evidencia fotografica

Captura real de la transferencia SCP y la verificacion SHA-256 entre Oracle Cloud y Windows.

![Respaldo externo verificado correctamente](C17-RESPALDO-EXTERNO.png)
