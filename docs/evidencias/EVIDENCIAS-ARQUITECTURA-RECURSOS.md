# Evidencias de arquitectura, Linux, contenedores y recursos

**Proyecto:** Sonic Memory Card · **Fecha:** 28 de noviembre de 2026
**Entornos:** instalación local con Docker Compose sobre CachyOS (kernel 7.3.5) y **servidor Oracle** Ubuntu 24.04 (aarch64, 1 vCPU), accesible por SSH como usuario `gustavo`.
**Salidas crudas:** [local](registros/arquitectura_recursos_2026-11-28.txt) · [host Oracle](registros/oracle_host_2026-11-28.txt) · [contenedores Oracle](registros/oracle_contenedores_2026-11-28.txt) · [carga Oracle](registros/oracle_carga_ab_2026-11-28.txt)

> **Alcance y evolución de la evidencia.** En la sesión inicial de Gustavo se verificaron por SSH `uname`, `lscpu`, `free`, `df`, `ps`, puertos, redes, cgroups, montajes/volúmenes y carga real con `ab`; su cuenta no tenía acceso al socket Docker ni `sudo`. Posteriormente se aportaron capturas y salida de `docker images`, `docker history`, `docker compose ps/top`, `docker network inspect`, `docker volume ls` y `docker stats`, obtenidas desde la cuenta `ubuntu` con `sudo` en Oracle ([registro actualizado](EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md)). La copia externa de producción de C17 continúa pendiente. Se distinguen las mediciones locales de las de Oracle.

## 1. Tabla 7.1 — Resumen de la evidencia recolectada (local)

| # | Evidencia | Comando | Salida real (resumen) | Interpretación | Estado |
|---|---|---|---|---|---|
| 1 | Arquitectura del procesador | `uname -m` · `lscpu` | `x86_64`; Intel Core i7-7500U; 4 CPU lógicas (2 núcleos × 2 hilos); VT-x; caché L3 4 MiB | ISA x86_64, 4 vCPU visibles, virtualización VT-x. Es el host local. | Local ejecutado · Oracle ejecutado (1.7) |
| 2 | RAM y almacenamiento | `free -h` · `df -h` | 23 GiB de RAM (18 GiB disponibles); `/` con 891 G, 25 G usados (3 %); `/home` en la misma partición | Hay memoria y disco de sobra para la pila local. | Local ejecutado · Oracle ejecutado (1.7) |
| 3 | Kernel compartido | `uname -r` · `docker compose exec web uname -r` · `nproc` | Host y contenedor: `7.3.5-2-cachyos`; `nproc=4` en ambos; `/proc/1/cgroup` = `0::/` | El contenedor comparte el kernel del host; solo se aísla con namespaces y cgroups. | Local ejecutado · Oracle: kernel del host verificado; `docker exec` pendiente de sudo |
| 4 | Imagen, contenedor y VM | `docker images` · `docker compose ps` · `docker history` | **Local:** `sonic-memory-card-web:latest` 315 MB (89 MB de contenido); `postgres:16` 664 MB; `caddy:2` 93,5 MB. **Oracle:** mismos servicios activos, imagen web 343 MB (84 MB de contenido) según su captura | La aplicación corre en contenedores; la base y el web no publican puertos al exterior. | Local completo · Oracle completado después con `sudo` ([capturas](EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md)) |
| 5 | Procesos aislados | `docker compose top web` · `ps aux \| grep [g]unicorn` | 4 procesos Gunicorn dentro de `web` (1 maestro + 3 workers); en el host se ven con UID 999 y sus propios PIDs | Gunicorn está aislado dentro del contenedor, pero comparte la tabla de procesos del kernel y el CPU del host. | Local ejecutado · Oracle ejecutado vía `ps` (1.7) |
| 6 | Redes, puertos y volúmenes | `docker network inspect` · `docker volume ls` | `frontend`: bridge, `Internal=false`; `backend`: bridge, `Internal=true`. `db` solo en `backend` y sin puertos publicados; `web` en ambas; `proxy` en `frontend`. En Oracle se confirmaron los cuatro volúmenes de Compose | La base de datos queda en una red interna sin exposición directa; Caddy publica 8081 local y 80/443 en producción. | Local completo · Oracle completado después con `sudo` ([capturas](EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md)) |
| 7 | Consumo y límites (cgroups) | `docker stats --no-stream` · `docker inspect` | Reposo: web 0,01 % CPU / 155,1 MiB de 512 MiB; db 0,00 % / 39,0 MiB de 512 MiB; proxy 0,00 % / 20,1 MiB de 128 MiB. Límites: web 1,0 CPU y 512 MiB; db 0,5 CPU y 512 MiB; proxy 0,5 CPU y 128 MiB | Los límites de `deploy.resources` se aplican como `NanoCpus` y `Memory` en el cgroup de cada contenedor. | Local ejecutado · Oracle ejecutado vía cgroups (1.7 y 2.6) |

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

