# Evidencias de arquitectura, Linux, contenedores y recursos

**Proyecto:** Sonic Memory Card · **Fecha:** 28 de noviembre de 2026
**Entorno de ejecución:** instalación local con Docker Compose sobre CachyOS (kernel 7.3.5), mismo código del repositorio (Django + Gunicorn + PostgreSQL 16 + Caddy).
**Salida cruda completa:** [`registros/arquitectura_recursos_2026-11-28.txt`](registros/arquitectura_recursos_2026-11-28.txt)

> **Alcance y limitación honesta.** No hay acceso SSH al servidor Oracle desde esta sesión. Por eso las salidas de hardware, kernel, imágenes, redes y `docker stats` corresponden al **host local** donde se levantó la misma pila con Docker Compose. Los valores de producción de Oracle quedan marcados como **REQUIERE_HOST** y se incluyen los comandos exactos para completarlos. No se inventaron datos de Oracle.

## 1. Tabla 7.1 — Resumen de la evidencia recolectada

| # | Evidencia | Comando | Salida real (resumen) | Interpretación | Estado |
|---|---|---|---|---|---|
| 1 | Arquitectura del procesador | `uname -m` · `lscpu` | `x86_64`; Intel Core i7-7500U; 4 CPU lógicas (2 núcleos × 2 hilos); VT-x; caché L3 4 MiB | ISA x86_64, 4 vCPU visibles, virtualización VT-x. Es el host local, no Oracle. | Ejecutado en local · Oracle: REQUIERE_HOST |
| 2 | RAM y almacenamiento | `free -h` · `df -h` | 23 GiB de RAM (18 GiB disponibles); `/` con 891 G, 25 G usados (3 %); `/home` en la misma partición | Hay memoria y disco de sobra para la pila local; no refleja el disco de Oracle. | Ejecutado en local · Oracle: REQUIERE_HOST |
| 3 | Kernel compartido | `uname -r` · `docker compose exec web uname -r` · `nproc` | Host y contenedor: `7.3.5-2-cachyos`; `nproc=4` en ambos; `/proc/1/cgroup` = `0::/` | El contenedor comparte el kernel del host (no hay kernel propio); solo se aísla con namespaces y cgroups. | Ejecutado en local |
| 4 | Imagen, contenedor y VM | `docker images` · `docker compose ps` · `docker history` | `sonic-memory-card-web:latest` 315 MB (89 MB de contenido); `postgres:16` 664 MB; `caddy:2` 93,5 MB. `web`, `db` y `proxy` arriba; solo `proxy` publica `0.0.0.0:8081->80/tcp` | La aplicación corre en un contenedor sobre el kernel del host; la base y el web no exponen puertos al exterior. | Ejecutado en local |
| 5 | Procesos aislados | `docker compose top web` · `ps aux \| grep [g]unicorn` | 4 procesos Gunicorn dentro de `web` (1 maestro + 3 workers); en el host se ven con UID 999 y sus propios PIDs | Gunicorn está aislado dentro del contenedor, pero comparte la tabla de procesos del kernel y el CPU del host. | Ejecutado en local |
| 6 | Redes, puertos y volúmenes | `docker network inspect` · `docker volume ls` | `frontend`: bridge, `Internal=false`; `backend`: bridge, `Internal=true`. `db` solo en `backend` y sin puertos publicados; `web` en ambas; `proxy` en `frontend`. Volúmenes `sonic-memory-card_postgres_data` y `sonic-memory-card_static_data` | La base de datos queda en una red interna sin acceso directo desde el host; solo Caddy publica el 8081 local (80/443 en producción). | Ejecutado en local |
| 7 | Consumo y límites (cgroups) | `docker stats --no-stream` · `docker inspect` | Reposo: web 0,01 % CPU / 155,1 MiB de 512 MiB; db 0,00 % / 39,0 MiB de 512 MiB; proxy 0,00 % / 20,1 MiB de 128 MiB. Límites: web 1,0 CPU y 512 MiB; db 0,5 CPU y 512 MiB; proxy 0,5 CPU y 128 MiB | Los límites de `deploy.resources` se aplican como `NanoCpus` y `Memory` en el cgroup de cada contenedor. | Ejecutado en local · Oracle: REQUIERE_HOST |

### 1.1. Detalle de CPU y memoria

