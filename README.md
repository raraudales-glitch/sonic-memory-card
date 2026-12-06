# Sonic Memory Card

**Proyecto 1: Memory Game (emparejamiento de cartas)**  
**Asignatura:** Arquitectura de Computadoras  
**Carrera:** Ingeniería en Computación  
**Universidad:** Universidad Tecnológica de Honduras (UTH)  
**Repositorio:** https://github.com/raraudales-glitch/sonic-memory-card  
**Juego público:** https://159-54-142-136.sslip.io/

## Integrantes y aportes del equipo

| Participante | Número de cuenta | Responsabilidades y aportes documentados |
|---|---|---|
| **Raúl Andrés Raudales García** | **202510010696** | Jugabilidad y funciones principales de Sonic Memory Card. |
| **Gustavo Adolfo Siu Márquez** | **200710510076** | El 28 de noviembre de 2026 incorporó la matriz de pruebas M1–M6 y C01–C17, capturas y registros de QA, además de mediciones reales de CPU, RAM, cgroups y carga del servidor Oracle. Aportes identificados en los commits [`a7cb55c`](https://github.com/raraudales-glitch/sonic-memory-card/commit/a7cb55c) y [`aa44269`](https://github.com/raraudales-glitch/sonic-memory-card/commit/aa44269), fusionados mediante el PR #2. |
| **Astrid Lizbeth Castellanos Pineda** | **202410010300** | Entre el 26 y el 27 de noviembre de 2026 organizó capturas y evidencias del juego, documentó los casos M1–M6 y actualizó el README. Aportes identificados en los commits [`98e38f2`](https://github.com/raraudales-glitch/sonic-memory-card/commit/98e38f2), [`a9398fc`](https://github.com/raraudales-glitch/sonic-memory-card/commit/a9398fc) y [`b823b6f`](https://github.com/raraudales-glitch/sonic-memory-card/commit/b823b6f). |
| **Stanley Lemuel Goff Sterbroock**| **202410060287** | Recomendación de la plataforma de servidor, pruebas del juego y sugerencias de modificaciones. |

Las responsabilidades de Raúl y Stanley se registran según lo indicado por el equipo; las contribuciones de Gustavo y Astrid incluyen referencias a los commits identificados. La [bitácora de uso de IA](docs/BITACORA-USO-IA.md) explica las consultas realizadas durante el desarrollo.

> **Estado del proyecto (noviembre de 2026):** aplicación desarrollada y publicada en Oracle Cloud con Django, PostgreSQL, Gunicorn, Caddy y HTTPS. El juego dispone de usuarios, partidas, resultados, clasificación y TOP 5 semanal. En Oracle se ejecutaron 46 pruebas: **44 aprobadas, 0 fallidas y 2 omitidas** porque las pruebas de navegador requieren Chromium. En una instalación local con Chromium la suite actual ejecutó **53 pruebas, todas aprobadas**, incluidas las de pantalla táctil. También documentamos capturas del juego, la verificación del TOP 5 por nivel, una restauración de respaldo, una prueba de carga moderada y un fallo controlado (ver [sección 11](#11-evidencias)). El **28 de noviembre de 2026** se ejecutaron y organizaron los casos **M1–M6 y C01–C17** en [`MATRIZ-PRUEBAS.md`](docs/evidencias/MATRIZ-PRUEBAS.md) y las evidencias de arquitectura, recursos y carga en [`EVIDENCIAS-ARQUITECTURA-RECURSOS.md`](docs/evidencias/EVIDENCIAS-ARQUITECTURA-RECURSOS.md). También se midieron por SSH el hardware, los cgroups y la carga real del servidor Oracle. La mejora de previsualización, el informe y la presentación se registran como concluidos según confirmación del equipo. Las capturas de `docker images`, `history`, `compose ps/top`, redes, volúmenes y `docker stats` de Oracle están reunidas en [`EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md`](docs/evidencias/EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md). Permanece pendiente la copia externa verificada por `scp` de C17.

## 1. Descripción

**Sonic Memory Card** es un juego de memoria para un jugador por partida, inspirado visualmente en el universo de Sonic the Hedgehog. El objetivo consiste en encontrar todas las parejas antes de que termine el tiempo o se supere el límite de fallos correspondiente a la dificultad elegida.

Desarrollamos el backend con **Python y Django**, mientras que **PostgreSQL** conserva usuarios, perfiles, partidas, movimientos y resultados. El navegador utiliza HTML, CSS y JavaScript para mostrar el tablero, las animaciones y el audio; **Django valida las jugadas y controla las condiciones oficiales de la partida**. La aplicación también ofrece historial personal, estadísticas, clasificación por dificultad y un TOP 5 semanal de victorias oficiales.

Este proyecto nos permite aplicar los contenidos de Arquitectura de Computadoras: virtualización en la nube, Linux, contenedores, redes, volúmenes, límites de recursos, seguridad, pruebas y despliegue de servicios web. Comenzamos con un entorno local y evolucionamos hacia una instalación pública en Oracle Cloud.

**Enlaces de acceso:** [Juego](https://159-54-142-136.sslip.io/) · [Panel de administración](https://159-54-142-136.sslip.io/admin/) · [TOP 5 semanal](https://159-54-142-136.sslip.io/top-semanal/) · [Créditos completos](CREDITOS.md).

## 2. Tecnologías

| Tecnología | Función | Estado actual |
|---|---|---|
| Python 3.12 | Ejecución del backend | Incluido en la imagen Docker de Django |
| Django 5.2 LTS | Aplicación, autenticación, lógica del juego y administración | Implementado y publicado |
| PostgreSQL 16 | Persistencia de usuarios, partidas y puntuaciones | Servicio `db` con volumen persistente |
| Psycopg 3 | Conexión entre Django y PostgreSQL | Utilizado por el backend |
| Docker y Docker Compose | Construcción y ejecución de servicios | Implementados en el proyecto |
| HTML, CSS y JavaScript | Vistas, diseño adaptable, cartas, interacciones y audio | Implementados; con optimizaciones móviles |
| Gunicorn | Servidor WSGI de Django en producción | En uso dentro del servicio `web` |
| Caddy 2 | Proxy inverso, HTTPS y archivos estáticos | En uso dentro del servicio `proxy` |
| Ubuntu Linux 24.04 LTS | Sistema operativo del servidor | En uso en Oracle Cloud |
| Oracle Cloud Infrastructure | Máquina virtual y alojamiento público | Despliegue realizado |
| Git y GitHub | Historial de cambios y repositorio | En uso |
| HTTPS | Comunicación cifrada entre cliente y servidor | Verificado en la URL pública |

La instalación de producción usa los servicios **`web`**, **`db`** y **`proxy`**. El puerto de PostgreSQL no se publica directamente en Internet. Las configuraciones locales pueden diferir de las de Oracle; antes de ejecutar comandos debe verificarse el archivo Compose correspondiente.

## 3. Funcionalidades desarrolladas

### Modelos y persistencia

- **`PerfilJugador`**: relación con el usuario de Django, alias y preferencias de volumen o silencio.
- **`Personaje`**: catálogo de personajes, procedencia, descripción, frases e imagen.
- **`Partida`**: usuario, dificultad, estado, tiempo, duración, errores, movimientos, puntuación y estado del tablero almacenado en JSON.
- **`Movimiento`**: secuencia, tipo de acción, datos asociados, aceptación y fecha de registro.
- Restricción de base de datos para impedir más de una partida `EN_CURSO` por usuario.
- Restricción para impedir la repetición del número de secuencia de un movimiento en una partida.
- Modelos registrados en el panel administrativo de Django.

### Interfaz y reglas

- Registro, inicio y cierre de sesión, con rutas protegidas para los datos privados.
- Pantallas de inicio, instrucciones, selección de dificultad, tablero y resultado.
- Tres niveles: Fácil, Normal y Difícil.
- Validación del volteo de cartas en Django, con protección contra movimientos duplicados.
- Persistencia del historial, estadísticas y puntuaciones oficiales.
- Clasificación histórica TOP 10 por dificultad y TOP 5 semanal global dentro de la base de datos del servidor compartido.
- Interfaz adaptable, controles de ratón y pantalla táctil, efectos de audio y controles de volumen.
- Panel `/admin/` para las operaciones permitidas a superusuarios y cuentas STAFF según sus permisos.

### Ranking semanal y sincronización opcional

El **TOP 5 semanal** del servidor compartido obtiene sus resultados de las victorias oficiales registradas en su PostgreSQL. La semana se interpreta en la zona horaria `America/Tegucigalpa`, de lunes a domingo. El ranking considera los puntos acumulados y los criterios de desempate definidos en el proyecto; las semanas anteriores con resultados quedan disponibles para consulta.

El proyecto también documenta una **sincronización opcional entre instalaciones independientes** mediante `/top-sincronizado/` y un servicio central. No debe confundirse con el TOP 5 del servidor público: **la sincronización central no se considera activa ni verificada en Oracle por el solo hecho de estar documentada**. Su utilización requiere un despliegue y unas credenciales propias.

El sincronizador puede retransmitir resultados locales al servicio central bajo su configuración correspondiente. Un servidor federado que recibe resultados debe confiar en la integridad de las instalaciones participantes: HTTPS, tokens y deduplicación no demuestran por sí solos que cada partida se haya jugado sin manipulación. Para una competición verificable, el servidor central tendría que controlar o verificar las jugadas oficiales.

## 4. Reglas y funcionamiento del juego

En una partida, el jugador selecciona dos cartas por turno. Si contienen el mismo personaje, la pareja permanece descubierta. Si son diferentes, se registra un fallo y ambas vuelven a ocultarse tras el intervalo correspondiente. El servidor valida la posición, la identidad de la partida, el número de secuencia y las condiciones de tiempo y estado.

### Parámetros de los niveles

| Parámetro | Fácil | Normal | Difícil |
|---|---:|---:|---:|
| Tablero | 4 × 4 | 4 × 5 | 6 × 6 |
| Cartas | 16 | 20 | 36 |
| Parejas | 8 | 10 | 18 |
| Tiempo límite | 150 s | 150 s | 210 s |
| Fallos permitidos | 16 | 15 | 22 |
| Vista previa inicial | 3 s | 1,5 s | Sin vista previa |
| Visualización de un fallo | 1,0 s | 0,8 s | 0,6 s |
| Multiplicador | ×1,0 | ×1,5 | ×2,0 |

Estos son los parámetros documentados en el proyecto. Si se modifica `memory/services.py`, la tabla debe revisarse para mantenerla sincronizada con las reglas vigentes.

### Estados posibles

- **EN_CURSO:** permite jugadas válidas.
- **GANADA:** se encontraron todas las parejas dentro de las condiciones oficiales.
- **PERDIDA:** se excedió el límite de fallos.
- **TIEMPO_AGOTADO:** expiró el tiempo controlado por el servidor.
- **ABANDONADA:** el usuario abandonó o inició otra partida según la lógica implementada.

### Cálculo de la puntuación

```text
Puntaje = (1000 + 5 × segundos_restantes − 25 × fallos) × multiplicador
Puntaje mínimo si gana = 100 × multiplicador
Puntaje si pierde, abandona o agota el tiempo = 0
```

El puntaje oficial se calcula y conserva en el servidor. El proyecto contempla una tolerancia de **2 segundos por latencia**, según la guía académica, y evita que recargar la página reinicie el tiempo oficial o que un movimiento repetido otorgue puntos adicionales.

**Actualización de usabilidad:** con la optimización del tablero para teléfono se ajustaron las transiciones y la respuesta táctil, incluida la previsualización inicial de Fácil y Normal. El equipo confirma que esta mejora ya fue realizada; conviene conservar una comprobación visual en dispositivos físicos para futuras actualizaciones.

## 5. Instalación y ejecución local

### Requisitos

- Git.
- Docker Desktop con motor Linux activo o Docker Engine con Docker Compose v2.
- Un puerto libre para el acceso local, de acuerdo con el Compose utilizado.
- No hace falta instalar Python ni PostgreSQL directamente en el equipo si se utiliza Docker.

### 5.1. Descarga y configuración en PowerShell (Windows)

**1. Clonar el repositorio (solo si todavía no existe una copia local):**

```powershell
git clone https://github.com/raraudales-glitch/sonic-memory-card.git
cd sonic-memory-card
```

Si ya se dispone de una copia con cambios locales, se debe utilizar esa carpeta en vez de volver a clonar el proyecto.

**2. Preparar variables de entorno privadas:**

```powershell
Copy-Item .env.example .env
notepad .env
```

La configuración requiere, según el entorno, los parámetros `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DB_HOST`, `DB_PORT`, `DJANGO_SECRET_KEY` y `DJANGO_DEBUG`. Para la conexión entre contenedores, normalmente se utiliza `DB_HOST=db` y `DB_PORT=5432`.

No se deben subir credenciales reales, claves ni el archivo `.env` a GitHub. Los nombres y valores de `.env.example` deben revisarse contra la versión del Compose que se esté ejecutando.

**3. Comprobar y construir los servicios:**

```powershell
docker compose config --services
docker compose up -d --build
docker compose ps
```

**4. Crear o actualizar las tablas de Django:**

```powershell
docker compose exec web python manage.py migrate
```

**5. Cargar el catálogo inicial de 18 personajes:**

```powershell
docker compose exec web python manage.py cargar_personajes
```

**6. Ejecutar pruebas con una base de pruebas independiente:**

```powershell
docker compose run --rm --no-deps -e DJANGO_DEBUG=False web python manage.py test memory
```

Estas pruebas no deben ejecutarse contra las tablas reales de usuarios o partidas. Django utiliza una base de pruebas independiente siempre que el entorno tenga los permisos y la configuración adecuados.

**7. Consultar la dirección del sitio:**

```powershell
docker compose ps
```

La versión inicial de esta guía usaba `http://localhost:8081/` y `http://localhost:8081/admin/`. **Ese puerto solo será válido si el archivo Compose local lo publica actualmente.** En despliegues con Caddy, se debe utilizar la dirección y el puerto indicados por `docker compose ps`.

### 5.2. Usuarios STAFF y administración

El proyecto dispone del comando `crear_usuarios_iniciales` para preparar cuentas de trabajo según los permisos previstos. Las cuentas documentadas son **Stanley, Nelson, Astrid, Rut, Lester y Gustavo**. Para crear o verificar una cuenta específica en una instalación local:

```powershell
docker compose exec web python manage.py crear_usuarios_iniciales --usuario Stanley
```

La inicialización de todas las cuentas, incluida `ADMIN`, puede realizarse con:

```powershell
docker compose exec web python manage.py crear_usuarios_iniciales
```

Las credenciales deben configurarse de manera privada e interactiva. Las cuentas STAFF están destinadas a la edición autorizada de personajes y a las consultas que permitan sus permisos; no equivalen a un superusuario. Se debe verificar cada permiso en `/admin/` antes de delegar acceso a datos sensibles.

### 5.3. TOP 5 local, compartido y federado

- El TOP 5 de una instalación usa exclusivamente las victorias oficiales de su base PostgreSQL.
- Cuando varias personas juegan en el **mismo servidor Oracle**, comparten la clasificación de esa base.
- `/top-sincronizado/` corresponde a la modalidad opcional entre instalaciones diferentes y requiere un servicio central configurado por separado.
- La modalidad federada descrita en el proyecto utiliza parámetros como `RANKING_CENTRAL`, `RANKING_URL`, `RANKING_CREDENCIALES_CENTRALES` y `RANKING_CREDENCIALES_LOCALES`. Deben revisarse los módulos disponibles y su configuración antes de activarla.
- En instalaciones que dispongan del comando correspondiente, `python manage.py sincronizar_ranking` puede realizar la transmisión puntual; la ejecución continua exige un proceso administrado aparte.

Los tokens y las credenciales del ranking se almacenan exclusivamente en una configuración privada. No se comparten en el README. **No es necesario activar esta sincronización para que funcione el TOP 5 semanal del servidor público.**

## 6. Comandos de administración

Estos comandos se ejecutan **desde la carpeta del proyecto**. En Windows con Docker Desktop, normalmente no se utiliza `sudo`; en Ubuntu de Oracle hemos utilizado `sudo docker compose`.

| Acción | Comando |
|---|---|
| Ver servicios | `docker compose ps` |
| Construir la imagen web | `docker compose build web` |
| Iniciar servicios | `docker compose up -d` |
| Revisar configuración | `docker compose config` |
| Registros de Django | `docker compose logs --tail=100 web` |
| Registros del proxy | `docker compose logs --tail=100 proxy` |
| Registros de PostgreSQL | `docker compose logs --tail=100 db` |
| Consumo de recursos | `docker stats --no-stream` |
| Migraciones | `docker compose exec web python manage.py migrate` |
| Comprobación de Django | `docker compose exec web python manage.py check` |
| Archivos estáticos | `docker compose exec web python manage.py collectstatic --noinput` |
| Pruebas | `docker compose run --rm --no-deps -e DJANGO_DEBUG=False web python manage.py test memory` |
| Detener sin eliminar volúmenes | `docker compose down` |

**Precaución:** `docker compose down -v` puede eliminar los volúmenes de la base de datos y provocar la pérdida de usuarios, partidas y puntuaciones. No debe utilizarse para reiniciar el juego o publicar una actualización.

En la ejecución comprobada de noviembre de 2026, el resultado de las pruebas en Oracle fue **`Ran 46 tests` y `OK (skipped=2)`**: 44 aprobadas y dos omitidas por falta de Chromium para las pruebas de navegador y pantalla táctil. Esto no sustituye una revisión manual de las animaciones en un teléfono real.

## 7. Organización de archivos

```text
sonic-memory-card/
├── config/
│   ├── settings.py
│   └── urls.py
├── memory/
│   ├── admin.py
│   ├── models.py
│   ├── services.py
│   ├── views.py
│   ├── migrations/
│   ├── management/commands/
│   ├── templates/memory/
│   ├── static/memory/
│   │   ├── images/
│   │   ├── js/
│   │   │   └── tablero.js
│   │   └── audio/
│   ├── test_auditoria_partidas.py
│   ├── test_rutas_obligatorias.py
│   └── test_tablero_tactil.py
├── docs/evidencias/
│   ├── MATRIZ-PRUEBAS.md
│   ├── EVIDENCIAS-ARQUITECTURA-RECURSOS.md
│   ├── capturas/
│   └── registros/
├── scripts/
│   ├── recolectar_evidencias_oracle.sh
│   ├── casos_m1_m6.py
│   ├── qa_http_evidencias.py
│   ├── prueba_carga.py
│   ├── prueba_carga_clasificacion.py
│   └── capturas_evidencias.py
├── Dockerfile
├── docker-compose.yml
├── Caddyfile
├── requirements.txt
├── manage.py
├── .env.example
├── .gitignore
├── CREDITOS.md
└── README.md
```

Este es un **resumen de los archivos relevantes**, no un inventario exhaustivo del repositorio. La disponibilidad de configuraciones alternativas de ranking y archivos específicos de producción depende de cada instalación. El archivo `.env` real se mantiene fuera del control de versiones.

## 8. Arquitectura de producción en Oracle Cloud

La aplicación está publicada en una máquina virtual con Ubuntu Linux. Docker Compose administra tres contenedores separados:

```text
Jugador (navegador o teléfono)
             |
             | HTTPS (443)
             v
        Caddy 2 (proxy)
             |
             | Red frontend
             v
      Gunicorn + Django (web)
             |
             | Red backend privada
             v
        PostgreSQL 16 (db)
             |
             v
    Volumen persistente de datos
```

El servicio **`proxy`** recibe HTTPS y sirve archivos estáticos; **`web`** ejecuta Django con Gunicorn; **`db`** guarda los datos persistentes. PostgreSQL escucha internamente en su red de contenedores, sin publicar el puerto `5432` al exterior.

En nuestra comprobación de Oracle, `docker compose ps` mostró los tres servicios iniciados y PostgreSQL con estado saludable. El acceso a `https://159-54-142-136.sslip.io/` respondió por HTTPS y redirigió al inicio de sesión cuando correspondía. Se utilizaron configuraciones de producción específicas para HTTPS, redes y límites de recursos.

La instalación inicial en Windows utilizaba `runserver` para comenzar a trabajar. **La versión pública no utiliza `runserver`: utiliza Gunicorn detrás de Caddy.** Esta distinción es importante para comprender la evolución del proyecto y evitar instrucciones contradictorias.

## 9. Rutas y servicios

Las rutas previstas en la guía y documentadas por el proyecto son las siguientes. La disponibilidad de los alias de cuentas debe comprobarse contra `config/urls.py` en el commit desplegado.

| Método y ruta | Función |
|---|---|
| `GET /` | Inicio del juego |
| `GET, POST /cuentas/registro/` | Registro de usuario |
| `GET, POST /cuentas/login/` | Inicio de sesión (ruta documentada; verificar alias vigente) |
| `POST /cuentas/logout/` | Cierre de sesión |
| `GET /instrucciones/` | Reglas del juego |
| `GET /jugar/` | Selección de dificultad |
| `POST /partidas/nueva/` | Crear partida |
| `GET /partidas/<uuid>/` | Tablero de una partida |
| `GET /api/partidas/<uuid>/estado/` | Estado y tiempo restante |
| `POST /api/partidas/<uuid>/accion/` | Voltear carta con número de secuencia |
| `POST /api/partidas/<uuid>/abandonar/` | Abandonar partida |
| `GET /partidas/<uuid>/resultado/` | Resultado final |
| `GET /perfil/` | Perfil y estadísticas |
| `GET /historial/` | Partidas anteriores del usuario |
| `GET /clasificacion/?nivel=facil` | Clasificación histórica TOP 10 por dificultad (también `normal` y `dificil`) |
| `GET /top-semanal/` | TOP 5 semanal del servidor |
| `GET /top-sincronizado/` | Clasificación federada opcional, si se configura |
| `GET /salud/` | Estado de la aplicación y la base de datos |
| `GET /admin/` | Panel administrativo de Django |

Durante la verificación pública observamos una redirección a **`/accounts/login/?next=/`** desde la página principal. Debe comprobarse la relación entre ese destino real y la ruta `/cuentas/login/` indicada en la guía antes de declarar que ambos caminos son equivalentes.

La API de volteo recibe `posicion` y `seq_num` en JSON. La API verifica sesión, pertenencia de la partida, protección CSRF y la secuencia idempotente de movimientos. `/salud/` devuelve HTTP 200 cuando la base de datos responde y HTTP 503 si falla la comprobación; no expone los detalles internos del error.

## 10. Estado de avance y actividades pendientes

### Juego y usuarios

- [x] Registro, inicio y cierre de sesión; privacidad entre usuarios.
- [x] Pantallas de inicio, instrucciones, selección de nivel y resultados.
- [x] Interfaz adaptable y controles de ratón y pantalla táctil.
- [x] Generar y barajar cartas desde Django sin publicar el orden completo.
- [x] Validar posiciones, movimientos repetidos y tiempo del servidor.
- [x] Implementar los tres niveles y sus condiciones de finalización.
- [x] Calcular puntuación oficial y registrar resultados en PostgreSQL.
- [x] Historial, estadísticas, clasificación por dificultad y TOP 5 semanal.
- [x] Incorporar música, efectos, animaciones y controles de volumen.
- [x] Documentar recursos gráficos y sonoros en `CREDITOS.md`.
- [x] Optimizar imágenes y respuesta táctil del tablero.
- [x] Mejorar la suavidad de la previsualización inicial de Fácil y Normal (realizado durante la optimización móvil, según confirmación del equipo).
- [x] Verificar con Chromium las pruebas de interacción táctil (53/53 aprobadas en instalación local; ver [registro](docs/evidencias/registros/pruebas-automatizadas.txt)).
- [x] Jugar una partida oficial en cada nivel y comprobar que el TOP 5 semanal muestra una tabla independiente por dificultad.

### Infraestructura y publicación

- [x] Ejecutar Django con Gunicorn bajo un usuario sin privilegios.
- [x] Incorporar Caddy, redes `frontend` y `backend`, archivos estáticos y comprobaciones de salud.
- [x] Establecer límites de memoria y CPU de los servicios.
- [x] Configurar producción con `DJANGO_DEBUG=False`, hosts y orígenes CSRF permitidos.
- [x] Publicar en Oracle Cloud con Ubuntu Linux, SSH y HTTPS.
- [x] Comprobar conexión externa y aislamiento del puerto de PostgreSQL.
- [x] Construir y publicar actualizaciones del contenedor web sin borrar volúmenes de la base.
- [x] Crear un respaldo de PostgreSQL y comprobar que el archivo de respaldo es legible.
- [x] Demostrar y documentar una restauración real del respaldo en una base separada (instalación local; ver [registro](docs/evidencias/registros/respaldo-restauracion.txt)).
- [ ] Conservar una copia externa verificada del respaldo; la subprueba `scp` de C17 quedó `REQUIERE_HOST` porque falta un destino `scp` y el `pg_dump` de producción requiere `sudo`/Docker (ver [`MATRIZ-PRUEBAS.md`](docs/evidencias/MATRIZ-PRUEBAS.md)).

### Calidad, evidencias y entregables

- [x] Incorporar más de 10 pruebas automatizadas.
- [x] Ejecutar 46 pruebas en Oracle: 44 aprobadas, 0 fallos y 2 omitidas.
- [x] Verificar las protecciones HTTPS, CSRF, autenticación e idempotencia mediante pruebas automatizadas.
- [x] Ejecutar 53 pruebas con Chromium habilitado: 53 aprobadas, 0 fallos y 0 omitidas (instalación local).
- [x] Documentar la URL pública del videojuego.
- [x] Incorporar capturas de pantalla de todas las vistas del juego, en computadora y teléfono.
- [x] Ejecutar y documentar los casos M1–M6 del Memory Game, con su relación con cada equipo (ver [sección 11.7](#117-casos-de-prueba-m1m6-del-memory-game-y-relación-con-cada-equipo)).
- [x] Completar y organizar las evidencias de los casos comunes C01–C17 (ver [`MATRIZ-PRUEBAS.md`](docs/evidencias/MATRIZ-PRUEBAS.md): 24 aprobadas, 0 fallidas y 1 subprueba `scp` pendiente de host).
- [x] Agregar una prueba unitaria propia para M2 (carta ya emparejada).
- [x] Documentar CPU, memoria, disco, kernel, redes, volúmenes, cgroups y carga real medidos por SSH en Oracle (ver [`EVIDENCIAS-ARQUITECTURA-RECURSOS.md`](docs/evidencias/EVIDENCIAS-ARQUITECTURA-RECURSOS.md)).
- [x] Completar las evidencias de Docker en Oracle: imágenes, historial de capas, estado y procesos de los servicios, redes, volúmenes y consumo con `docker stats` (capturas de una sesión autorizada con `sudo`; ver [registro y fotografías](docs/evidencias/EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md)). No fue necesario otorgar permisos administrativos a Gustavo.
- [x] Documentar la prueba de carga moderada y un fallo controlado.
- [x] Demostrar la restauración desde un respaldo sin afectar datos reales.
- [x] Documentar las consultas y el apoyo recibido de ChatGPT en la [bitácora de uso de IA](docs/BITACORA-USO-IA.md).
- [x] Revisar y entregar el informe técnico final (según confirmación del equipo).
- [x] Completar y entregar la presentación final (según confirmación del equipo).
- [x] Defensa grupal realizada (según confirmación del equipo).
- [x] Registrar los integrantes, sus responsabilidades declaradas y los commits identificados de Gustavo y Astrid al inicio del README.
- [x] Revisar y documentar los aportes de los integrantes según lo declarado por el equipo, vinculando los commits de GitHub identificados cuando existen.
- [x] Documentar el manejo de cuentas de prueba: no se publican contraseñas privadas y, si se requiere acceso de demostración, se entrega por un canal privado.
- [x] Revisión de recursos externos completada según declaración del equipo; fuentes y atribuciones de música e imágenes registradas en `CREDITOS.md` para este proyecto educativo, gratuito y sin fines de lucro.

## 11. Evidencias

Todas las evidencias están en [`docs/evidencias/`](docs/evidencias/). Las capturas y registros de esta sección se generaron el **26 de noviembre de 2026** en una **instalación local** con el mismo código del repositorio (Django + Gunicorn + PostgreSQL 16) y cuentas de prueba (`sonic_tester`, `tails_tester`, `amy_tester`) que no existen en el servidor público. Las evidencias propias del servidor Oracle se recolectan con [`scripts/recolectar_evidencias_oracle.sh`](scripts/recolectar_evidencias_oracle.sh).

El **28 de noviembre de 2026** se añadieron la matriz completa de casos y las evidencias técnicas:

- [`docs/evidencias/MATRIZ-PRUEBAS.md`](docs/evidencias/MATRIZ-PRUEBAS.md): M1–M6 y C01–C17 con procedimiento, resultado esperado, resultado obtenido, estado y corrección.
- [`docs/evidencias/EVIDENCIAS-ARQUITECTURA-RECURSOS.md`](docs/evidencias/EVIDENCIAS-ARQUITECTURA-RECURSOS.md): Tabla 7.1, kernel compartido, redes, volúmenes, cgroups, prueba de carga `-c 10` vs `-c 20` y suite automatizada.
- Nuevas capturas PNG: `tablero_4x4.png`, `tablero_4x5.png`, `tablero_6x6.png`, `tablero_movil_360.png`, `M3_network_sin_orden.png`, `M3_estado_endpoint.png`, `C12_panel_audio.png` y `C13_movil_360_menu.png`.

### 11.1. Acceso y menú principal

| Inicio de sesión | Selección de dificultad |
|---|---|
| ![Inicio de sesión](docs/evidencias/capturas/01-login.jpg) | ![Selección de dificultad](docs/evidencias/capturas/03-inicio-seleccion-nivel.jpg) |
| **Registro** | **Instrucciones** |
| ![Registro](docs/evidencias/capturas/02-registro.jpg) | ![Instrucciones](docs/evidencias/capturas/04-instrucciones.jpg) |

### 11.2. Partidas en los tres niveles

| Nivel | Tablero en juego | Victoria | Resultado guardado |
|---|---|---|---|
| Fácil (4 × 4) | ![Fácil en juego](docs/evidencias/capturas/05-facil-en-juego.jpg) | ![Fácil victoria](docs/evidencias/capturas/05-facil-victoria.jpg) | ![Fácil resultado](docs/evidencias/capturas/05-facil-resultado.jpg) |
| Normal (4 × 5) | ![Normal en juego](docs/evidencias/capturas/06-normal-en-juego.jpg) | ![Normal victoria](docs/evidencias/capturas/06-normal-victoria.jpg) | ![Normal resultado](docs/evidencias/capturas/06-normal-resultado.jpg) |
| Difícil (6 × 6) | ![Difícil en juego](docs/evidencias/capturas/07-dificil-en-juego.jpg) | ![Difícil victoria](docs/evidencias/capturas/07-dificil-victoria.jpg) | ![Difícil resultado](docs/evidencias/capturas/07-dificil-resultado.jpg) |

Los puntajes coinciden con la fórmula de la sección 4. Por ejemplo, en Difícil con 22 s de duración y 2 fallos: (1000 + 5 × 188 − 25 × 2) × 2,0 = **3780**.

### 11.3. TOP 5 semanal por dificultad

Tres jugadores completaron una partida oficial en cada nivel con distinta cantidad de fallos. Cada dificultad muestra su propia tabla y los puntos de un nivel no se suman a los de otro.

| Fácil | Normal | Difícil |
|---|---|---|
| ![TOP 5 Fácil](docs/evidencias/capturas/12a-top5-facil.jpg) | ![TOP 5 Normal](docs/evidencias/capturas/12b-top5-normal.jpg) | ![TOP 5 Difícil](docs/evidencias/capturas/12c-top5-dificil.jpg) |

### 11.4. Perfil, historial y clasificación

| Perfil y estadísticas | Historial |
|---|---|
| ![Perfil](docs/evidencias/capturas/08-perfil.jpg) | ![Historial](docs/evidencias/capturas/09-historial.jpg) |
| **Clasificación Fácil** | **Clasificación Difícil** |
| ![Clasificación Fácil](docs/evidencias/capturas/10-clasificacion-facil.jpg) | ![Clasificación Difícil](docs/evidencias/capturas/11-clasificacion-dificil.jpg) |

### 11.5. Administración y teléfono

| Panel `/admin/` | Partidas en el panel |
|---|---|
| ![Panel admin](docs/evidencias/capturas/14-panel-admin.jpg) | ![Partidas admin](docs/evidencias/capturas/15-admin-partidas.jpg) |
| **Teléfono: menú** | **Teléfono: tablero** |
| <img src="docs/evidencias/capturas/16-movil-inicio.jpg" width="260" alt="Menú en teléfono"> | <img src="docs/evidencias/capturas/17-movil-tablero.jpg" width="260" alt="Tablero en teléfono"> |

### 11.6. Registros técnicos

| Evidencia | Resultado | Registro |
|---|---|---|
| Pruebas automatizadas con Chromium | `Ran 53 tests` · `OK` (0 omitidas) | [pruebas-automatizadas.txt](docs/evidencias/registros/pruebas-automatizadas.txt) |
| Respaldo y restauración | `pg_dump` → `pg_restore` en la base separada `sonic_restaurada`; conteos idénticos en usuarios, personajes, partidas y movimientos | [respaldo-restauracion.txt](docs/evidencias/registros/respaldo-restauracion.txt) |
| Prueba de carga moderada | 1000 solicitudes con 25 concurrentes: 100 % HTTP 200, p95 ≈ 38 ms | [prueba-carga.txt](docs/evidencias/registros/prueba-carga.txt) |
| Fallo controlado | Con PostgreSQL detenido, `/salud/` responde HTTP 503; al reiniciarlo vuelve a HTTP 200 sin perder partidas | [fallo-controlado.txt](docs/evidencias/registros/fallo-controlado.txt) |
| Casos M1–M6 | Los seis cumplen | [casos-m1-m6.txt](docs/evidencias/registros/casos-m1-m6.txt) |
| Matriz M1–M6 y C01–C17 (28 nov 2026) | 24 aprobadas, 0 fallidas y 1 subprueba `scp` en `REQUIERE_HOST` | [MATRIZ-PRUEBAS.md](docs/evidencias/MATRIZ-PRUEBAS.md) |
| Arquitectura y recursos (28 nov 2026) | `x86_64`, 4 vCPU, kernel 7.3.5 compartido, redes `frontend`/`backend`, límites 1,0/0,5 CPU y 512/128 MiB | [EVIDENCIAS-ARQUITECTURA-RECURSOS.md](docs/evidencias/EVIDENCIAS-ARQUITECTURA-RECURSOS.md) · [salida cruda](docs/evidencias/registros/arquitectura_recursos_2026-11-28.txt) |
| Prueba de carga local con cgroups (28 nov 2026) | 1800 solicitudes, 100 % HTTP 200; ~60 req/s; latencia media 165 ms → 324 ms; web al 100 % de 1 CPU y db al 100 % de 0,5 CPU | [prueba_carga_2026-11-28.txt](docs/evidencias/registros/prueba_carga_2026-11-28.txt) · [docker_stats_carga.txt](docs/evidencias/registros/docker_stats_carga.txt) |
| Carga pública con `ab` (primera ronda) | 3 × 300 con `-c 10` y 3 × 300 con `-c 20`; 0 fallidas; 17,05 vs 30,05 req/s; tiempo medio 586 vs 665 ms | [ab_publico_2026-11-28.txt](docs/evidencias/registros/ab_publico_2026-11-28.txt) · [docker_stats_ab_publico.txt](docs/evidencias/registros/docker_stats_ab_publico.txt) |
| Oracle: host y cgroups (28/29 nov) | aarch64, 1 vCPU Neoverse-N1, KVM, 5,8 GiB, 45 GB, kernel `7.0.0-1013-oracle`; web 1,0 CPU / 512 MiB, db 0,5 / 512 MiB, proxy 0,5 / 128 MiB | [oracle_host_2026-11-28.txt](docs/evidencias/registros/oracle_host_2026-11-28.txt) · [oracle_contenedores_2026-11-28.txt](docs/evidencias/registros/oracle_contenedores_2026-11-28.txt) |
| Oracle: Docker con `sudo` (28/29 nov) | `images`, `history`, `compose ps/top`, `network ls/inspect`, `volume ls`, `stats`; web, db y proxy activos; redes y volúmenes confirmados | [Registro y capturas de Docker](docs/evidencias/EVIDENCIAS-DOCKER-ORACLE-2026-11-28.md) |
| Oracle: carga real `ab` + cgroups | 16,78 vs 30,21 req/s; 596 vs 663 ms; 0 fallos; web 20,8 % → 41,1 %, db 16,5 % → 33,2 %; memoria web ~160 MiB y db ~112–118 MiB | [oracle_carga_ab_2026-11-28.txt](docs/evidencias/registros/oracle_carga_ab_2026-11-28.txt) · [oracle_carga/](docs/evidencias/registros/oracle_carga/) |
| Suite en contenedor (28 nov 2026) | `Ran 53 tests` · `OK (skipped=4)`; las 4 omitidas son de navegador/táctil sin `CHROMIUM_BIN` | [pruebas-automatizadas_2026-11-28.txt](docs/evidencias/registros/pruebas-automatizadas_2026-11-28.txt) |
| Persistencia tras `down`/`up -d` (C15) | Volúmenes conservados; usuarios 15, personajes 18, partidas 106 y movimientos 677 antes y después | [persistencia_c15_2026-11-28.txt](docs/evidencias/registros/persistencia_c15_2026-11-28.txt) |
| HTTPS público (C16) | HTTP 308 → HTTPS; certificado Let's Encrypt válido; `/salud/` HTTP 200 | [https_c16_2026-11-28.txt](docs/evidencias/registros/https_c16_2026-11-28.txt) |
| Login público (C02) | Login 200, `/jugar/` 200, `/perfil/` 200, logout 200 y redirección posterior al login | [c02_publico_2026-11-28.json](docs/evidencias/registros/c02_publico_2026-11-28.json) |
| Respaldo y restauración (C17) | `pg_dump -Fc` de 83 KiB; marca borrada y recuperada en `sonic_restaurada_qa` con `pg_restore --clean --if-exists` | [respaldo_restauracion_c17_2026-11-28.txt](docs/evidencias/registros/respaldo_restauracion_c17_2026-11-28.txt) |
| Casos C09, C12, C13, C15, C16 y C17 | Recarga sin reiniciar tiempo, audio persistente, 360 px sin scroll horizontal, persistencia y respaldo | [casos_extra_2026-11-28.txt](docs/evidencias/registros/casos_extra_2026-11-28.txt) |
| Recursos del servidor Oracle | Host, cgroups, red y carga ejecutados; faltan `docker images/history/ps/top/network/volumes` y C17/scp (requieren `sudo`) | [EVIDENCIAS-ARQUITECTURA-RECURSOS.md](docs/evidencias/EVIDENCIAS-ARQUITECTURA-RECURSOS.md) |

Los resultados de carga son de la instalación local y no representan la capacidad de la máquina de Oracle. Para repetir la prueba contra otro servidor: `python scripts/prueba_carga.py https://<servidor> 300 10`.

### 11.7. Casos de prueba M1–M6 del Memory Game y relación con cada equipo

La guía (sección 5.1, *Validaciones y casos de prueba del juego*) define seis casos propios del Memory Game. Los ejecutamos por HTTP contra el juego con [`scripts/casos_m1_m6.py`](scripts/casos_m1_m6.py), y las respuestas reales quedaron en [`casos-m1-m6.txt`](docs/evidencias/registros/casos-m1-m6.txt). **Los seis casos cumplen.** La ejecución actualizada del 28 de noviembre, junto con C01–C17, está en [`MATRIZ-PRUEBAS.md`](docs/evidencias/MATRIZ-PRUEBAS.md).

| ID | Caso | Resultado esperado (guía) | Resultado obtenido | Prueba automatizada |
|---|---|---|---|---|
| M1 | Voltear la misma carta dos veces | La segunda acción se rechaza sin contar fallo | HTTP 400 «Esta carta ya está descubierta»; fallos = 0 | `test_validacion_secuencia_posicion_y_bloqueo` |
| M2 | Voltear una carta ya emparejada | 400 con mensaje; estado sin cambios | HTTP 400; fallos, parejas, secuencia y estado idénticos antes y después | Cubierto por el script (sin prueba unitaria propia) |
| M3 | Ver el tablero en las herramientas del navegador | El JSON no contiene el orden completo | HTML sin datos de posición; `/estado/` y `/accion/` solo entregan las cartas visibles o emparejadas | `test_api_propiedad_metodos_y_estado_sin_tablero_oculto`, `test_tablero_oculto_y_primer_volteo` |
| M4 | Alcanzar fallos permitidos + 1 | PERDIDA; nuevas acciones 409 | Fallo 23 en Difícil → PERDIDA, puntaje 0; la siguiente acción responde HTTP 409 | `test_limite_de_fallos_y_derrota` |
| M5 | Encontrar todas las parejas | GANADA y puntaje según la fórmula | Normal con 3 fallos y 145 s restantes: (1000 + 725 − 75) × 1,5 = **2475**, igual al guardado | `test_victoria_puntaje_unico_y_cierre` |
| M6 | Dejar correr el tiempo | TIEMPO_AGOTADO; puntaje 0 | A los 150 s el servidor marca TIEMPO_AGOTADO, puntaje 0 y rechaza volteos con 409 | `test_tiempo_se_controla_en_el_servidor`, `test_api_rechaza_jugada_despues_del_tiempo_oficial` |

| M3: JSON de `/api/partidas/<id>/estado/` (3 de 36 cartas) | M4: derrota por fallos | M6: tiempo agotado |
|---|---|---|
| ![M3 JSON](docs/evidencias/capturas/m3-json-estado.jpg) | ![M4 derrota](docs/evidencias/capturas/m4-derrota.jpg) | ![M6 tiempo agotado](docs/evidencias/capturas/m6-tiempo-agotado.jpg) |

**Aclaración sobre M3 y la vista previa.** La guía exige una vista previa de 3 s en Fácil y 1,5 s en Normal. Para mostrar todas las cartas durante esa vista, el navegador tiene que recibirlas, así que la respuesta de `POST /partidas/<id>/vista-previa/` sí trae el tablero de ese nivel. El proyecto limita esa exposición: la respuesta se entrega **una sola vez** (una segunda solicitud devuelve `cartas: []`), solo por POST, con `Cache-Control: no-store`, sin la semilla, y no aparece en el HTML ni en las respuestas de estado o de jugadas. En Difícil no hay vista previa, por lo que el orden nunca sale del servidor.

#### Relación de cada caso con cada equipo

Usamos los cinco roles de la guía (sección 2.1). Aunque cada equipo tiene una responsabilidad principal, en la defensa cualquier integrante debe poder explicar cualquier caso.

| Caso | Backend Django | Frontend y audio | Infraestructura (DevOps) | Calidad y documentación | Coordinación e integración |
|---|---|---|---|---|---|
| **M1** Misma carta dos veces | Rechaza en `voltear_carta()` una posición que ya está en `visibles`, sin sumar fallo ni movimiento | Ignora el segundo toque en la carta ya girada y no reproduce sonido de fallo | El bloqueo `select_for_update()` en PostgreSQL evita que dos solicitudes simultáneas cuenten doble | Ejecuta el caso y guarda la respuesta 400 | Verifica que la regla del servidor y la reacción de la interfaz coincidan |
| **M2** Carta ya emparejada | Rechaza posiciones de `emparejadas` con 400 y deja el estado intacto | Mantiene las parejas descubiertas con borde verde y sin responder al clic | La transacción atómica garantiza que un rechazo no deje cambios a medias en la base | Compara el estado antes y después; señala que falta una prueba unitaria propia | Prioriza agregar esa prueba antes de la entrega |
| **M3** Tablero oculto | `estado_publico()` solo devuelve cartas visibles y emparejadas; la semilla nunca sale | El tablero se dibuja con tapas; las imágenes llegan carta por carta o en la vista previa | HTTPS cifra las respuestas; `DJANGO_DEBUG=False` evita páginas de error con datos internos | Captura el JSON y documenta la excepción de la vista previa | Revisa que la vista previa cumpla la guía sin exponer más de lo necesario |
| **M4** Fallos + 1 | Cierra la partida en PERDIDA con puntaje 0 y responde 409 a toda acción posterior | Muestra «Se acabaron los intentos», el contador en rojo y el sonido de derrota | La partida perdida queda guardada en el volumen persistente de PostgreSQL | Fuerza 23 fallos en Difícil y registra el 409 | Confirma que el límite por nivel coincide con la tabla de la guía |
| **M5** Victoria | Calcula el puntaje solo en el servidor y lo guarda una única vez | Muestra «¡GANASTE!» con fallos y puntaje, y enlaza al resultado | La victoria alimenta el TOP 5 semanal guardado en la base del servidor | Compara el puntaje con el cálculo manual de la fórmula | Usa el caso en la demostración de la defensa |
| **M6** Tiempo agotado | El tiempo oficial se mide con la hora del servidor (`inicio_servidor`), no con el reloj del navegador | El temporizador llega a 0 s, parpadea y muestra «Se acabó el tiempo» | Docker y la VM mantienen la hora del servidor; un reinicio no regala tiempo | Deja correr 150 s sin jugar y verifica TIEMPO_AGOTADO y puntaje 0 en PostgreSQL | Verifica que recargar la página no reinicie el tiempo (relación con C09) |

### 11.8. Evidencias del 28 de noviembre de 2026

Capturas generadas con Playwright contra la instalación local (1280 × 720 de escritorio y 360 px de ancho en móvil). Los tres tableros se capturaron después de la vista previa correspondiente; el de 6 × 6 no tiene vista previa.

| Fácil 4 × 4 | Normal 4 × 5 | Difícil 6 × 6 |
|---|---|---|
| ![Tablero 4x4](docs/evidencias/capturas/tablero_4x4.png) | ![Tablero 4x5](docs/evidencias/capturas/tablero_4x5.png) | ![Tablero 6x6](docs/evidencias/capturas/tablero_6x6.png) |

| Móvil 360 px (tablero 6 × 6) | Panel de opciones a 360 px | Panel de audio (C12) |
|---|---|---|
| <img src="docs/evidencias/capturas/tablero_movil_360.png" width="260" alt="Tablero 6x6 a 360 px"> | <img src="docs/evidencias/capturas/C13_movil_360_menu.png" width="260" alt="Panel de opciones a 360 px"> | ![Panel de audio](docs/evidencias/capturas/C12_panel_audio.png) |

**M3 — la red no recibe el orden completo.** La imagen resume los tres payloads reales y las comprobaciones automáticas: `POST /partidas/nueva/` solo entrega metadatos, `/estado/` solo las cartas visibles/emparejadas y `/accion/` solo la carta volteada; el arreglo `orden` no aparece. La captura sin formato del endpoint se conserva en [`M3_estado_endpoint.png`](docs/evidencias/capturas/M3_estado_endpoint.png) y los cuerpos completos en [`m3_payloads_2026-11-28.json`](docs/evidencias/registros/m3_payloads_2026-11-28.json).

![M3 red sin orden](docs/evidencias/capturas/M3_network_sin_orden.png)

**Resumen de la ejecución.** 24 casos aprobados, 0 fallidos y 1 subprueba `REQUIERE_HOST` (copia `scp` de C17). Las pruebas destructivas C15 y C17 se hicieron en local para no alterar Oracle; C02 (login/logout) y C16 (HTTPS y salud) se verificaron contra el sitio público. En Oracle se midieron además el host, los cgroups y la carga real: 16,78 vs 30,21 req/s con 0 fallos. El detalle completo, con procedimiento y resultado de cada caso, está en [`MATRIZ-PRUEBAS.md`](docs/evidencias/MATRIZ-PRUEBAS.md). La explicación de CPU, memoria, kernel, redes, volúmenes, cgroups y carga está en [`EVIDENCIAS-ARQUITECTURA-RECURSOS.md`](docs/evidencias/EVIDENCIAS-ARQUITECTURA-RECURSOS.md).

## 12. Administración y actualizaciones de Oracle Cloud

Los siguientes comandos corresponden al servidor **Ubuntu de Oracle**, dentro del directorio `~/sonic-memory-card`. No deben ejecutarse en PowerShell de Windows. Los archivos `.env`, `Caddyfile`, `config/settings.py` y `docker-compose.yml` pueden contener ajustes propios de producción y no deben sobrescribirse sin revisión.

### Revisar el estado del servidor

```bash
cd ~/sonic-memory-card
git status --short
sudo docker compose ps
sudo docker stats --no-stream
sudo docker compose logs --tail=50 web
```

### Revisar y descargar una actualización sin perder configuraciones

```bash
cd ~/sonic-memory-card
git fetch origin main
git --no-pager diff --name-only HEAD origin/main
```

Solo si los cambios entrantes **no entran en conflicto con los archivos modificados del servidor** y se ha comprobado su contenido, se puede continuar:

```bash
git pull --ff-only origin main
sudo docker compose build web
sudo docker compose run --rm --no-deps -e DJANGO_DEBUG=False web python manage.py test memory
```

Si las pruebas terminan correctamente y se ha planificado la publicación:

```bash
sudo docker compose up -d --no-deps web
sudo docker compose exec web python manage.py collectstatic --noinput
sudo docker compose ps
curl -IL --max-time 20 https://159-54-142-136.sslip.io/
```

Cuando una actualización incluye cambios de base de datos, primero deben revisarse las migraciones y realizar una copia de seguridad. Se debe coordinar la actualización de archivos estáticos para evitar que el navegador mezcle versiones del JavaScript durante el despliegue.

### Respaldo y recuperación

La base de datos utiliza un volumen persistente. **No utilizar `docker compose down -v`** para reiniciar o actualizar. La creación de un respaldo con `pg_dump` es un paso distinto de la **restauración verificada con `pg_restore`**: esta última sigue pendiente de una prueba documentada en una base aislada. Las copias deben protegerse y, preferiblemente, almacenarse también fuera del servidor.

### Seguimiento y comprobación

Para revisar contenedores, redes, volúmenes y consumo de recursos se pueden utilizar `sudo docker compose ps`, `sudo docker network ls`, `sudo docker volume ls`, `sudo docker stats --no-stream` y los registros de cada servicio. El resultado de estas verificaciones debe conservarse como evidencia técnica de la entrega.

## 13. Guía del proyecto y créditos de recursos

### Referencia académica

El desarrollo se basa en la **Guía General del Proyecto Final de Arquitectura de Computadoras de la UTH**, principalmente en las secciones sobre tecnologías, Memory Game, infraestructura, pruebas, entregables y evaluación.

### Créditos y atribuciones

Sonic Memory Card es un proyecto académico **no oficial** inspirado en el universo de Sonic the Hedgehog. Reconocemos a SEGA y a los demás titulares de los personajes, juegos y composiciones. La referencia a un artista o una plataforma no equivale automáticamente a autorización o licencia para redistribuir su obra. Los enlaces siguientes corresponden a las fuentes **registradas en nuestro documento original de créditos**, no necesariamente a la autoría definitiva de cada archivo usado.

#### Música

| Uso documentado | Música | Videojuego / autor identificado | Fuente o referencia |
|---|---|---|---|
| Menús | Chao Garden Extended Mix | Sonic Adventure 2 / publicación de SEGA | [Referencia en YouTube](https://www.youtube.com/watch?v=_Uznh4WfOPg) · [Catálogo de SEGA](https://sst.sega.jp/catalog/s065.html) |
| Durante las partidas | Lights, Camera, Action! | Sonic Mania, Studiopolis Zone Act 1 / Tee Lopes | [Referencia en YouTube](https://www.youtube.com/watch?v=NIWyZmFSep0) |
| Últimos 15 segundos | Sonic Drowning Theme | Sonic the Hedgehog (1991) | [Referencia de audio](https://www.myinstants.com/es/instant/sonic-drowning-music-55284/) |

#### Imágenes y personajes

| N.º | Personaje | Fuente o publicación registrada |
|---:|---|---|
| 1 | Amy Rose | [Meshy — Amy Rose](https://www.meshy.ai/es/tags/amyrose) |
| 2 | Belle the Tinkerer | [Pinterest — referencia proporcionada](https://www.pinterest.com/ideas/tiara-the-manx/912357057396/) |
| 3 | Blaze the Cat | [Wiki de Videojuegos — Blaze](https://videojuegos.fandom.com/es/wiki/Blaze_the_Cat) |
| 4 | Dr. Eggman | [Mario & Sonic Games Wiki](https://mario-sonic-games.fandom.com/wiki/Dr._Eggman) |
| 5 | Jewel the Beetle | [Nibroc-Rock — DeviantArt](https://www.deviantart.com/nibroc-rock/art/Jewel-the-Beetle-Render-835902994) |
| 6 | Kit the Fennec | [JollyLink — DeviantArt](https://www.deviantart.com/jollylink/art/Kit-sunami-913006678) |
| 7 | Knuckles the Echidna | [Sonic X Heroes Forever Wiki](https://sonic-x-heroes-forever.fandom.com/wiki/Knuckles_the_Echidna) |
| 8 | Lanolin the Sheep | [theEyZmaster — Newgrounds](https://www.newgrounds.com/art/view/theeyzmaster/sonic-lanolin) |
| 9 | Metal Sonic | [TheMarioMan56 — DeviantArt](https://www.deviantart.com/themarioman56/art/Dark-Metal-Sonic-846552094) |
| 10 | Mimic the Octopus | [IDW Sonic Wiki](https://idwsonic.fandom.com/wiki/Mimic_the_Octopus) |
| 11 | Rouge the Bat | [RougeAndGlaceon — DeviantArt](https://www.deviantart.com/rougeandglaceon/art/Rouge-the-bat%27s-wings-are-part-of-her-back.-1044717860) |
| 12 | Shadow the Hedgehog | [Pinterest — Shadow Gaming](https://www.pinterest.com/andre8924/shadow-gaming/) |
| 13 | Silver the Hedgehog | [TotallyNotIncina — DeviantArt](https://www.deviantart.com/totallynotincina/art/Silver-the-Hedgehog-987103244) |
| 14 | Sonic the Hedgehog | [FreePNGImg — Sonic](https://freepngimg.com/png/82860-sonic-toy-episode-character-fictional-the-hedgehog) |
| 15 | Surge the Tenrec | [DeviantArt — galería de referencia](https://www.deviantart.com/morelikethis/ziomal1987/1321986768?page=4) |
| 16 | Miles «Tails» Prower | [Condoripedia — Tails](https://condoripedia-oficial.fandom.com/es/wiki/Miles_%22Tails%22_Prower) |
| 17 | Tangle the Lemur | [JCThornton — DeviantArt](https://www.deviantart.com/jcthornton/art/%2B3D-Model-Download%2B-Tangle-The-Lemur-824947605) |
| 18 | Whisper the Wolf | [Pinterest — smilesfps](https://www.pinterest.com/pin/smilesfps-smilesfps-on-x--755056693793950877/) |

**Documento detallado:** [CREDITOS.md — fuentes, autores, referencias y condiciones](CREDITOS.md).

---

**Universidad Tecnológica de Honduras · Arquitectura de Computadoras · Proyecto Sonic Memory Card**

## Aclaración sobre las contribuciones del equipo

Raúl Andrés Raudales García y Stanley Lemuel Goff Sterbroock
trabajaron conjuntamente utilizando la cuenta `raraudales-glitch`.

Por ello, sus contribuciones aparecen agrupadas en el historial
de GitHub y no pueden distinguirse individualmente.

Para mayor información, consultar el documento
[APORTES-STANLEY.md](docs/evidencias/APORTES-STANLEY.md).

## Usuario de prueba para evaluacion academica

- Usuario: `DOCENTE_UTH`
- Rol: Jugador normal.
- URL: https://159-54-142-136.sslip.io/
- Inicio de sesion comprobado el 6 de diciembre de 2026.
- La contrasena se entrega al docente por un canal privado.


## Credenciales de evaluacion docente

- URL: https://159-54-142-136.sslip.io/
- Usuario: DOCENTE_UTH
- Contraseña: DOCENTEPRUEBA12
- Rol: Jugador sin permisos administrativos.

Cuenta destinada a la evaluacion academica del proyecto.

## Condiciones de uso de los recursos individuales

Los recursos graficos, ilustraciones, musica y efectos de
sonido se destinan al uso gratuito, personal y educativo,
respetando las siguientes condiciones:

- No utilizarlos con fines lucrativos.
- No venderlos ni comercializarlos.
- No redistribuirlos sin autorizacion.
- No utilizarlos para promover discursos de odio.
- No utilizarlos con fines discriminatorios o actividades indebidas.
- Respetar la autoria y los creditos correspondientes.

Estas condiciones respetan las licencias originales de
cada recurso y los derechos de sus respectivos autores.

Para consultar las atribuciones individuales, revisar
[CREDITOS.md](CREDITOS.md).

