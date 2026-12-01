# DreamWorks Streaming · API REST

Evaluación N° 4 · Programación Back End · Integrantes: Tomás Aránguiz y Luis Chiguay

## Enlaces para revisar

| Qué | Enlace |
|---|---|
| Sitio web | https://proyecto-dreamworks.onrender.com |
| **API REST (navegable)** | https://proyecto-dreamworks.onrender.com/api/ |
| Planes (JSON) | https://proyecto-dreamworks.onrender.com/api/planes/ |
| Películas (JSON) | https://proyecto-dreamworks.onrender.com/api/peliculas/ |
| Obtener token JWT | `POST` https://proyecto-dreamworks.onrender.com/api/token/ |
| Repositorio | https://github.com/LuisChiguay-IEI/Proyecto-Dreamworks |

La primera visita puede tardar unos 50 segundos: el plan gratis de Render apaga el servicio cuando nadie lo usa.

API REST hecha con **Django REST Framework** para la plataforma de streaming DreamWorks: catálogo de películas, reseñas y **suscripciones mensuales pagadas con Webpay Plus**.

| Requisito de la pauta | Cómo se cumple |
|---|---|
| Django REST Framework | ViewSets y routers en `/api/` (películas, reseñas, planes, suscripciones, pagos) |
| Simple JWT | `/api/token/`, `/api/token/refresh/` y `/api/token/verify/`; todas las rutas privadas usan `Authorization: Bearer <token>` |
| Django Guardian | Permisos **por objeto**: cada usuario ve y cancela solo *sus* suscripciones, ve solo *sus* pagos y edita o borra solo *sus* reseñas |
| Integración externa | **Webpay Plus (Transbank, Chile)**, ambiente de integración: se paga con tarjetas de prueba |
| Deploy | Render + PostgreSQL en Supabase (`build.sh`, `render.yaml`) · https://proyecto-dreamworks.onrender.com |

---

## 0. Cómo funciona el sitio (tipo Netflix)

- **Portada (`/`)**: quien entra sin sesión ve la portada con los planes y los botones *Iniciar sesión* y *Suscribirme*.
- **Cuenta sin suscripción**: al iniciar sesión se le envía a `/planes/` para pagar con Webpay.
- **Cuenta con suscripción vigente**: entra al sitio completo (catálogo, favoritos, historial y centro de ayuda).
- **Administradores y técnicos**: entran sin suscripción, porque son el equipo que atiende el centro de ayuda.
- Se eliminó el **modo invitado**.

El control se hace en `suscripciones/middleware.py`.

## 1. Ejecutar en local

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py asignar_permisos
.\.venv\Scripts\python.exe manage.py runserver
```

- Sitio web: http://127.0.0.1:8000/ (el menú tiene un nuevo enlace **Planes**)
- API navegable: http://127.0.0.1:8000/api/

Sin la variable `DATABASE_URL` se usa `db.sqlite3`. En Render se usa PostgreSQL.

## 2. Autenticación (Simple JWT)

1. Crear una cuenta: `POST /api/registro/`
2. Pedir los tokens: `POST /api/token/` con `{"usuario": "...", "password": "..."}`
   → responde con `access` (dura 60 min) y `refresh` (dura 1 día).
3. Enviar el token en cada petición privada:
   `Authorization: Bearer <access>`
4. Cuando expire: `POST /api/token/refresh/` con `{"refresh": "..."}`

## 3. Endpoints

Base: `http://127.0.0.1:8000` en local o **https://proyecto-dreamworks.onrender.com** en Render.