```text
$ uname -m
x86_64

$ lscpu   (resumen)
Arquitectura: x86_64
CPU(s): 4
Nombre del modelo: Intel(R) Core(TM) i7-7500U CPU @ 2.70GHz
Hilo(s) de procesamiento por núcleo: 2
Núcleo(s) por «socket»: 2
«Socket(s)»: 1
Virtualización: VT-x
Caché L3: 4 MiB
```

```text
$ free -h
               total       usado       libre  compartido   búf/caché  disponible
Mem:            23Gi       4.9Gi        13Gi       648Mi       6.2Gi        18Gi
Inter:          23Gi          0B        23Gi

$ df -h
/dev/sda2        891G    25G  865G   3% /
/dev/sda1        4.0G   294M  3.8G   8% /boot
```

**Explicación.** `x86_64` confirma una ISA de 64 bits compatible con AMD64. El equipo local tiene 4 CPU lógicas y 23 GiB de RAM; el disco raíz es de 891 GB con 3 % de uso. Estos valores sirven para dimensionar la prueba local, pero **no sustituyen** los de la VM de Oracle: el rendimiento y el disco de producción pueden ser distintos.

### 1.2. Kernel compartido host ↔ contenedor

```text
$ uname -r
7.3.5-2-cachyos

$ docker compose exec -T web uname -r
7.3.5-2-cachyos

$ nproc          # host
4
$ docker compose exec -T web nproc
4

$ docker compose exec -T web cat /proc/1/cgroup
0::/
```

**Explicación.** Ambos `uname -r` coinciden: el contenedor **no arranca un kernel propio**, usa el mismo kernel del host. Docker aísla el proceso con namespaces (PID, red, montajes, UTS) y lo limita con cgroups. `nproc` coincide porque el contenedor ve las 4 CPU del host y su límite de CPU se aplica por cuota de cgroup, no reduciendo el número de CPUs visibles. `0::/` indica cgroup v2 con el proceso en la raíz de su jerarquía; los límites reales se leen en `docker inspect`.

### 1.3. Imágenes, contenedores y capas

```text
$ docker images
sonic-memory-card-web:latest   5b045ef6b299   315MB   89MB
postgres:16                    ce8115080264   664MB   172MB
caddy:2                        4851e54a46b2   93.5MB  25.1MB

$ docker compose ps
sonic-memory-card-db-1      postgres:16             Up (healthy)   5432/tcp
sonic-memory-card-proxy-1   caddy:2                 Up             0.0.0.0:8081->80/tcp, 443/tcp
sonic-memory-card-web-1     sonic-memory-card-web   Up             8000/tcp
```

La imagen `web` se construyó en varias capas: base `python:3.12.16`, instalación de dependencias con `pip install --no-cache-dir -r requirements.txt` (57,4 MB), creación del usuario de sistema `app`, copia del código y `CMD` final:

```text
CMD ["gunicorn" "config.wsgi:application" "--bind" "0.0.0.0:8000" \
     "--workers" "3" "--access-logfile" "-" "--error-logfile" "-"]
```

**Explicación.** La aplicación no corre con `runserver`: usa Gunicorn con 3 workers, que es el servidor WSGI de producción. PostgreSQL y Caddy usan imágenes oficiales. La base y el web no publican puertos; Caddy es el único punto de entrada.

> Nota: las capturas de `docker compose ps` y `docker stats` se tomaron antes de la prueba C15. Al recrear los contenedores con `down`/`up -d` cambian los IDs y los nombres internos, pero no los datos ni los límites.

### 1.4. Procesos aislados

```text
$ docker compose top web
web   1   999  1520  1416  ...  gunicorn config.wsgi:application --workers 3
web   1   999  2138  1520  ...  gunicorn config.wsgi:application --workers 3
web   1   999  2140  1520  ...  gunicorn config.wsgi:application --workers 3
web   1   999  2149  1520  ...  gunicorn config.wsgi:application --workers 3

$ ps aux | grep [g]unicorn
999  1520  ...  /usr/local/bin/python3.12 /usr/local/bin/gunicorn ... --workers 3
999  2138  ...  /usr/local/bin/python3.12 /usr/local/bin/gunicorn ... --workers 3
999  2140  ...  /usr/local/bin/python3.12 /usr/local/bin/gunicorn ... --workers 3
999  2149  ...  /usr/local/bin/python3.12 /usr/local/bin/gunicorn ... --workers 3
```

