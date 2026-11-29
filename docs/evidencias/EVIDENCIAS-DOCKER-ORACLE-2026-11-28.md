# Evidencias de Docker en el servidor Oracle Cloud

**Proyecto:** Sonic Memory Card

**Fecha de las capturas:** 28/29 de noviembre de 2026 (hora local/UTC)

**Equipo:** `sonic-memory-server`, Ubuntu 24.04, arquitectura `aarch64`
**Origen:** salidas y capturas de una sesión SSH como `ubuntu`, usando `sudo docker`.

Estas evidencias complementan las mediciones de host, cgroups y rendimiento que Gustavo realizó anteriormente con su usuario limitado. Se ejecutaron los comandos de Docker desde una cuenta con autorización para usar `sudo`, sin cambiar los permisos de Gustavo. Las capturas y el resultado de inspección de redes fueron aportados por el equipo.

## 1. Imágenes e historial de construcción

Comandos documentados:

```bash
sudo docker images
sudo docker history sonic-memory-card-web:latest
```

Se observaron las imágenes `caddy:2`, `postgres:16` y `sonic-memory-card-web:latest` (además de `hello-world:latest`). El historial de la imagen web muestra la instalación de dependencias, la copia del proyecto, el usuario no privilegiado `app` y el arranque mediante Gunicorn.

![Oracle: imágenes e historial de capas](capturas/oracle-docker-imagenes-history-2026-11-28.png)

## 2. Servicios, procesos y redes

Comandos documentados:

```bash
sudo docker compose ps
sudo docker compose top web
sudo docker network ls
sudo docker network inspect sonic-memory-card_frontend sonic-memory-card_backend
```

- `sonic-memory-card-db-1`: PostgreSQL 16, activo y saludable; solo `5432/tcp` dentro de Docker.
- `sonic-memory-card-web-1`: aplicación Django/Gunicorn activa; solo `8000/tcp` dentro de Docker.
- `sonic-memory-card-proxy-1`: Caddy activo y encargado de publicar HTTP `80` y HTTPS `443`.
- `docker compose top web`: un proceso maestro de Gunicorn y tres *workers*.

![Oracle: contenedores, procesos y lista de redes](capturas/oracle-docker-compose-procesos-redes-2026-11-28.png)

La salida adicional de `docker network inspect`, aportada en texto, confirma la siguiente separación:

| Red Docker | Subred | `Internal` | Contenedores conectados |
|---|---|---|---|
| `sonic-memory-card_frontend` | `172.19.0.0/16` | `false` | `web` (`172.19.0.2`), `proxy` (`172.19.0.3`) |
| `sonic-memory-card_backend` | `172.18.0.0/16` | `true` | `db` (`172.18.0.2`), `web` (`172.18.0.3`) |

De esta forma, Caddy recibe las conexiones externas y se comunica con la aplicación a través de `frontend`; la aplicación accede a PostgreSQL mediante `backend`. La base de datos no está conectada a `frontend` ni publica su puerto hacia Internet.

## 3. Volúmenes y consumo de recursos

Comandos documentados:

```bash
sudo docker volume ls
sudo docker stats --no-stream
```

Volúmenes observados: `sonic-memory-card_caddy_config`, `sonic-memory-card_caddy_data`, `sonic-memory-card_postgres_data` y `sonic-memory-card_static_data`.

| Contenedor | CPU en la captura | RAM usada | Límite de RAM |
|---|---:|---:|---:|
| `web` | 0,01 % | 159,8 MiB | 512 MiB |
| `db` | 0,00 % | 46,72 MiB | 512 MiB |
| `proxy` | 0,00 % | 21,38 MiB | 128 MiB |

Estos valores son una **instantánea** de `docker stats`, no una medición de la prueba de carga. La carga pública con concurrencia está documentada por separado en [EVIDENCIAS-ARQUITECTURA-RECURSOS.md](EVIDENCIAS-ARQUITECTURA-RECURSOS.md).

![Oracle: volúmenes y consumo de CPU/memoria](capturas/oracle-docker-volumenes-stats-2026-11-28.png)

## 4. Resultado y pendiente independiente

**Completado:** se documentaron `docker images`, `docker history`, `docker compose ps`, `docker compose top web`, `docker network ls/inspect`, `docker volume ls` y `docker stats --no-stream` con sus correspondientes capturas o salida textual.

**Todavía pendiente:** la copia **externa y verificada** del respaldo de producción mediante `scp` (subprueba C17-b de [MATRIZ-PRUEBAS.md](MATRIZ-PRUEBAS.md)). Estas capturas **no** demuestran que esa copia haya sido creada o descargada.