### 1.7. Oracle producción (SSH como `gustavo`)

El servidor se llama `sonic-memory-server`, es una VM de Oracle Cloud y se accedió por SSH con la clave `oracle_gustavo`. El usuario `gustavo` **no** está en el grupo `docker` y no tiene `sudo` no interactivo, así que el CLI de Docker no está disponible. La evidencia de contenedores se obtuvo de `/proc`, `/sys/fs/cgroup`, `ip`, `ss` y `ps`.

#### 1.7.1. Hardware y sistema

| Dato | Valor real |
|---|---|
| SO | Ubuntu 24.04.5 LTS (Noble Numbat) |
| Arquitectura | **aarch64** |
| vCPU | **1** (ARM Neoverse-N1, 1 socket / 1 core / 1 thread) |
| Virtualización | **KVM** (`systemd-detect-virt` = `kvm`) |
| RAM | 5,8 GiB totales; 881 MiB usados; 4,9 GiB disponibles |
| Disco | 45 GB; 5,9 GB usados (14 %); 39 GB disponibles |
| Kernel | `7.0.0-1013-oracle` (`#13~24.04.1-Ubuntu SMP PREEMPT`) |
| Uptime / carga | 7 días 22:59; load average 0,18 / 0,13 / 0,10 |
| Puertos a la escucha | 22, 80, 443 y 111; **no** 5432 ni 8000 |

**Explicación.** Es una VM ARM de un solo vCPU, no un servidor x86_64. El `uname -r` del host es `7.0.0-1013-oracle`; los contenedores son procesos de este mismo kernel, como confirman sus cgroups y montajes. El puerto 5432 de PostgreSQL y el 8000 de Gunicorn no aparecen en el host: solo Caddy publica 80/443 (y SSH 22).

#### 1.7.2. Contenedores, cgroups y límites reales

| Servicio | ID corto | Proceso principal | `cpu.max` | CPU efectiva | `memory.max` | Memoria actual / pico | PIDs |
|---|---|---|---|---|---|---|---|
| `web` | `883d4d410a0a` | Gunicorn (1 maestro + 3 workers, usuario `ocarun`) | `100000 100000` | **1,0 CPU** | 536.870.912 B (512 MiB) | 158,1 / 158,6 MiB | 4 |
| `db` | `ee4c22190c67` | PostgreSQL 16 (6 procesos, `ocarun`) | `50000 100000` | **0,5 CPU** | 536.870.912 B (512 MiB) | 107,9 / 124,8 MiB | 6 |
| `proxy` | `9a0988a945a2` | Caddy (root) | `50000 100000` | **0,5 CPU** | 134.217.728 B (128 MiB) | 33,0 / 41,9 MiB | 8 |

Los tres aparecen como scopes de systemd `docker-<id>.scope` con descripción `libcontainer container <id>`. Los límites coinciden exactamente con `docker-compose.yml` y se leyeron directamente de `cpu.max`, `memory.max`, `memory.current`, `memory.peak` y `pids.current`.

#### 1.7.3. Montajes y volúmenes

| Servicio | Volumen del host | Punto de montaje en el contenedor |
|---|---|---|
| `web` | `sonic-memory-card_static_data` | `/app/staticfiles` |
| `db` | `sonic-memory-card_postgres_data` | `/var/lib/postgresql/data` |
| `proxy` | `sonic-memory-card_caddy_config` | `/config` |
| `proxy` | `sonic-memory-card_caddy_data` | `/data` |
| `proxy` | `sonic-memory-card_static_data` | `/srv/static` (solo lectura) |

Los montajes se obtuvieron de `/proc/<pid>/mountinfo`; también se ven las capas `overlay` con `lowerdir`/`upperdir` en `/var/lib/containerd/.../snapshots/`. Eso demuestra que los datos de PostgreSQL y los estáticos viven en volúmenes del host, no dentro de la capa efímera del contenedor.

#### 1.7.4. Redes y aislamiento

| Evidencia | Resultado |
|---|---|
| Bridges | `br-33e7de460130` = `172.18.0.1/16`; `br-2537f9011361` = `172.19.0.1/16`; `docker0` está `DOWN` |
| veths | 4 interfaces `veth...` repartidas entre los dos bridges |
| Interfaces por contenedor | `web`: `eth0` + `eth1`; `db`: solo `eth0`; `proxy`: solo `eth0` |
| Puertos del host | 22, 80, 443 y 111; no 5432 ni 8000 |

**Explicación.** `web` tiene dos interfaces porque está conectado a las dos redes (`frontend` y `backend`); `db` solo tiene una (la interna) y `proxy` solo una (la pública). El puerto de PostgreSQL no está publicado en el host. Es la misma topología que el `docker-compose.yml` local, comprobada aquí sin `docker network inspect` mediante `/proc/<pid>/net/dev`, `ip` y `ss`.