**Explicación.** Se ven 4 procesos: el maestro (1520) y 3 workers. El UID 999 es el usuario `app` dentro del contenedor. En el `ps` del host también apareció un Gunicorn ajeno en el puerto 5000 (`app:app`), que pertenece a otro proyecto (`ordenes_*`) y **no forma parte de Sonic Memory Card**; se documenta para no confundirlo con la aplicación.

### 1.5. Redes, puertos y volúmenes

```text
$ docker network inspect sonic-memory-card_frontend
"Driver": "bridge"
"Internal": false
"Containers": { "sonic-memory-card-proxy-1": ..., "sonic-memory-card-web-1": ... }

$ docker network inspect sonic-memory-card_backend
"Driver": "bridge"
"Internal": true
"Containers": { "sonic-memory-card-db-1": ..., "sonic-memory-card-web-1": ... }

$ docker volume ls
local     sonic-memory-card_postgres_data
local     sonic-memory-card_static_data
```

**Explicación.** `db` está **solo** en `backend`, que es una red `Internal=true`: no tiene ruta directa a Internet ni puertos publicados. `web` está en `backend` (para hablar con PostgreSQL) y en `frontend` (para recibir tráfico de Caddy). `proxy` está solo en `frontend` y publica el 8081 local; en producción publica 80/443. Los datos sobreviven porque PostgreSQL escribe en el volumen `sonic-memory-card_postgres_data`, no dentro del contenedor efímero.

### 1.6. Consumo en reposo y límites de cgroups

```text
$ docker stats --no-stream
NAME                        CPU %     MEM USAGE / LIMIT     MEM %
sonic-memory-card-proxy-1   0.00%     20.09MiB / 128MiB     15.69%
sonic-memory-card-web-1     0.01%     155.1MiB / 512MiB     30.30%
sonic-memory-card-db-1      0.00%     38.99MiB / 512MiB      7.62%

$ docker inspect --format 'NanoCpus=... Memory=...'
web   NanoCpus=1000000000  Memory=536870912
db    NanoCpus=500000000   Memory=536870912
proxy NanoCpus=500000000   Memory=134217728
```

**Explicación.** `NanoCpus=1000000000` equivale a 1,0 CPU; `500000000` a 0,5 CPU. `Memory=536870912` son 512 MiB. En reposo el consumo es bajo: ~155 MiB para Django/Gunicorn, ~39 MiB para PostgreSQL y ~20 MiB para Caddy. Los límites existen para evitar que un contenedor consuma todo el host.

## 2. Prueba de carga de la Sección 7.2

### 2.1. Método, `ab` y sustituciones

- `ab` (paquete `apache2-utils`) **no está instalado en el host**. Para la prueba real contra el sitio público se ejecutó **ApacheBench desde la imagen oficial `httpd:2.4`** con `--network host`, usando el mismo comando de la guía: `ab -n 300 -c 10|20 https://159-54-142-136.sslip.io/clasificacion/?nivel=facil`.
- Para la prueba **local** con muestreo de `docker stats` se usó [`scripts/prueba_carga_clasificacion.py`](../../scripts/prueba_carga_clasificacion.py): 300 solicitudes GET, conexiones HTTP persistentes por hilo, la misma ruta y concurrencia (10 y 20), 3 repeticiones por nivel.
- La prueba local se ejecutó contra `http://localhost:8081/clasificacion/?nivel=facil`. La prueba pública se ejecutó contra Oracle; sus resultados de latencia y throughput son reales, pero **no incluyen `docker stats` de producción** porque no hay SSH al host.
- `docker stats --no-stream` se muestreó durante cada corrida local (cada ~1–2 s). Durante la corrida pública se muestreó el host local y se confirmó que `web`/`db` locales estaban ociosos; esas muestras **no** representan a Oracle y se conservan solo como control.
- En el host también estaba corriendo el proyecto ajeno `ordenes_*`; puede añadir algo de ruido de CPU. Se indica para que la comparación sea interpretada con cautela.

### 2.2. Resultados por corrida

