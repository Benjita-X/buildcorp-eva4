# Informe Técnico — BuildCorp (Evaluación N.º 4: Programación Backend)

**Proyecto:** Sistema de Gestión y Préstamo de Herramientas BuildCorp  
**Arquitectura:** Aplicación distribuida con Django REST Framework + JWT + React + AWS (EC2 Frontend, EC2 Backend, RDS PostgreSQL, S3, API Gateway y CloudWatch)

---

## 1. Arquitectura Distribuida y Separación de Responsabilidades

```
Usuario (Navegador)
   │
   ├──► EC2 Frontend (Nginx + React + Tailwind)
   │         │ (Solicitudes JSON + Bearer JWT)
   │         ▼
   └──► Amazon API Gateway (HTTP API + Rate Limit 2 req/s, Burst 5)
             │
             ▼
        EC2 Backend (Nginx + Gunicorn + Django REST Framework)
             ├──► Amazon RDS (PostgreSQL, puerto 5432, TLS, cifrado en reposo)
             ├──► Amazon S3 (Estáticos y fichas técnicas, SSE-S3, Block Public Access, URLs prefirmadas)
             └──► Amazon CloudWatch + SNS (Métricas EC2 y alarma CPUUtilization)
```

| Componente | Responsabilidad en BuildCorp | Archivo / Recurso asociado |
|---|---|---|
| **EC2 Frontend** | Sirve la SPA compilada (`frontend/dist`) mediante Nginx. | `deploy/frontend/nginx-frontend.conf` |
| **API Gateway (HTTP API)** | Expone la API pública y aplica limitación de solicitudes (throttling). | Ruta `ANY /{proxy+}` + stage `$default` |
| **EC2 Backend** | Ejecuta Django REST Framework + SimpleJWT detrás de Nginx y Gunicorn. | `backend/config/settings.py`, `deploy/backend/` |
| **RDS PostgreSQL** | Persistencia relacional de las 5 entidades, separada de la EC2 del backend. | `DATABASES` en `backend/config/settings.py` |
| **Amazon S3** | Almacena archivos estáticos y fichas de activos con URLs prefirmadas. | `STORAGES` en `backend/config/settings.py` |
| **CloudWatch + SNS** | Observabilidad de EC2 y alerta automática por umbral de CPU. | Alarma `buildcorp-backend-cpu-alta` |

---

## 2. API RESTful, Entidades, JWT y Autorización (Actividad 1)

### 2.1 Entidades relacionadas (5 modelos en `backend/api/models.py`)

1. **`Categoria`**: agrupa herramientas/maquinaria (`nombre`, `descripcion`, `activa`).
2. **`Bodega`**: ubicación física (`codigo`, `nombre`, `ciudad`, `direccion`, `activa`).
3. **`Contratista`**: subcontratistas habilitados o bloqueados (`rut`, `razon_social`, `email`, `telefono`, `bloqueado`).
4. **`Activo`**: herramientas con `ForeignKey` hacia `Categoria` y `Bodega` (`on_delete=PROTECT`), `estado` (`DISPONIBLE`, `EN_USO`, `MANTENIMIENTO`, `BAJA`), `tarifa_diaria` y `ficha_archivo` (`FileField` hacia S3).
5. **`Prestamo`**: vincula `Activo`, `Contratista` y usuario creador (`AUTH_USER_MODEL`), registra fechas (`fecha_entrega`, `fecha_compromiso`, `fecha_devolucion`), `estado` y `tarifa_aplicada`.

### 2.2 Endpoints CRUD y Autenticación

- `GET /api/health/` — verificación pública de API, base de datos y storage.
- `POST /api/auth/token/` — emisión de JWT (`access` 30 min, `refresh` 1 día).
- `POST /api/auth/token/refresh/` — renovación del token `access`.
- `GET /api/auth/me/` — perfil y rol del usuario autenticado.
- `GET /api/docs/` — documentación OpenAPI/Swagger (`drf-spectacular`).
- `/api/categorias/`, `/api/bodegas/`, `/api/contratistas/`, `/api/activos/`, `/api/prestamos/` — CRUD completo (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`).
- `GET /api/activos/<id>/archivo-url/` — entrega URL prefirmada de S3 para la ficha adjunta.

### 2.3 Validaciones y Autorización (`backend/api/serializers.py` y `permissions.py`)

- **Validaciones:** RUT chileno (`^\d{7,8}-[\dkK]$`), `tarifa_diaria > 0`, extensiones de archivo permitidas (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.webp`, máx. 5 MB), prohibición de prestar a un contratista bloqueado o un activo que no esté `DISPONIBLE`, y coherencia de fechas (`fecha_compromiso >= fecha_entrega`). Las eliminaciones bloqueadas por integridad referencial (`ProtectedError`) responden `HTTP 409 Conflict`.
- **Autorización (`PermisoPorRol`):**
  - `Consulta`: solo `GET`.
  - `Operador`: `GET`, `POST`, `PUT`, `PATCH` (recibe `403` en `DELETE`).
  - `Administrador`: CRUD completo incluyendo `DELETE`.

