# Índice de evidencias — Sonic Memory Card

Este directorio reúne las capturas y registros del proyecto. Las evidencias del **28 de noviembre de 2026** se ejecutaron en una instalación local con Docker Compose (mismo código del repositorio) y, para las pruebas no destructivas, contra el sitio público `https://159-54-142-136.sslip.io/`.

## Documentos principales

| Documento | Contenido |
|---|---|
| [`MATRIZ-PRUEBAS.md`](MATRIZ-PRUEBAS.md) | Matriz M1–M6 y C01–C17: procedimiento, resultado esperado, resultado obtenido, estado y corrección. |
| [`EVIDENCIAS-ARQUITECTURA-RECURSOS.md`](EVIDENCIAS-ARQUITECTURA-RECURSOS.md) | Tabla 7.1, CPU, RAM, disco, kernel compartido, imágenes, procesos, redes, volúmenes, cgroups, prueba de carga y suite. |
| [`EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md`](EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md) | Tres capturas del servidor Oracle: imágenes e historial, contenedores y procesos, redes, volúmenes y `docker stats`; incluye resumen de `docker network inspect`. |

## Resumen de la ejecución del 28 de noviembre

| Estado | Cantidad |
|---|---|
| APROBADA | 24 |
| FALLIDA | 0 |
| REQUIERE_HOST | 1 (solo la copia `scp` de C17) |

- **Entorno local:** `http://localhost:8081` con Django, Gunicorn, PostgreSQL 16 y Caddy.
- **Sitio público:** C02 (login/logout) y C16 (HTTPS y `/salud/`), además de comprobaciones de solo lectura.
- **Pruebas destructivas:** C15 (`down`/`up -d`) y C17 (`pg_dump`/`pg_restore`) se hicieron en local para no afectar Oracle.
- **Oracle:** la sesión inicial de Gustavo, sin permisos Docker, aportó host, cgroups y carga real. Posteriormente, desde una cuenta `ubuntu` autorizada para usar `sudo`, se obtuvieron imágenes, historial, servicios, procesos, redes, volúmenes y estadísticas de Docker ([capturas](EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md)). El respaldo externo de C17 mediante `scp` sigue pendiente.

## Oracle producción (28/29 nov)

| Dato | Valor |
|---|---|
| Host | `sonic-memory-server`, Ubuntu 24.04.5 LTS |
| Arquitectura | **aarch64**, 1 vCPU Neoverse-N1, KVM |
| RAM / disco | 5,8 GiB / 45 GB (14 % usado) |
| Kernel | `7.0.0-1013-oracle` |
| Límites | web 1,0 CPU / 512 MiB; db 0,5 CPU / 512 MiB; proxy 0,5 CPU / 128 MiB |
| Carga `-c 10` | 16,78 req/s, 596 ms, 0 fallos; web 20,8 %, db 16,5 % |
| Carga `-c 20` | 30,21 req/s, 663 ms, 0 fallos; web 41,1 %, db 33,2 % |
| Memoria en carga | web ~160 MiB, db ~112–118 MiB, proxy ~37–38 MiB |

Registros: [`oracle_host_2026-11-28.txt`](registros/oracle_host_2026-11-28.txt), [`oracle_contenedores_2026-11-28.txt`](registros/oracle_contenedores_2026-11-28.txt), [`oracle_carga_ab_2026-11-28.txt`](registros/oracle_carga_ab_2026-11-28.txt) y [`oracle_carga/`](registros/oracle_carga/).

## Capturas nuevas

| Archivo | Contenido |
|---|---|
| [`capturas/tablero_4x4.png`](capturas/tablero_4x4.png) | Tablero Fácil 4 × 4 después de la vista previa. |
| [`capturas/tablero_4x5.png`](capturas/tablero_4x5.png) | Tablero Normal 4 × 5 después de la vista previa. |
| [`capturas/tablero_6x6.png`](capturas/tablero_6x6.png) | Tablero Difícil 6 × 6 (sin vista previa). |
| [`capturas/tablero_movil_360.png`](capturas/tablero_movil_360.png) | Tablero 6 × 6 a 360 px de ancho. |
| [`capturas/C13_movil_360_menu.png`](capturas/C13_movil_360_menu.png) | Panel de opciones a 360 px. |
| [`capturas/C12_panel_audio.png`](capturas/C12_panel_audio.png) | Controles de música y efectos con valores persistidos. |
| [`capturas/M3_network_sin_orden.png`](capturas/M3_network_sin_orden.png) | Comparación legible de los tres payloads y las comprobaciones de M3. |
| [`capturas/M3_estado_endpoint.png`](capturas/M3_estado_endpoint.png) | Captura sin formato del endpoint `/estado/` (JSON real). |

Las capturas del 26 de noviembre (`01-login.jpg` … `17-movil-tablero.jpg`) se conservan como evidencia histórica del equipo.

## Registros nuevos