| Corrida | Conc. | Solicitudes | Duración (s) | req/s | Media (ms) | p50 (ms) | p95 (ms) | Máx (ms) | Fallidas |
|---|---|---|---|---|---|---|---|---|---|
| c10-1 | 10 | 300 | 4,95 | 60,56 | 163,24 | 165,61 | 194,38 | 206,24 | 0 |
| c10-2 | 10 | 300 | 4,98 | 60,21 | 163,45 | 170,19 | 192,76 | 206,13 | 0 |
| c10-3 | 10 | 300 | 5,17 | 58,02 | 169,94 | 176,36 | 233,57 | 318,58 | 0 |
| c20-1 | 20 | 300 | 5,00 | 60,03 | 323,60 | 324,31 | 377,47 | 391,82 | 0 |
| c20-2 | 20 | 300 | 5,13 | 58,46 | 332,12 | 322,17 | 482,52 | 538,93 | 0 |
| c20-3 | 20 | 300 | 4,92 | 61,02 | 317,03 | 319,41 | 365,29 | 375,27 | 0 |

### 2.3. Comparativa `-c 10` vs `-c 20`

| Conc. | Duración media (s) | req/s medio | Media (ms) | p95 medio (ms) | Fallidas | Total |
|---|---|---|---|---|---|---|
| 10 | 5,04 | 59,60 | 165,54 | 206,90 | 0 | 900 |
| 20 | 5,01 | 59,84 | 324,25 | 408,43 | 0 | 900 |

### 2.4. Consumo de `web` y `db` durante la carga

| Corrida | web CPU máx | web MEM (LIMIT) | db CPU máx | db MEM (LIMIT) |
|---|---|---|---|---|
| c10-1 | 101,20 % | 156,2 MiB / 512 MiB | 50,46 % | 44,89 MiB / 512 MiB |
| c10-2 | 100,06 % | 156,0 MiB / 512 MiB | 50,23 % | 42,38 MiB / 512 MiB |
| c10-3 | 102,12 % | 156,3 MiB / 512 MiB | 51,61 % | 43,83 MiB / 512 MiB |
| c20-1 | 100,20 % | 156,6 MiB / 512 MiB | 51,27 % | 43,00 MiB / 512 MiB |
| c20-2 | 101,16 % | 156,7 MiB / 512 MiB | 50,50 % | 43,17 MiB / 512 MiB |
| c20-3 | 101,94 % | 157,2 MiB / 512 MiB | 51,21 % | 42,14 MiB / 512 MiB |

Muestras crudas de `docker stats` con la columna `LIMIT`: [`registros/docker_stats_carga.txt`](registros/docker_stats_carga.txt).

**Explicación técnica.** El rendimiento se mantiene en ~60 solicitudes/s tanto con 10 como con 20 concurrentes, pero la latencia media se duplica (165 ms → 324 ms) y el p95 sube de ~207 ms a ~408 ms. No hubo ni una solicitud fallida (1800/1800 HTTP 200). La causa es que los dos servicios que atienden la ruta quedan saturados: `web` alcanza ~100 % de su límite de 1,0 CPU y `db` ~50 %, que es el 100 % de su límite de 0,5 CPU. Al no haber más CPU disponible, aumentar la concurrencia solo forma cola; el sistema no gana rendimiento. La memoria se mantiene estable (~156 MiB en web y ~43 MiB en db), muy por debajo de los 512 MiB, así que el cuello de botella es CPU, no memoria. La columna `LIMIT` de `docker stats` coincide con los límites de cgroups configurados.

> **Lectura correcta:** esto describe la instalación local en un i7-7500U con 4 CPU. No debe presentarse como capacidad de Oracle. Para producción hay que repetir la prueba en el host real y comparar.

### 2.5. Prueba real con `ab` contra el sitio público

Se ejecutaron 3 corridas de 300 solicitudes con `-c 10` y 3 con `-c 20` contra `https://159-54-142-136.sslip.io/clasificacion/?nivel=facil`, usando ApacheBench 2.3 desde `httpd:2.4`. El servidor respondió con `gunicorn`, TLS 1.3 y 5224 bytes por página.

| Corrida | Conc. | Completas | Fallidas | req/s | Tiempo medio (ms) | Media entre concurrentes (ms) | Duración (s) |
|---|---|---|---|---|---|---|---|
| c10-1 | 10 | 300 | 0 | 17,09 | 585,07 | 58,51 | 17,55 |
| c10-2 | 10 | 300 | 0 | 16,99 | 588,53 | 58,85 | 17,66 |
| c10-3 | 10 | 300 | 0 | 17,08 | 585,56 | 58,56 | 17,57 |
| c20-1 | 20 | 300 | 0 | 29,86 | 669,83 | 33,49 | 10,05 |
| c20-2 | 20 | 300 | 0 | 30,20 | 662,19 | 33,11 | 9,93 |
| c20-3 | 20 | 300 | 0 | 30,10 | 664,49 | 33,22 | 9,97 |