> **[ESPACIO PARA CAPTURAS P1–P4]:** Insertar aquí captura de Swagger `/api/docs/`, prueba desde el frontend con el visor JSON abierto y registro guardado en RDS.

---

## 3. Desarrollo Seguro: SAST y DAST (Actividad 2)

### 3.1 Comparación entre SAST y DAST

| Criterio | SAST (Static Application Security Testing) | DAST (Dynamic Application Security Testing) |
|---|---|---|
| **Herramienta usada** | **SonarQube** | **OWASP ZAP** (Baseline Scan) |
| **Qué analiza** | Código fuente en reposo (sin ejecutar la aplicación). | La aplicación desplegada y en ejecución mediante peticiones HTTP. |
| **Tipo de acceso** | Caja blanca (lee archivos `.py`, configuración, dependencias). | Caja negra (no necesita conocer el código fuente). |
| **Vulnerabilidades que detecta** | Secretos hardcodeados, inyección SQL en código, funciones inseguras, complejidad, *code smells*, bugs lógicos. | Cabeceras HTTP faltantes, CORS permisivo, XSS reflejado, cookies sin `HttpOnly`/`Secure`, exposición de versiones del servidor, errores 500. |
| **Limitaciones** | No detecta errores de despliegue en runtime (Nginx, Security Groups, CORS real en AWS) y puede generar falsos positivos. | No ve fallas internas en código no alcanzado durante el rastreo y requiere que el entorno esté en ejecución. |

### 3.2 Registro de Resultados y Hallazgos

- **SonarQube (SAST sobre `backend/`):**
  - *Alcance:* carpetas `api/` y `config/` excluyendo `migrations/` y `venv/` según `backend/sonar-project.properties`.
  - *Hallazgo / Verificación:* `[Completar tras ejecutar sonar-scanner: describir el issue o code smell detectado, su severidad, archivo/línea y cómo se corrigió o justificó]`.
- **OWASP ZAP (DAST sobre la URL desplegada):**
  - *Alcance:* análisis pasivo (`zap-baseline.py`) ejecutado contra la URL de API Gateway / EC2 Frontend.
  - *Hallazgo / Verificación:* `[Completar desde docs/evidencias/zap_report.html: indicar alerta detectada — por ej. cabeceras CSP/HSTS o server leak — riesgo y mitigación aplicada en Nginx/Django]`.

> **[ESPACIO PARA CAPTURAS P5]:** Insertar captura del dashboard de SonarQube y del resumen de alertas de `zap_report.html`.

---

## 4. Protección de Contraseñas y Criptografía (Actividad 3)

1. **¿Qué es una función hash y cuáles son sus propiedades?**  
   Es una función matemática unidireccional que transforma una entrada de tamaño arbitrario en un resumen (*digest*) de longitud fija. Sus propiedades fundamentales son: **determinista** (misma entrada produce mismo hash), **unidireccional/resistente a preimagen** (no se puede revertir el hash para obtener la clave original), **efecto avalancha** (cambiar 1 carácter cambia por completo el resultado) y **resistente a colisiones** (es computacionalmente inviable hallar dos entradas distintas con el mismo hash).

2. **Diferencias entre hash, cifrado y codificación:**
   - **Codificación** (ej. Base64, UTF-8): cambia el formato de representación para transporte o lectura; **no busca seguridad** y cualquiera puede revertirla sin clave.
   - **Cifrado** (ej. AES-256, TLS): es **bidireccional** usando una clave secreta (simétrica o asimétrica); sirve para proteger confidencialidad cuando el dato necesita recuperarse después.
   - **Hash** (ej. Argon2id, SHA-256): es **unidireccional** (sin clave de descifrado); se usa para verificar integridad y almacenar contraseñas sin guardarlas en texto plano.

3. **¿Qué es MD5 y por qué no es adecuado para contraseñas?**  
   MD5 es una función hash de 128 bits diseñada en 1991. Hoy es **criptográficamente insegura** porque presenta colisiones demostradas y, sobre todo, porque es **extremadamente rápida** de calcular en hardware moderno/GPU (miles de millones de intentos por segundo), facilitando ataques de fuerza bruta y tablas arcoíris.

