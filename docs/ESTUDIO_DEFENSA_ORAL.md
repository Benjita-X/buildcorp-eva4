# Guía de Estudio y Defensa Oral (5 Minutos) — BuildCorp Eva 4

Esta guía sigue exactamente el protocolo de evaluación de la página 8 del enunciado.

---

## 1. Cronograma de la Defensa (5:00 minutos)

### Minuto 0:00 – 1:00 | Demostración funcional
1. Abrir la web en **EC2 Frontend** (`http://<IP_FRONTEND>/`) e iniciar sesión con `admin`.
   - *"La autenticación emite un token JWT desde `/api/auth/token/` y el frontend lo envía en cada petición con `Authorization: Bearer`."*
2. Ir a la pestaña **Activos**, abrir abajo el panel **"Última respuesta API (HTTP + JSON)"** y crear un activo (o crear un **Préstamo**).
   - *"Al enviar el formulario en React, hace un `POST` en JSON hacia API Gateway → EC2 Backend → persiste en PostgreSQL RDS y actualiza la tabla."*
   - Si creaste un activo con archivo, haz clic en **"Ver archivo (S3)"** para mostrar la URL prefirmada.
3. *(Si tienes psql o quieres mostrar BD rápido)*: recargar la página o consultar `GET /api/activos/` para confirmar persistencia en RDS.

### Minuto 1:00 – 2:30 | Arquitectura y seguridad AWS
Mostrar tu **índice de evidencias** y recorrer rápido:
1. **API Gateway:** ruta `ANY /{proxy+}` + Throttling (`2 req/s`, burst `5`) + salida con rechazos `429`.
2. **RDS PostgreSQL:** `Publicly accessible: No`, `Encryption: Enabled`, Security Group puerto `5432` solo desde `sg-buildcorp-backend`.
3. **S3:** `Block Public Access: On`, cifrado `SSE-S3`, IAM Role en EC2 y acceso con URLs prefirmadas.

### Minuto 2:30 – 3:00 | SAST, DAST y Monitoreo
1. **SonarQube:** captura del análisis sobre `backend/` y hallazgo principal documentado.
2. **OWASP ZAP:** captura del reporte Baseline y alerta analizada.
3. **CloudWatch + RDS Backups:** gráfica `CPUUtilization`, alarma configurada (con SNS) y backups automáticos + snapshot manual de RDS.

### Minuto 3:00 – 5:00 | Dos preguntas técnicas orales (de bloques distintos)
Cada pregunta vale **10 puntos**: **5 pts concepto** + **5 pts cómo está aplicado en tu proyecto**.  
**Regla de oro:** responde siempre en 2 partes: *"Conceptualemente es X... Y en mi proyecto lo implementé en [archivo/servicio] haciendo Y."*

---

## 2. Banco de Respuestas (Bloques A, B, C y D)

### Bloque A — Desarrollo seguro, SAST y DAST
- **¿Diferencia entre SAST y DAST?**  
  *Concepto:* SAST analiza el código fuente en reposo (caja blanca) para detectar fallas internas como secretos o mala lógica; DAST analiza la aplicación ya desplegada enviando peticiones HTTP (caja negra) para detectar fallas de runtime como cabeceras faltantes o CORS mal configurado.  
  *En mi proyecto:* Ejecuté **SonarQube** sobre `backend/api` y `backend/config` (`sonar-project.properties`) y **OWASP ZAP Baseline** contra mi URL desplegada.
- **¿Por qué usaste ambas herramientas y no solo una?**  
  *Concepto:* Se complementan: SAST no ve errores de configuración de Nginx o API Gateway, y DAST no ve problemas internos en código no ejecutado.

### Bloque B — Criptografía y contraseñas
- **¿Diferencia entre hash, cifrado y codificación?**  
  *Concepto:* Codificación (Base64) solo cambia formato sin seguridad; cifrado (AES/TLS) es reversible con una clave; hash (Argon2/SHA-256) es unidireccional y no se puede revertir.  
  *En mi proyecto:* Las contraseñas en Django se guardan con hash unidireccional (`Argon2PasswordHasher` en `settings.py`), el tráfico a RDS usa cifrado TLS (`sslmode=require`), y las firmas/tokens JWT usan codificación Base64URL más firma criptográfica.
- **¿Por qué MD5 y SHA-1 no sirven para contraseñas, y para qué sirve el salt?**  
  *Concepto:* MD5 y SHA-1 tienen colisiones y son demasiado rápidos (vulnerables a fuerza bruta con GPU). Un **salt** es un valor aleatorio único por usuario generado con un CSPRNG que se mezcla antes de hashear para anular *rainbow tables* y evitar hashes idénticos para claves iguales.  
  *En mi proyecto:* Django genera un salt automático por usuario dentro del hash `argon2$argon2id$...`, verificable con `scripts/verify_password_hash.py`.