| Conc. | req/s medio | Tiempo medio (ms) | Media entre concurrentes (ms) | Fallidas | Total |
|---|---|---|---|---|---|
| 10 | 17,05 | 586,39 | 58,64 | 0 | 900 |
| 20 | 30,05 | 665,50 | 33,27 | 0 | 900 |

**Explicación.** Contra el sitio público, el tiempo por solicitud incluye ~240–250 ms de conexión TLS y ~310–353 ms de proceso en el servidor; el total medio ronda 552–600 ms. Al duplicar la concurrencia de 10 a 20, el rendimiento sube de ~17 a ~30 req/s y el tiempo medio por solicitud crece de ~586 a ~665 ms, sin ninguna solicitud fallida (1800/1800 HTTP 200). La latencia está dominada por la red entre el cliente y Oracle, no solo por CPU. **No se pudieron capturar `docker stats` de los contenedores de Oracle**; las muestras tomadas en el host local durante esta prueba muestran `web`/`db` locales en ~0 % porque no atendieron el tráfico, y se conservan solo como control en [`registros/docker_stats_ab_publico.txt`](registros/docker_stats_ab_publico.txt). Salida completa de `ab`: [`registros/ab_publico_2026-11-28.txt`](registros/ab_publico_2026-11-28.txt).

## 3. Suite automatizada

```text
$ docker compose exec -T web python manage.py test
Found 53 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
.................................................ssss
----------------------------------------------------------------------
Ran 53 tests in 36.337s

OK (skipped=4)
Destroying test database for alias 'default'...
```

**Explicación.** Se ejecutaron 53 pruebas: 49 pasaron y 4 se omitieron, sin fallos. Las 4 omitidas son las pruebas de navegador/táctil de `memory/test_tablero_tactil.py`, que requieren la variable `CHROMIUM_BIN` y un Chromium dentro del contenedor `web`; no son fallos de la aplicación. Esas interacciones se cubrieron con Playwright en C09 (recarga/reapertura), C12 (audio) y C13 (360 px y panel móvil). La prueba de concurrencia con `select_for_update` sí se ejecutó y pasó al correrla de forma individual en PostgreSQL. Salida completa: [`registros/pruebas-automatizadas_2026-11-28.txt`](registros/pruebas-automatizadas_2026-11-28.txt).

## 4. Pendientes de ejecución en el host Oracle (REQUIERE_HOST)

No hay SSH al servidor desde esta sesión. Para completar la Tabla 7.1 en producción, ejecutar en `~/sonic-memory-card`:

```bash
uname -m
lscpu
free -h
df -h
uname -r
docker compose exec -T web uname -r
docker images
docker compose ps
docker history --no-trunc "$(docker inspect --format '{{.Image}}' "$(docker compose ps -q web)")"
docker compose top web
ps aux | grep '[g]unicorn'
docker network inspect "$(docker network ls --format '{{.Name}}' | grep frontend$)"
docker network inspect "$(docker network ls --format '{{.Name}}' | grep backend$)"
docker volume ls
docker stats --no-stream
docker inspect --format 'NanoCpus={{.HostConfig.NanoCpus}} Memory={{.HostConfig.Memory}}' "$(docker compose ps -q web)"
docker inspect --format 'NanoCpus={{.HostConfig.NanoCpus}} Memory={{.HostConfig.Memory}}' "$(docker compose ps -q db)"
```

Y para completar la parte de **`docker stats` de producción durante la carga** (la latencia y el throughput públicos ya se midieron con `ab` desde el host local; falta asociarlos al consumo real de Oracle):

```bash
for i in 1 2 3; do
  ab -n 300 -c 10 https://159-54-142-136.sslip.io/clasificacion/?nivel=facil
  docker stats --no-stream
done
for i in 1 2 3; do
  ab -n 300 -c 20 https://159-54-142-136.sslip.io/clasificacion/?nivel=facil
  docker stats --no-stream
done
```

Si `ab` no está instalado en Oracle: `sudo apt-get update && sudo apt-get install -y apache2-utils` (o ejecutar `ab` desde otra máquina y tomar `docker stats` por SSH en paralelo).