| Archivo | Contenido |
|---|---|
| [`registros/qa_http_resultados_2026-11-28.json`](registros/qa_http_resultados_2026-11-28.json) | Resultados estructurados de M1–M6, C01–C08, C10, C11, C14 y C07. |
| [`registros/qa_http_2026-11-28.txt`](registros/qa_http_2026-11-28.txt) | Log legible de la misma ejecución HTTP. |
| [`registros/m3_payloads_2026-11-28.json`](registros/m3_payloads_2026-11-28.json) | Payloads de HTML, estado y acción, con la verificación de que no viaja el orden. |
| [`registros/m3_nueva_payload_2026-11-28.json`](registros/m3_nueva_payload_2026-11-28.json) | Respuesta de `POST /partidas/nueva/`: solo metadatos, sin `orden` ni `semilla`. |
| [`registros/casos_extra_2026-11-28.txt`](registros/casos_extra_2026-11-28.txt) | C09, C12, C13, C15, C16 y C17 en detalle. |
| [`registros/c06_victoria_409_2026-11-28.json`](registros/c06_victoria_409_2026-11-28.json) | Victoria y acción posterior bloqueada con 409. |
| [`registros/c02_publico_2026-11-28.json`](registros/c02_publico_2026-11-28.json) | Login, `/jugar/`, `/perfil/` y logout contra el sitio público HTTPS. |
| [`registros/pruebas-automatizadas_2026-11-28.txt`](registros/pruebas-automatizadas_2026-11-28.txt) | Salida completa de `python manage.py test` en el contenedor. |
| [`registros/arquitectura_recursos_2026-11-28.txt`](registros/arquitectura_recursos_2026-11-28.txt) | Salida cruda de `uname`, `lscpu`, `free`, `df`, `docker images`, redes, volúmenes, `docker stats` y límites. |
| [`registros/oracle_host_2026-11-28.txt`](registros/oracle_host_2026-11-28.txt) | Host Oracle: `uname`, `lscpu`, `free`, `df`, kernel, procesos, puertos, redes y cgroups. |
| [`registros/oracle_contenedores_2026-11-28.txt`](registros/oracle_contenedores_2026-11-28.txt) | Contenedores Oracle: cgroups, scopes, montajes, volúmenes y veths. |
| [`registros/oracle_carga_ab_2026-11-28.txt`](registros/oracle_carga_ab_2026-11-28.txt) | Carga real con `ab` y CPU/memoria de `web`/`db`/`proxy` en Oracle. |
| [`registros/oracle_carga/`](registros/oracle_carga/) | 6 salidas de `ab`, 6 CSV de cgroups y `resumen.json`. |
| [`registros/prueba_carga_2026-11-28.txt`](registros/prueba_carga_2026-11-28.txt) | 3 × 300 solicitudes con concurrencia 10 y 3 × 300 con 20, con muestras de `docker stats`. |
| [`registros/docker_stats_carga.txt`](registros/docker_stats_carga.txt) | Muestras crudas de CPU, memoria y `LIMIT` durante las seis corridas. |
| [`registros/ab_publico_2026-11-28.txt`](registros/ab_publico_2026-11-28.txt) | ApacheBench real contra el sitio público: 3 × 300 con `-c 10` y 3 × 300 con `-c 20`, sin fallos. |
| [`registros/docker_stats_ab_publico.txt`](registros/docker_stats_ab_publico.txt) | `docker stats` del host local durante la carga pública; control para demostrar que los contenedores locales estaban ociosos. |
| [`registros/persistencia_c15_2026-11-28.txt`](registros/persistencia_c15_2026-11-28.txt) | Conteos antes/después de `docker compose down` y `up -d`. |
| [`registros/https_c16_2026-11-28.txt`](registros/https_c16_2026-11-28.txt) | Redirección HTTP → HTTPS, certificado y `/salud/`. |
| [`registros/respaldo_restauracion_c17_2026-11-28.txt`](registros/respaldo_restauracion_c17_2026-11-28.txt) | `pg_dump`, borrado de la marca y `pg_restore` en una base aislada. |

## Pendiente de host y respaldo externo

Ya se ejecutaron y documentaron `docker images`, `docker history`, `docker compose ps/top`, `docker network ls/inspect`, `docker volume ls` y `docker stats --no-stream` con una cuenta autorizada. Las capturas se conservaron en [el registro de Docker de Oracle](EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md).

Falta verificar la **copia externa y su integridad** (subprueba C17-b): respaldo `pg_dump` de producción, descarga `scp` a otro equipo y comparación de hash. También puede repetirse la comprobación complementaria `docker compose exec -T web uname -r` para contrastar explícitamente el kernel del host y del contenedor; no aparece entre las capturas aportadas.

La restauración aislada C17 realizada en la instalación local ya está aprobada. El detalle de la subprueba externa está en [`MATRIZ-PRUEBAS.md`](MATRIZ-PRUEBAS.md), fila C17-b.