- **¿Diferencia entre SHA-2, SHA-3 y Argon2/PBKDF2?**  
  *Concepto:* SHA-2 y SHA-3 son hashes rápidos pensados para integridad; Argon2 y PBKDF2 son derivadores lentos con factor de costo (memoria/iteraciones) diseñados específicamente para contraseñas.

### Bloque C — API Gateway y protección de servicios
- **¿Por qué elegiste HTTP API en vez de REST API?**  
  *Concepto:* HTTP API es más rápida y hasta ~70% más económica para proxear peticiones hacia un backend. REST API solo se justifica cuando se necesitan funciones exclusivas como AWS WAF integrado, Usage Plans con API Keys por cliente, caché o VTL.  
  *En mi proyecto:* Usé HTTP API en `ANY /{proxy+}` hacia EC2 Backend y configuré throttling en el stage `$default` (`2 req/s`, ráfaga `5`), probado con `scripts/test_rate_limit.py` obteniendo HTTP `429`.
- **Diferencia entre autenticación, autorización, rate limiting y DDoS:**  
  *Concepto:* Autenticación = quién eres (JWT `/api/auth/token/`); Autorización = qué puedes hacer (`PermisoPorRol` en `api/permissions.py`: `Consulta` solo lee, `Operador` crea/edita, `Administrador` también elimina); Rate limiting = cuántas peticiones por segundo acepto (API Gateway `429`); DDoS = mitigar saturación masiva de tráfico (AWS Shield) y filtrado L7 (AWS WAF).

### Bloque D — AWS, cifrado, monitoreo y respaldos
- **¿Cómo aseguraste RDS PostgreSQL?**  
  *En mi proyecto:* Instancia separada de la EC2 Backend, `Publicly accessible: No`, Security Group `sg-buildcorp-rds` restringido al puerto `5432` solo desde `sg-buildcorp-backend`, **cifrado en reposo activado al crear** (porque no se puede activar después sin migrar vía snapshot cifrado), TLS con `DB_SSLMODE=require` y credenciales en `.env`.
- **¿Cómo aseguraste S3 sin hacer público el bucket?**  
  *En mi proyecto:* Bucket con **Block Public Access ON**, ACLs deshabilitadas (`AWS_DEFAULT_ACL = None`), cifrado en reposo **SSE-S3** (`ServerSideEncryption: AES256`), permisos vía **IAM Role** en la EC2 (sin llaves en `.env`) y lectura controlada mediante **URLs prefirmadas** con expiración de 300s (`AWS_QUERYSTRING_AUTH = True`).
- **Diferencia entre cifrado, control de acceso y versionado en S3:**  
  *Concepto:* Cifrado protege el archivo en disco; control de acceso (IAM/políticas/Block Public Access) decide quién puede acceder; versionado guarda historial ante borrado o sobrescritura.
- **CloudWatch: diferencia entre métricas, logs y alarmas:**  
  *Concepto:* Métricas = valores numéricos en el tiempo (`CPUUtilization`); Logs = texto de eventos; Alarmas = regla sobre una métrica que avisa (vía **SNS**) al cruzar un umbral.
- **RDS: diferencia entre respaldo automático, snapshot manual y cómo harías respaldos cada 7 horas:**  
  *Concepto:* El respaldo automático corre diario con *transaction logs* y permite recuperación puntual (PITR) dentro de la retención; el snapshot manual es bajo demanda y persiste aunque borres la instancia. RDS no permite respaldos automáticos nativos cada 7 horas, así que se implementaría con **EventBridge Scheduler (`rate(7 hours)`) + AWS Lambda** llamando a `rds:CreateDBSnapshot` (y notificación opcional vía SNS).

---

## 3. Si el Profe Pide un Cambio Rápido en Vivo (pág. 9)

Todo el backend vive en **5 archivos muy cortos** dentro de `backend/api/`:

| Si el profe pide... | Dónde se toca | Ejemplo exacto |
|---|---|---|
| **Agregar un campo nuevo** (ej. `marca` en `Activo`) | `models.py` + `serializers.py` | Agregar `marca = models.CharField(max_length=60, blank=True)` en `Activo`, agregar `"marca"` a `ActivoSerializer.Meta.fields` y correr `makemigrations` + `migrate`. |
| **Agregar un filtro o búsqueda en API** | `views.py` | En `ActivoViewSet`, agregar el campo a `filterset_fields` (filtro exacto `?estado=DISPONIBLE`) o a `search_fields` (`?search=bosch`). |
| **Agregar una validación en POST/PATCH** | `serializers.py` | Agregar `def validate_<campo>(self, value):` o una regla en `validate(self, attrs):` lanzando `serializers.ValidationError(...)`. |
| **Cambiar qué rol puede hacer algo** | `permissions.py` | En `PermisoPorRol.has_permission`, ajustar qué grupo puede ejecutar `POST`/`PATCH`/`DELETE`. |
| **Cambiar el orden o consulta de un listado** | `views.py` o `models.py` | Cambiar `ordering` en `Meta` del modelo o filtrar `queryset` en `get_queryset()` del ViewSet. |
