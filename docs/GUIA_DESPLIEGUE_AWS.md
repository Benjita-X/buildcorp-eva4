# Guía de Despliegue en AWS y Checklist de Evidencias (BuildCorp Eva 4)

Esta guía implementa exactamente la arquitectura obligatoria de la Evaluación N.º 4 en una cuenta personal de AWS:
**EC2 Frontend + EC2 Backend + RDS PostgreSQL + S3 + API Gateway (Rate Limit) + CloudWatch**.

> **Importante sobre costos:** Usa instancias `t3.micro` / `db.t3.micro` (o `db.t4g.micro`) y recuerda detener o eliminar los recursos después de recibir tu calificación.

---

## Orden recomendado de creación

1. **Security Groups** (`sg-buildcorp-backend`, `sg-buildcorp-rds`, `sg-buildcorp-frontend`)
2. **Amazon RDS PostgreSQL** (con **cifrado en reposo activado desde el inicio**)
3. **Amazon S3 + IAM Role** para EC2 Backend
4. **EC2 Backend** (Ubuntu 22.04, Nginx + Gunicorn + DRF)
5. **Amazon API Gateway (HTTP API)** con Rate Limit (`2 req/s`, burst `5`)
6. **EC2 Frontend** (Ubuntu 22.04, Nginx + build React apuntando a API Gateway)
7. **Amazon CloudWatch + SNS** (métricas + alarma `CPUUtilization`)
8. **SonarQube (SAST)** y **OWASP ZAP (DAST)**

---

## Paso 1: Security Groups (VPC por defecto)

1. **`sg-buildcorp-frontend`**:
   - Entrada: HTTP `80` desde `0.0.0.0/0`, SSH `22` desde **Mi IP**.
2. **`sg-buildcorp-backend`**:
   - Entrada: HTTP `80` desde `0.0.0.0/0` (para que API Gateway alcance el backend), SSH `22` desde **Mi IP**.
3. **`sg-buildcorp-rds`**:
   - Entrada: PostgreSQL TCP **`5432`** con origen **únicamente `sg-buildcorp-backend`** (nunca `0.0.0.0/0`).

---

## Paso 2: Amazon RDS PostgreSQL (Actividad 5 y 8)

> **CRÍTICO:** En RDS, el **cifrado en reposo NO se puede activar con un botón después de crear la instancia** (requeriría snapshot cifrado y restauración). Actívalo **desde el inicio**.

1. Ir a **RDS → Create database → Standard create → PostgreSQL** (Free tier si está disponible, `db.t3.micro` o `db.t4g.micro`).
2. **DB instance identifier:** `buildcorp-eva4-db`
3. **Master username:** `buildcorp_admin` + contraseña segura.
4. **Connectivity:**
   - **Public access:** `No` (separada e inaccesible desde Internet).
   - **VPC security group:** elegir `sg-buildcorp-rds`.
5. **Additional configuration:**
   - **Initial database name:** `buildcorp`
   - **Backup:** habilitar **Automated backups** (retención ej. `7 días`).
   - **Encryption:** marcar **Enable encryption** (AWS managed key `aws/rds`).
6. Una vez `Available`, copiar el **Endpoint** (ej. `buildcorp-eva4-db.xxxx.us-east-1.rds.amazonaws.com`).
7. En **Snapshots → Take snapshot**, crear un snapshot manual llamado `buildcorp-eva4-manual-01`.

**Capturas para evidencia:**
- [ ] Resumen de RDS mostrando `Engine: PostgreSQL`, `Publicly accessible: No`, `Encryption: Enabled`.
- [ ] Security Group de RDS mostrando puerto `5432` restringido a `sg-buildcorp-backend`.
- [ ] Pestaña **Maintenance & backups** con respaldos automáticos activos y el **Snapshot manual** completado.

---

## Paso 3: Amazon S3 + IAM Role (Actividad 6)

1. Ir a **S3 → Create bucket**:
   - Nombre único global (ej. `buildcorp-eva4-archivos-<tu-apellido>`).
   - **Object Ownership:** `ACLs disabled (recommended)` (`BucketOwnerEnforced`).
   - **Block Public Access settings:** dejar **todas las 4 casillas activadas (Block all public access)**.
   - **Default encryption:** `Server-side encryption with Amazon S3 managed keys (SSE-S3)` (o `SSE-KMS`).
   - *(Opcional)* **Bucket Versioning:** `Enable` para explicar la diferencia entre cifrado, control de acceso y versionado.