4. **¿Qué es SHA y diferencias entre SHA-1, SHA-2 y SHA-3?**  
   SHA (*Secure Hash Algorithm*) es la familia de funciones hash estandarizadas por NIST:
   - **SHA-1 (160 bits):** obsoleta y vulnerable a colisiones prácticas (ataque SHAttered); no debe usarse en seguridad.
   - **SHA-2 (ej. SHA-256, SHA-512):** estándar actual seguro para integridad de archivos y firmas digitales (construcción Merkle-Damgård).
   - **SHA-3 (Keccak):** estándar moderno basado en función esponja (*sponge construction*), con estructura interna distinta a SHA-2 como alternativa resistente si surgieran debilidades en SHA-2.
   *(Nota: los SHA puros tampoco deben usarse solos para contraseñas porque son muy rápidos; se requieren funciones lentas/memory-hard como Argon2 o PBKDF2).*

5. **¿Qué es un salt, cómo se genera y por qué se utiliza?**  
   Es una cadena aleatoria y única generada con un generador criptográficamente seguro (`CSPRNG`) para cada contraseña antes de calcular el hash. Evita que dos usuarios con la misma clave tengan el mismo hash y **anula las tablas arcoíris (*rainbow tables*)** precalculadas, obligando al atacante a atacar cada usuario por separado.

6. **¿Cómo almacena Django las contraseñas (Argon2 y PBKDF2)?**  
   Django utiliza las funciones seguras integradas (`User.set_password()` / `check_password()`) y guarda en la columna `password` un string con formato `$algoritmo$parametros$salt$hash`. En este proyecto (`backend/config/settings.py`) se configuró **`Argon2PasswordHasher` (Argon2id)** como primera opción (resistente a GPU por consumo configurable de memoria y tiempo) y **`PBKDF2PasswordHasher`** como respaldo (derivación de clave mediante múltiples iteraciones de HMAC-SHA256).

> **[ESPACIO PARA CAPTURA ACTIVIDAD 3]:** Insertar salida de `python scripts/verify_password_hash.py admin` mostrando `argon2$argon2id$...`.

---

## 5. API Gateway y Protección de la API (Actividad 4)

- **Elección: HTTP API vs REST API:**  
  Se implementó **Amazon API Gateway HTTP API** porque actúa como proxy HTTP directo hacia EC2 Backend con **menor latencia y hasta ~70% menor costo** por solicitud que REST API, permitiendo además configurar **throttling** por etapa (`Rate = 2 req/s`, `Burst = 5`). Se elegiría **REST API** solo si se necesitaran características exclusivas como **AWS WAF integrado**, **Usage Plans con API Keys por cliente**, caché de respuestas o transformación VTL.
- **Diferencia entre conceptos de seguridad:**
  - **Autenticación:** verifica *quién es* el usuario (ej. `POST /api/auth/token/` validando credenciales y emitiendo JWT).
  - **Autorización:** verifica *qué puede hacer* ese usuario autenticado (ej. `PermisoPorRol` permitiendo `DELETE` solo a `Administrador`).
  - **Rate limiting / Throttling:** limita cuántas peticiones por segundo acepta la puerta de enlace (`HTTP 429` al exceder el umbral), protegiendo la disponibilidad del backend.
  - **Protección DDoS:** defensa a nivel de red/infraestructura contra ataques distribuidos masivos que buscan saturar ancho de banda o conexiones.
- **Función de AWS Shield y AWS WAF (conceptual):**
  - **AWS Shield:** servicio gestionado de protección DDoS en capas 3 y 4 (Shield Standard viene activo por defecto en AWS; Shield Advanced agrega mitigación L7, soporte 24/7 y protección de costos).
  - **AWS WAF:** *Web Application Firewall* en capa 7 (HTTP/HTTPS) que filtra solicitudes maliciosas según reglas (SQL Injection, XSS, bloqueo por IP/país o tasa por IP).

> **[ESPACIO PARA CAPTURAS P6]:** Captura de Throttling en API Gateway (`Rate=2, Burst=5`) y salida de `scripts/test_rate_limit.py` mostrando respuestas `429`.

---

## 6. Seguridad de PostgreSQL en Amazon RDS (Actividad 5)

