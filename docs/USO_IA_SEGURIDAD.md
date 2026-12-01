# Uso de Inteligencia Artificial y Validación Técnica (Seguridad)

De acuerdo con las reglas de la Evaluación N.º 4, este documento registra recomendaciones de seguridad obtenidas con asistencia de IA, su contraste con documentación oficial y la decisión técnica de aplicación o descarte en **BuildCorp Eva 4**.

---

## Recomendación 1: Priorizar Argon2id sobre PBKDF2 para almacenamiento de contraseñas en Django

- **Recomendación obtenida de IA:** Configurar `PASSWORD_HASHERS` poniendo `Argon2PasswordHasher` como primer algoritmo en `settings.py` (usando `argon2-cffi`), manteniendo `PBKDF2PasswordHasher` como respaldo para compatibilidad.
- **Contraste con documentación oficial:** La documentación oficial de Django (*Password management in Django*) señala que PBKDF2 es el valor por defecto seguro incluido sin dependencias externas, pero recomienda explícitamente **Argon2** como el algoritmo ganador de la *Password Hashing Competition* por su resistencia a ataques con GPU/ASIC al ser *memory-hard* (`https://docs.djangoproject.com/en/5.1/topics/auth/passwords/#using-argon2-with-django`).
- **Decisión:** **Aplicada.** Se configuró `PASSWORD_HASHERS` en `backend/config/settings.py` con `Argon2PasswordHasher` en primer lugar y se verificó mediante `scripts/verify_password_hash.py` que los hashes generados comienzan con `argon2$argon2id$`.

---

## Recomendación 2: Bucket S3 totalmente privado con Block Public Access + URLs prefirmadas + IAM Role

- **Recomendación obtenida de IA:** Desactivar cualquier acceso público en S3 (`Block Public Access`), deshabilitar ACLs (`AWS_DEFAULT_ACL = None`), exigir cifrado SSE-S3, autenticar la EC2 Backend mediante **IAM Instance Profile** (sin llaves estáticas en `.env`) y servir fichas técnicas de activos con **URLs prefirmadas** temporales (`AWS_QUERYSTRING_AUTH = True`).
- **Contraste con documentación oficial:** La guía oficial de seguridad de Amazon S3 (*Security best practices for Amazon S3*) recomienda mantener *Block Public Access* activado a nivel de bucket, usar roles IAM para cómputo en EC2 en lugar de credenciales de larga duración y utilizar *presigned URLs* con tiempo de expiración acotado para otorgar acceso temporal a objetos privados (`https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html`). Asimismo, `django-storages` documenta `AWS_DEFAULT_ACL = None` como obligatorio en buckets modernos con *Bucket Owner Enforced*.
- **Decisión:** **Aplicada.** Se configuró `STORAGES` en `backend/config/settings.py` con expiración por defecto de 300 segundos (`AWS_QUERYSTRING_EXPIRE = 300`), `ServerSideEncryption: AES256` y `AWS_DEFAULT_ACL = None`.

---

## Recomendación 3: Elegir API Gateway REST API + AWS WAF vs HTTP API con Throttling nativo

- **Recomendación obtenida de IA:** Utilizar **HTTP API** como puerta de enlace con throttling a nivel de etapa (`2 req/s`, ráfaga `5`) y reforzar cabeceras HTTP de seguridad en Nginx/Django (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `server_tokens off`), en lugar de desplegar **REST API + AWS WAF**.
- **Contraste con documentación oficial:** La documentación oficial de Amazon API Gateway (*Choosing between REST APIs and HTTP APIs*) confirma que **HTTP API** ofrece menor latencia y hasta ~70% menor costo por solicitud que REST API, soportando throttling a nivel de etapa (`ThrottlingRateLimit` y `ThrottlingBurstLimit`), mientras que **AWS WAF** y **Usage Plans/API Keys** son capacidades exclusivas de **REST API** (`https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html`). Por su parte, la propia pauta de la Evaluación N.º 4 indica que AWS WAF y AWS Shield son contenido conceptual y no obligatorio desplegarlos.
- **Decisión:** **Aplicada (HTTP API + Throttling + Headers Nginx/Django) / Descartado despliegue de AWS WAF.** Se justificó HTTP API por costo y latencia al no requerir *Usage Plans* ni VTL, y se descartó el despliegue de AWS WAF para mantener la arquitectura dentro del alcance obligatorio y evitar costos adicionales en cuenta personal.