2. Ir a **IAM → Roles → Create role → AWS service → EC2**:
   - Adjuntar política personalizada con permisos mínimos sobre el bucket (o `s3:PutObject`, `s3:GetObject`, `s3:DeleteObject`, `s3:ListBucket` sobre `arn:aws:s3:::TU-BUCKET` y `arn:aws:s3:::TU-BUCKET/*`).
   - Nombrar el rol: `EC2-BuildCorp-S3-Role`.

**Capturas para evidencia:**
- [ ] Propiedades del bucket mostrando **SSE-S3/SSE-KMS** y **Block Public Access: On**.
- [ ] Permisos del **IAM Role** asignado a la EC2 Backend.

---

## Paso 4: EC2 Backend (Ubuntu 22.04 `t3.micro`)

1. Lanzar instancia `buildcorp-eva4-backend` con `sg-buildcorp-backend` e **IAM instance profile = `EC2-BuildCorp-S3-Role`** (y IMDSv2 `Required`).
2. Conectarse por SSH e instalar dependencias del sistema:
   ```bash
   sudo apt update && sudo apt upgrade -y
   sudo apt install -y python3-pip python3-venv nginx git
   ```
3. Clonar tu repositorio y configurar `backend/.env`:
   ```bash
   git clone <URL_TU_REPO> ~/buildcorp-eva4
   cd ~/buildcorp-eva4/backend
   python3 -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   nano .env
   ```
   En `.env`:
   - `DJANGO_DEBUG=False`
   - `DJANGO_SECRET_KEY=<clave_larga_aleatoria>`
   - `DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,<IP_PUBLICA_BACKEND>,<ID_API_GW>.execute-api.<REGION>.amazonaws.com`
   - `CORS_ALLOWED_ORIGINS=http://<IP_PUBLICA_FRONTEND>`
   - `DB_ENGINE=postgres`, `DB_HOST=<ENDPOINT_RDS>`, `DB_NAME=buildcorp`, `DB_USER=buildcorp_admin`, `DB_PASSWORD=<CLAVE_RDS>`, `DB_SSLMODE=require`
   - `USE_S3=True`, `AWS_STORAGE_BUCKET_NAME=<TU_BUCKET>`, `AWS_S3_REGION_NAME=<TU_REGION>`
   - `DEMO_PASSWORD=<CLAVE_DEMO>`
4. Migrar y cargar datos en RDS + subir estáticos a S3:
   ```bash
   python manage.py migrate
   python manage.py seed_demo
   python manage.py collectstatic --noinput
   python ../scripts/verify_password_hash.py admin
   ```
5. Configurar Gunicorn y Nginx:
   ```bash
   sudo cp ~/buildcorp-eva4/deploy/backend/buildcorp-backend.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now buildcorp-backend
   sudo cp ~/buildcorp-eva4/deploy/backend/nginx-backend.conf /etc/nginx/sites-available/buildcorp-backend
   sudo ln -s /etc/nginx/sites-available/buildcorp-backend /etc/nginx/sites-enabled/
   sudo rm -f /etc/nginx/sites-enabled/default
   sudo nginx -t && sudo systemctl restart nginx
   ```
6. Probar desde navegador o terminal: `http://<IP_PUBLICA_BACKEND>/api/health/` debe responder `{"status":"ok","database":"postgresql","storage":"s3"}`.

---

## Paso 5: Amazon API Gateway — HTTP API + Rate Limit (Actividad 4)

1. Ir a **API Gateway → Create API → HTTP API → Build**.
2. **Integrations → Add integration → HTTP**:
   - **Method:** `ANY`
   - **URL endpoint:** `http://<IP_PUBLICA_BACKEND>/{proxy}`
   - **API name:** `buildcorp-eva4-api`
3. **Configure routes:**
   - Route: `ANY /{proxy+}` → Integration hacia EC2 Backend.
4. **CORS (en API Gateway o manejado por Django):** como Django ya responde los headers CORS (`django-cors-headers`), no dupliques cabeceras conflictivas; asegúrate de permitir `Authorization` y `Content-Type` si activas CORS en API Gateway.
5. **Throttling (Rate Limit):**
   - Ir a **Develop → Throttling** (o en el stage `$default` → **Edit throttling**).
   - **Rate limit:** `2` (solicitudes por segundo).
   - **Burst limit:** `5` (ráfaga).