- **Separación de capas:** la base de datos corre en un servicio gestionado independiente (Amazon RDS), sin compartir sistema operativo ni almacenamiento con la EC2 Backend.
- **Security Group:** el grupo `sg-buildcorp-rds` restringe el puerto TCP **`5432`** únicamente al Security Group `sg-buildcorp-backend`, con `Publicly accessible = No`.
- **Cifrado en reposo:** habilitado **al crear la instancia RDS** (AES-256 mediante KMS `aws/rds`), ya que RDS no permite activar el cifrado directamente sobre una instancia existente sin migrar mediante snapshot cifrado.
- **Tráfico en tránsito (TLS):** Django exige conexión cifrada configurando `DB_SSLMODE=require` en `backend/config/settings.py`.
- **Gestión segura de credenciales:** usuario, contraseña y host de RDS se inyectan mediante variables de entorno en `.env` (excluido en `.gitignore`).

---

## 7. Seguridad del Bucket S3 (Actividad 6)

- **Bucket y cifrado en reposo:** las fichas técnicas de activos (`FileField`) y archivos estáticos se almacenan en Amazon S3 con cifrado en reposo **SSE-S3** (`ServerSideEncryption: AES256`; compatible con **SSE-KMS** cuando se requiere auditoría/rotación de llaves propias en KMS).
- **Control de acceso (IAM y Block Public Access):** el bucket mantiene **Block Public Access** activado y ACLs deshabilitadas (`AWS_DEFAULT_ACL = None`). La EC2 Backend accede mediante un **IAM Instance Profile** con permisos acotados al bucket, sin almacenar `AWS_ACCESS_KEY_ID` en el código ni en `.env`.
- **Acceso controlado (URLs prefirmadas):** con `AWS_QUERYSTRING_AUTH = True`, el endpoint `GET /api/activos/<id>/archivo-url/` entrega una **URL prefirmada** válida por 300 segundos, permitiendo al frontend abrir archivos privados sin exponer el bucket al público.
- **Diferencia entre cifrado, control de acceso y versionado:**
  - **Cifrado (SSE-S3 / SSE-KMS):** protege los bytes guardados en disco para que nadie sin la clave pueda leerlos.
  - **Control de acceso (IAM / Bucket Policy / Block Public Access):** define *quién* y *desde dónde* puede leer o escribir objetos.
  - **Versionado:** conserva versiones históricas de cada objeto para recuperarse ante sobrescrituras o eliminaciones accidentales.

---

## 8. Monitoreo en CloudWatch y Respaldos en RDS (Actividades 7 y 8)

### 8.1 CloudWatch: Métricas, Logs y Alarmas (Actividad 7)
- **Métricas:** series numéricas en el tiempo que miden rendimiento/uso de recursos (ej. `CPUUtilization`, `NetworkIn`, `DiskReadOps` de EC2).
- **Logs:** registros textuales detallados de eventos de aplicación o sistema (ej. logs de Nginx, Gunicorn o Django).
- **Alarmas:** reglas que evalúan una métrica contra un umbral durante N períodos y disparan acciones (ej. notificar a un tópico **Amazon SNS** cuando `CPUUtilization > 70%`).

### 8.2 Respaldos y Recuperación en RDS (Actividad 8)
- **Respaldo automático vs Snapshot manual:**
  - *Respaldo automático:* lo gestiona RDS diariamente dentro de la ventana de respaldo junto con los *transaction logs*, permitiendo **Point-in-Time Recovery (PITR)** a cualquier segundo dentro del período de retención (y se elimina al borrar la instancia si no se indica retención).
  - *Snapshot manual:* copia completa tomada bajo demanda por el usuario; **no expira automáticamente** y permanece guardada incluso si se elimina la instancia RDS.
- **Alternativas de recuperación disponibles:**
  1. Restauración puntual (**PITR** - *Restore to point in time*) creando una nueva instancia al segundo exacto antes de un incidente.
  2. Restauración desde un **Snapshot** manual o automático creando una nueva instancia RDS.
- **Propuesta técnica para respaldo cada 7 horas:**  
  Amazon RDS no ofrece un parámetro nativo para ejecutar respaldos automáticos cada 7 horas (su programación automática es diaria). Para cumplir esa periodicidad, se diseñaría una automatización con **Amazon EventBridge Scheduler** configurado con expresión `rate(7 hours)` que invoque una función **AWS Lambda** (con un rol IAM de permiso `rds:CreateDBSnapshot`), la cual llame a `boto3.client('rds').create_db_snapshot(...)` con timestamp en el identificador y opcionalmente publique confirmación o error en **Amazon SNS**. A diferencia del respaldo automático nativo (que habilita PITR), esta automatización genera snapshots manuales independientes cada 7 horas.