#### 1.7.5. Comandos que no pudo ejecutar la sesión inicial de Gustavo

Estos comandos requieren pertenecer al grupo `docker` o usar `sudo`, y `gustavo` no tiene ninguno de los dos:

```bash
docker images
docker compose ps
docker history <imagen_web>
docker compose top web
docker network inspect <frontend> <backend>
docker volume ls
docker compose exec web uname -r
```

Se sustituyeron inicialmente por: `ps` (procesos y workers), cgroups (límites y consumo), `mountinfo` (volúmenes), `ip`/`/proc/<pid>/net/dev` (redes) y `ss` (puertos). **Actualización:** un acceso autorizado al mismo servidor (`ubuntu` con `sudo`) permitió completar las evidencias de Docker; ver [registro y capturas](EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md). No consta en esas capturas la comprobación complementaria `docker compose exec web uname -r`.

## 2. Prueba de carga de la Sección 7.2

### 2.1. Método, `ab` y sustituciones

- `ab` (paquete `apache2-utils`) **no está instalado en el host**. Para la prueba real contra el sitio público se ejecutó **ApacheBench desde la imagen oficial `httpd:2.4`** con `--network host`, usando el mismo comando de la guía: `ab -n 300 -c 10|20 https://159-54-142-136.sslip.io/clasificacion/?nivel=facil`.
- Para la prueba **local** con muestreo de `docker stats` se usó [`scripts/prueba_carga_clasificacion.py`](../../scripts/prueba_carga_clasificacion.py): 300 solicitudes GET, conexiones HTTP persistentes por hilo, la misma ruta y concurrencia (10 y 20), 3 repeticiones por nivel.
- La prueba local se ejecutó contra `http://localhost:8081/clasificacion/?nivel=facil`. La prueba pública se ejecutó contra Oracle; sus resultados de latencia y throughput son reales. En la segunda ronda (sección 2.6) se añadieron las muestras reales de cgroups de producción por SSH; no se usó `docker stats` porque el CLI requiere `sudo`.
- `docker stats --no-stream` se muestreó durante cada corrida local (cada ~1–2 s). En Oracle se leyeron `cpu.stat` y `memory.current` de los cgroups de `web`, `db` y `proxy`; es el equivalente directo a `docker stats` sin depender del CLI.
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

### 2.5. Primera ronda de `ab` contra el sitio público (sin cgroups)

Se ejecutaron 3 corridas de 300 solicitudes con `-c 10` y 3 con `-c 20` contra `https://159-54-142-136.sslip.io/clasificacion/?nivel=facil`, usando ApacheBench 2.3 desde `httpd:2.4`. El servidor respondió con `gunicorn`, TLS 1.3 y 5224 bytes por página. Esta ronda sirvió para validar el endpoint público; la medición definitiva con cgroups de producción está en la sección 2.6.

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

**Explicación.** Contra el sitio público, el tiempo por solicitud incluye ~240–250 ms de conexión TLS y ~310–353 ms de proceso en el servidor; el total medio ronda 552–600 ms. Al duplicar la concurrencia de 10 a 20, el rendimiento sube de ~17 a ~30 req/s y el tiempo medio por solicitud crece de ~586 a ~665 ms, sin ninguna solicitud fallida (1800/1800 HTTP 200). La latencia está dominada por la red entre el cliente y Oracle, no solo por CPU. En esta primera ronda no se capturaron cgroups de producción; la medición definitiva con CPU/memoria reales de `web`/`db` está en la sección 2.6. Las muestras locales de esta ronda se conservan solo como control en [`registros/docker_stats_ab_publico.txt`](registros/docker_stats_ab_publico.txt). Salida completa de `ab`: [`registros/ab_publico_2026-11-28.txt`](registros/ab_publico_2026-11-28.txt).

### 2.6. Carga real en Oracle con `ab` y cgroups

Se ejecutaron 3 corridas de 300 solicitudes con `-c 10` y 3 con `-c 20` contra `https://159-54-142-136.sslip.io/clasificacion/?nivel=facil`, con ApacheBench 2.3 desde `httpd:2.4` en el host local. En paralelo, por SSH como `gustavo`, se leyeron cada ~0,5 s `cpu.stat` y `memory.current` de los cgroups de `web`, `db` y `proxy`.

