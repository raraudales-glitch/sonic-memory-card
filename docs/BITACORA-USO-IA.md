# Bitácora de uso de inteligencia artificial

**Proyecto:** Sonic Memory Card  
**Universidad:** Universidad Tecnológica de Honduras (UTH)  
**Periodo documentado:** noviembre y diciembre de 2026  
**Herramienta consultada:** ChatGPT (OpenAI)

## Propósito

Durante el desarrollo del proyecto utilizamos ChatGPT como herramienta de consulta para comprender conceptos técnicos, comparar alternativas y orientar la resolución de problemas. Las respuestas se tomaron como recomendaciones que el equipo debía contrastar con la configuración real de Linux, Docker, Django, PostgreSQL y Oracle Cloud.

## Consultas y decisiones apoyadas por IA

| Tema consultado | Para qué se utilizó ChatGPT | Decisión o procedimiento del equipo | Cómo se comprobó |
|---|---|---|---|
| Elección de infraestructura | Preguntamos qué era más adecuado para publicar una aplicación Django con PostgreSQL: una VPS o alternativas de alojamiento. | Optamos por una máquina virtual Linux en Oracle Cloud, con control sobre el sistema, los contenedores y la red. | Despliegue público de Sonic Memory Card sobre Ubuntu, Docker Compose, Gunicorn y Caddy. |
| Organización de servicios | Consultamos cómo separar la aplicación, la base de datos y el proxy inverso. | Utilizamos servicios `web`, `db` y `proxy`, redes de Docker y volúmenes persistentes. | Inspección de los contenedores, las redes y los montajes documentada en las evidencias de arquitectura. |
| Acceso a la VPS por SSH | Consultamos cómo conectarnos desde Windows PowerShell y solucionar errores de rutas de archivos de claves y autenticación. | Se utilizó autenticación por clave SSH para ingresar a Ubuntu. | Sesiones SSH exitosas y verificaciones del servicio `ssh` del servidor. |
| Acceso de otros integrantes sin crear otra cuenta de Oracle Cloud | Preguntamos cómo permitir que otra persona administrara o consultara el mismo servidor mediante SSH, sin darle acceso a la consola de Oracle ni crear una nueva VPS. | Se creó una cuenta de Linux individual para Gustavo, con su propia clave pública en `authorized_keys` y sin agregarlo a los grupos `sudo` o `docker`. | Huella de la clave SSH registrada, comprobación de grupos y mediciones efectuadas desde la cuenta `gustavo`. |
| Permisos y protección del servidor | Consultamos la diferencia entre acceso SSH normal, administración con `sudo` y acceso al grupo `docker`. | Se mantuvo el principio de permisos mínimos: los integrantes pueden consultar lo autorizado sin recibir automáticamente control de la aplicación o de PostgreSQL. | Las mediciones de Gustavo se realizaron mediante `/proc`, cgroups, `ps`, `ip` y `ss`, sin usar comandos administrativos de Docker. |
| Base de datos y continuidad | Consultamos cómo verificar PostgreSQL, preparar respaldos y evitar la pérdida de partidas durante actualizaciones. | Se utilizaron volúmenes y respaldos `pg_dump`; las restauraciones destructivas se probaron en una base local aislada. | Registros de persistencia, respaldo y restauración de la carpeta `docs/evidencias/registros/`. |
| Pruebas y documentación | Consultamos cómo organizar casos de prueba, registrar errores y preparar evidencias para la guía de Arquitectura de Computadoras. | Se prepararon registros y matrices para M1–M6 y C01–C17, capturas de juego y mediciones de CPU, memoria y red. | [`MATRIZ-PRUEBAS.md`](evidencias/MATRIZ-PRUEBAS.md) y [`EVIDENCIAS-ARQUITECTURA-RECURSOS.md`](evidencias/EVIDENCIAS-ARQUITECTURA-RECURSOS.md). |

## Alcance y responsabilidades

La inteligencia artificial se utilizó como apoyo para investigar alternativas, explicar comandos, revisar mensajes de error y estructurar documentación. No sustituyó las decisiones ni la ejecución práctica del equipo. Las pruebas, los registros y los resultados de rendimiento fueron obtenidos por los participantes en sus equipos y servidores, y se documentaron en el repositorio.

El uso de ChatGPT no equivale a una certificación automática del funcionamiento o de la seguridad: cada procedimiento debe verificarse en el entorno correspondiente antes de presentarse como completado. No deben publicarse contraseñas, claves privadas SSH ni secretos de producción.

## Evidencias relacionadas

- [Repositorio y documentación principal](../README.md).
- [Matriz de pruebas M1–M6 y C01–C17](evidencias/MATRIZ-PRUEBAS.md).
- [Arquitectura, recursos y carga de Oracle](evidencias/EVIDENCIAS-ARQUITECTURA-RECURSOS.md).
- [Registros de pruebas](evidencias/registros/).

**Estado de esta bitácora:** documentada. La revisión y entrega del informe académico completo se mantienen como actividades independientes.

---

## Actualizacion del 6 de diciembre de 2026

| Consulta a ChatGPT | Actividad realizada | Resultado |
|---|---|---|
| Verificacion HTTPS | Comprobacion del acceso publico y redireccion HTTP a HTTPS | Verificado |
| Usuario de evaluacion | Orientacion para crear una cuenta sin permisos administrativos | Inicio de sesion comprobado |
| Respaldo PostgreSQL | Generacion de una copia mediante pg_dump | Respaldo generado |
| Transferencia externa | Descarga del respaldo mediante SCP desde Oracle hacia Windows | Transferencia completada |
| Integridad de archivos | Comparacion SHA-256 entre Oracle y Windows | Hashes identicos |
| Evidencias fotograficas | Incorporacion de capturas reales al repositorio | Evidencia publicada |
| Documentacion tecnica | Actualizacion del README y matriz C17 | Actualizacion confirmada por el equipo |
| Licencias individuales | Revision de condiciones de uso de recursos graficos y sonoros | Condiciones documentadas; licencias pendientes de verificacion individual |
| Control de versiones | Orientacion para realizar commits y publicar cambios | Cambios publicados en GitHub |

### Evidencia del respaldo externo

- [Documento C17](evidencias/C17-RESPALDO-EXTERNO.md).
- [Captura original](evidencias/C17-RESPALDO-EXTERNO.png).

La inteligencia artificial proporciono instrucciones y apoyo
tecnico. Los comandos fueron ejecutados por el equipo y los
resultados se comprobaron mediante registros reales.

No se eliminaron usuarios, partidas ni estadisticas durante
el procedimiento de respaldo.