### Cuenta
| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/api/registro/` | — | Crea una cuenta de cliente |
| POST | `/api/token/` | — | Obtiene los tokens `access` y `refresh` |
| POST | `/api/token/refresh/` | — | Renueva el token `access` |
| POST | `/api/token/verify/` | — | Verifica si un token es válido |
| GET | `/api/perfil/` | JWT | Datos del usuario y su suscripción vigente |

### Películas
| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | `/api/peliculas/` | — | Lista paginada del catálogo |
| GET | `/api/peliculas/{id}/` | — | Detalle con reseñas visibles |
| GET | `/api/peliculas/{id}/ver/` | JWT | **Reproducir**: responde 200 si hay una suscripción vigente y **403** si no la hay |
| POST / PUT / PATCH / DELETE | `/api/peliculas/...` | JWT admin | Administración del catálogo |

### Reseñas
| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | `/api/resenas/` | — | Reseñas visibles |
| POST | `/api/resenas/` | JWT | Crea una reseña; el autor es el dueño del token |
| PUT / PATCH / DELETE | `/api/resenas/{id}/` | JWT | Solo el **autor** (permiso de Guardian `change_resena` o `delete_resena`) o un admin |

### Planes, suscripciones y pagos

Además de la API, el sitio tiene su propia página de pago (`/pagos/webpay/ir/<token>/`): muestra el resumen y la tarjeta de prueba, abre Webpay en otra pestaña y se actualiza sola al terminar el pago.

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | `/api/planes/` | — | Planes Mensual ($4.990), Trimestral ($13.490) y Anual ($47.900), con su ahorro |
| POST | `/api/suscripciones/` | JWT | `{"plan": 2}` crea la suscripción e **inicia el pago en Webpay** |
| GET | `/api/suscripciones/` | JWT | Mis suscripciones (filtradas por Guardian `view_suscripcion`) |
| GET | `/api/suscripciones/actual/` | JWT | Suscripción vigente (404 si no hay) |
| POST | `/api/suscripciones/{id}/cancelar/` | JWT | Cancela la renovación (Guardian `change_suscripcion`) |
| GET | `/api/pagos/` | JWT | Mis pagos (Guardian `view_pago`) |

Ejemplo de respuesta de `POST /api/suscripciones/`:

```json
{
  "suscripcion": {"id": 7, "estado": "pendiente", "plan": {"nombre": "Trimestral", "precio": 13490}},
  "pago": {"id": 7, "monto": 13490, "orden_compra": "DW3F9A...", "estado": "iniciado"},
  "webpay": {
    "token": "01ab...",
    "url": "https://webpay3gint.transbank.cl/webpayserver/initTransaction",
    "checkout_url": "http://127.0.0.1:8000/pagos/webpay/ir/01ab.../"
  }
}
```

Para pagar, se abre `checkout_url` en el navegador: es la página de pago de DreamWorks, con el resumen y la tarjeta de prueba. Desde ahí Webpay se abre en otra pestaña, y la página se actualiza sola consultando `GET /pagos/webpay/estado/<token>/`.

## 4. Flujo de pago con Webpay Plus

```
Cliente ──POST /api/suscripciones/──▶ Django ──POST /transactions──▶ Transbank
        ◀────── checkout_url ──────── Django ◀──── token + url ─────
Navegador ──▶ formulario de pago de Webpay (tarjeta de prueba)
Transbank ──▶ /pagos/webpay/retorno/?token_ws=...  ──PUT /transactions/{token}──▶ Transbank
Django: si response_code = 0 → pago "aprobado" y suscripción "activa" por los días del plan (30, 90 o 365)
```

Casos que se manejan al volver de Webpay: pago aprobado, pago rechazado, pago anulado por el usuario (`TBK_TOKEN`) y tiempo agotado (`TBK_ORDEN_COMPRA` sin token). Recargar la página de retorno no vuelve a confirmar el pago.

**Datos de prueba (Transbank, ambiente de integración):**
- VISA aprobada: `4051 8856 0044 6623`, CVV `123`, cualquier fecha futura
- MasterCard rechazada: `5186 0595 5959 0568`
- Autenticación del banco: RUT `11.111.111-1`, clave `123`

Las credenciales de integración (`597055555532` y su llave pública) ya vienen como valores por defecto. Para producción se cambian con las variables `WEBPAY_COMMERCE_CODE`, `WEBPAY_API_KEY` y `WEBPAY_BASE_URL`.

También se puede probar desde el sitio web: **Planes → Pagar con Webpay**.

## 5. Probar con Bruno

La carpeta `bruno/` tiene la colección con todas las peticiones. En Bruno: *Open Collection* → carpeta `bruno` → elegir el entorno **Local** o **Render**. Al ejecutar **Obtener token JWT**, el token se guarda solo en el entorno y lo usan las demás peticiones.

## 6. Deploy en Render

**Opción A (Blueprint):** Render → *New* → *Blueprint* → elegir el repositorio. `render.yaml` crea la base PostgreSQL y el servicio web.

**Opción B (manual, como en la PPT 4):**
1. Crear la base PostgreSQL. En este proyecto usamos **Supabase**: *Connect → Direct → Session pooler*, agregando `?sslmode=require` al final. También sirve un PostgreSQL de Render con su *Internal Database URL*.
2. Crear un **Web Service** desde el repositorio de GitHub:
   - Build Command: `bash build.sh`
   - Start Command: `gunicorn CallCenterGamer.wsgi:application`
3. Variables de entorno:
   - `DATABASE_URL` = la URL del paso 1 (sin corchetes ni espacios)
   - `DJANGO_SECRET_KEY` = una clave larga y aleatoria
   - `DJANGO_DEBUG` = `False`
   - (opcional) `DJANGO_SUPERUSER_USUARIO`, `DJANGO_SUPERUSER_CORREO` y `DJANGO_SUPERUSER_PASSWORD` para crear el administrador automáticamente

**Datos persistentes:** con `DATABASE_URL` configurada, los datos quedan en PostgreSQL y no se pierden entre deploys. En el primer deploy, `build.sh` ejecuta `importar_sqlite`, que copia a PostgreSQL las cuentas, películas, consultas y reseñas que ya existían en `db.sqlite3`. En los deploys siguientes no vuelve a importar, así que no pisa los datos nuevos.

`build.sh` instala las dependencias, ejecuta `collectstatic` y `migrate`, asigna los permisos de Guardian y crea el administrador si definieron esas variables.