| Corrida | Conc. | Completas | Fallidas | req/s | Tiempo medio (ms) | web CPU% | db CPU% | proxy CPU% | web MEM pico | db MEM pico |
|---|---|---|---|---|---|---|---|---|---|---|
| c10-1 | 10 | 300 | 0 | 17,33 | 577,02 | 21,16 | 17,08 | 5,19 | 159,02 MiB | 112,41 MiB |
| c10-2 | 10 | 300 | 0 | 16,38 | 610,52 | 20,32 | 16,33 | 4,89 | 159,88 MiB | 111,45 MiB |
| c10-3 | 10 | 300 | 0 | 16,64 | 600,79 | 20,87 | 16,02 | 4,97 | 160,36 MiB | 113,24 MiB |
| c20-1 | 20 | 300 | 0 | 28,74 | 695,93 | 38,93 | 31,76 | 8,58 | 160,36 MiB | 117,91 MiB |
| c20-2 | 20 | 300 | 0 | 30,13 | 663,75 | 42,10 | 33,91 | 9,37 | 160,38 MiB | 114,21 MiB |
| c20-3 | 20 | 300 | 0 | 31,75 | 629,98 | 42,19 | 33,84 | 9,41 | 160,38 MiB | 112,56 MiB |

| Conc. | req/s medio | Tiempo medio (ms) | web CPU% medio | db CPU% medio | proxy CPU% medio | Fallidas |
|---|---|---|---|---|---|---|
| 10 | 16,78 | 596,11 | 20,78 | 16,48 | 5,02 | 0 |
| 20 | 30,21 | 663,22 | 41,07 | 33,17 | 9,12 | 0 |

**Explicación.** En producción, `web` usa ~21 % de su CPU con `-c 10` y ~41 % con `-c 20`; `db` pasa de ~16 % a ~33 % de un núcleo. Como `db` tiene un límite de 0,5 CPU, su 33 % de un núcleo equivale a ~66 % de su cuota; `web` usa ~41 % de su cuota de 1,0 CPU. Ninguno está saturado a 300 solicitudes y 20 concurrentes. El throughput sube de ~16,8 a ~30,2 req/s al duplicar la concurrencia, pero el tiempo medio por solicitud también sube de ~596 a ~663 ms: el límite principal es la latencia de red (≈240–250 ms de conexión TLS y ~310–350 ms de proceso), no la CPU. La memoria se mantiene estable (~160 MiB web, ~112–118 MiB db, ~37–38 MiB proxy), muy por debajo de 512/512/128 MiB. **1800/1800 respuestas correctas, 0 fallidas.**

Archivos crudos: [`registros/oracle_carga_ab_2026-11-28.txt`](registros/oracle_carga_ab_2026-11-28.txt) y [`registros/oracle_carga/`](registros/oracle_carga/) (6 salidas de `ab`, 6 CSV de cgroups y `resumen.json`).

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

## 4. Comandos de Docker completados y respaldo externo pendiente

El host Oracle se midió primero por SSH como `gustavo` (sección 1.7) y la carga real con cgroups está en la sección 2.6. Posteriormente se ejecutaron con `sudo` las siguientes comprobaciones de Docker, registradas en [tres capturas y la inspección textual de redes](EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md):

- `docker images`
- `docker compose ps`
- `docker history <imagen_web>`
- `docker compose top web`
- `docker network inspect <frontend> <backend>`
- `docker volume ls`
- `docker stats --no-stream`

La comprobación adicional `docker compose exec -T web uname -r` no se muestra en las capturas aportadas. La obtención y verificación de una **copia externa** mediante `pg_dump` y `scp` de producción (C17-b) continúa pendiente.

Para reproducir las verificaciones con una cuenta autorizada a usar `sudo`:

```bash
cd /home/ubuntu/sonic-memory-card
sudo docker images
sudo docker compose ps
sudo docker history --no-trunc "$(sudo docker inspect --format '{{.Image}}' "$(sudo docker compose ps -q web)")"
sudo docker compose top web
sudo docker network inspect "$(sudo docker network ls --format '{{.Name}}' | grep frontend$)"
sudo docker network inspect "$(sudo docker network ls --format '{{.Name}}' | grep backend$)"
sudo docker volume ls
sudo docker compose exec -T web uname -r
sudo docker stats --no-stream
```

Para C17 en producción, desde `~/sonic-memory-card` y con acceso a la base:

```bash
sudo docker compose exec -T db pg_dump -U sonic -d sonicmemory -Fc > /home/gustavo/sonicmemory_prod_2026-11-28.dump
scp /home/gustavo/sonicmemory_prod_2026-11-28.dump usuario@otra-maquina:/ruta/segura/
# restaurar en una base aislada de producción
sudo docker compose exec -T db psql -U sonic -d postgres -c "CREATE DATABASE sonic_restaurada_qa;"
sudo docker compose exec -T db pg_restore -U sonic -d sonic_restaurada_qa --clean --if-exists --no-owner < /home/gustavo/sonicmemory_prod_2026-11-28.dump
```

El C17 local ya está aprobado y documentado; lo pendiente es repetirlo contra la base de producción y sacar la copia del servidor. El estado se mantiene como `REQUIERE_HOST` en la matriz.