6. Copiar la **Invoke URL** (ej. `https://abc123.execute-api.us-east-1.amazonaws.com`).
7. Probar el rate limit desde tu PC:
   ```powershell
   python scripts/test_rate_limit.py https://abc123.execute-api.us-east-1.amazonaws.com/api/health/ 15
   ```
   Debes ver respuestas `200` y varias respuestas **`429 THROTTLED`**.

**Capturas para evidencia:**
- [ ] Configuración de la ruta `ANY /{proxy+}` e integración hacia EC2 Backend.
- [ ] Pantalla de **Throttling** con `Rate = 2` y `Burst = 5`.
- [ ] Salida de `test_rate_limit.py` mostrando rechazos `HTTP 429`.

---

## Paso 6: EC2 Frontend (Ubuntu 22.04 `t3.micro`)

1. Lanzar instancia `buildcorp-eva4-frontend` con `sg-buildcorp-frontend`.
2. Instalar Nginx y Node 20/22 (o compilar `frontend/dist` en tu PC y subirlo por `scp`):
   ```bash
   sudo apt update && sudo apt install -y nginx git
   ```
   Compilando en local (más rápido en `t3.micro` para no quedar corto de RAM):
   ```powershell
   # En tu PC dentro de frontend/
   "VITE_API_URL=https://abc123.execute-api.us-east-1.amazonaws.com/api" | Out-File -Encoding ascii .env
   npm run build
   scp -i C:\AWS_KEYS\tu-llave.pem -r dist ubuntu@<IP_FRONTEND>:~/dist
   ```
   En la EC2 Frontend:
   ```bash
   sudo mkdir -p /var/www/buildcorp-frontend
   sudo cp -r ~/dist/* /var/www/buildcorp-frontend/
   sudo cp ~/nginx-frontend.conf /etc/nginx/sites-available/buildcorp-frontend
   # (o crear /etc/nginx/sites-available/buildcorp-frontend con deploy/frontend/nginx-frontend.conf)
   sudo ln -s /etc/nginx/sites-available/buildcorp-frontend /etc/nginx/sites-enabled/
   sudo rm -f /etc/nginx/sites-enabled/default
   sudo nginx -t && sudo systemctl restart nginx
   ```
3. Abrir `http://<IP_FRONTEND>/`, iniciar sesión con `admin`, crear un activo adjuntando un PDF/imagen y verificar:
   - El panel **Última respuesta API (HTTP + JSON)** muestra la URL de **API Gateway**.
   - El enlace **"Ver archivo (S3)"** abre una **URL prefirmada** (`X-Amz-Signature=...`).

---

## Paso 7: CloudWatch + SNS (Actividad 7)

1. Ir a **CloudWatch → Metrics → EC2 → Per-Instance Metrics** y abrir `CPUUtilization` de `buildcorp-eva4-backend`.
2. Ir a **Alarms → Create alarm → Select metric → EC2 → CPUUtilization**:
   - Estadística: `Average`, Period: `1 minute`.
   - Condición: `Greater than 70` (o `60`), Datapoints to alarm: `2 out of 3`, Missing data: `Treat missing data as good (notBreaching)`.
   - Notificación: crear tópico SNS `buildcorp-alertas` con tu correo y **confirmar el email** de suscripción.
   - Nombre de alarma: `buildcorp-backend-cpu-alta`.

---

## Paso 8: SAST (SonarQube) y DAST (OWASP ZAP) (Actividad 2)

Ejecutar desde la raíz del proyecto con Docker Desktop corriendo:
```powershell
# 1. Levantar SonarQube local
docker run -d --name sonarqube -p 9000:9000 sonarqube:community

# 2. Analizar backend y luego ejecutar ZAP sobre API Gateway / EC2 Frontend
.\scripts\run_sast_dast.ps1 -TargetUrl "https://abc123.execute-api.us-east-1.amazonaws.com/api/health/" -SonarToken "TU_TOKEN_SONAR"
```
Documentar al menos 1 hallazgo real de SonarQube y 1 alerta de OWASP ZAP en `docs/INFORME_TECNICO_EVA4.md`.
