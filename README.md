# BuildCorp · Evaluación N.º 4 (Programación Backend)

Aplicación web distribuida basada en **Django REST Framework + JWT + React (Vite + Tailwind)**, diseñada para cumplir los requisitos de arquitectura, integración, seguridad, análisis SAST/DAST, monitoreo y respaldos en AWS.

## 1. Arquitectura obligatoria

- **EC2 Frontend:** Nginx sirviendo la aplicación React (`frontend/dist`), consumiendo la API mediante HTTPS/HTTP y JSON con JWT (`Authorization: Bearer <token>`).
- **API Gateway (HTTP API):** punto de entrada público hacia la API con **rate limit (throttling)** configurable (ej. `2 req/s`, ráfaga `5`).
- **EC2 Backend:** Nginx + Gunicorn + Django REST Framework + SimpleJWT + Argon2id.
- **Amazon RDS (PostgreSQL):** base de datos relacional aislada en subred/Security Group restringido al puerto `5432`, cifrada en reposo y conexión TLS (`sslmode=require`), con respaldos automáticos y snapshot manual.
- **Amazon S3:** almacenamiento de archivos estáticos y fichas técnicas de activos (`FileField`), con **Block Public Access** activado, cifrado **SSE-S3**, IAM Role en EC2 y acceso controlado mediante **URLs prefirmadas**.
- **Amazon CloudWatch + SNS:** métricas de EC2 (`CPUUtilization`) y alarma configurada.
- **SonarQube (SAST) & OWASP ZAP (DAST):** análisis estático de código y análisis dinámico sobre la aplicación desplegada.

## 2. Entidades del dominio (5 modelos relacionados)

1. `Categoria` (catálogo de herramientas/maquinaria)
2. `Bodega` (bodegas por ciudad/obra)
3. `Contratista` (empresas subcontratistas con RUT validado y estado `bloqueado`)
4. `Activo` (FK a `Categoria` y `Bodega`, estado, tarifa diaria, ficha técnica en S3)
5. `Prestamo` (FK a `Activo`, `Contratista` y `User`, fechas, tarifa congelada y control de disponibilidad)

## 3. Endpoints principales

| Endpoint | Descripción | Autenticación / Permiso |
|---|---|---|
| `GET /api/health/` | Estado de la API, BD y storage | Público (`AllowAny`) |
| `POST /api/auth/token/` | Obtiene par `access` + `refresh` JWT | Público |
| `POST /api/auth/token/refresh/` | Renueva token `access` | Público (refresh token) |
| `GET /api/auth/me/` | Datos y rol del usuario autenticado | JWT requerido |
| `GET /api/docs/` | Documentación interactiva Swagger/OpenAPI | Público |
| `/api/categorias/` | CRUD completo (`GET/POST/PUT/PATCH/DELETE`) | JWT + Rol |
| `/api/bodegas/` | CRUD completo | JWT + Rol |
| `/api/contratistas/` | CRUD completo (valida RUT chileno) | JWT + Rol |
| `/api/activos/` | CRUD completo + `GET /api/activos/<id>/archivo-url/` | JWT + Rol |
| `/api/prestamos/` | CRUD completo (valida contratista activo y herramienta disponible) | JWT + Rol |

### Matriz de roles

- **Administrador:** `GET`, `POST`, `PUT`, `PATCH`, `DELETE`.
- **Operador:** `GET`, `POST`, `PUT`, `PATCH` (sin `DELETE`).
- **Consulta:** solo `GET` (lectura).

## 4. Ejecución local rápida

### Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# En local rápido puedes usar DB_ENGINE=sqlite y definir DEMO_PASSWORD en .env
python manage.py migrate
python manage.py seed_demo
python manage.py test -v 2
python manage.py runserver
```

### Frontend

```powershell
cd frontend
copy .env.example .env
npm install
npm run dev
```

## 5. Documentación y entregables en `docs/`

- [`docs/INFORME_TECNICO_EVA4.md`](docs/INFORME_TECNICO_EVA4.md) — Informe técnico completo (arquitectura, SAST/DAST, criptografía, API Gateway, RDS, S3, CloudWatch y respaldos).
- [`docs/GUIA_DESPLIEGUE_AWS.md`](docs/GUIA_DESPLIEGUE_AWS.md) — Paso a paso de despliegue y checklist de capturas en AWS.
- [`docs/USO_IA_SEGURIDAD.md`](docs/USO_IA_SEGURIDAD.md) — Recomendaciones de seguridad generadas con IA, contraste oficial y justificación.
- [`docs/ESTUDIO_DEFENSA_ORAL.md`](docs/ESTUDIO_DEFENSA_ORAL.md) — Guion de 5 minutos, banco de preguntas (Bloques A–D) y guía de cambios en vivo.
