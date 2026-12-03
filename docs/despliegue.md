# Despliegue — JLK Motion en Render con Supabase

Runbook del despliegue en producción. El build y el arranque ya están definidos en
`build.sh` y `render.yaml`; lo de abajo es lo que queda del lado de la cuenta.

## Antes de arrancar

- Repositorio en GitHub con esta rama.
- Cuenta en [Render](https://render.com) y cuenta en [Supabase](https://supabase.com).
- El proyecto corre local sin variables: si `DATABASE_URL` no está definida, usa
  SQLite y `DEBUG=true`.

## Pasos

1. **Crear el proyecto en Supabase.** Elegí una región cercana (por ejemplo
   `us-east-1`) y guardá la contraseña de la base.

2. **Copiar la cadena del *Session pooler*.** En Supabase → Connect, elegí
   *Session pooler* (puerto `5432`), con usuario `postgres.<project-ref>` y
   `?sslmode=require` al final. Si en cambio usás el *Transaction pooler*
   (puerto `6543`), poné `DB_DISABLE_SERVER_SIDE_CURSORS=true` y `conn_max_age=0`
   (ver el `TODO(usuario)` de `config/settings.py`).

3. **Conectar el repositorio en Render y aplicar el Blueprint.** Render lee
   `render.yaml`: servicio web `jlk-motion`, plan free, build `./build.sh`, start
   `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 60`
   y sonda de salud en `/salud/`.

4. **Cargar las variables que no van en el repo.** En Render → Environment:

   | Variable | Valor |
   | --- | --- |
   | `DATABASE_URL` | la cadena del paso 2, con `?sslmode=require` |
   | `ALLOWED_HOSTS` | `<servicio>.onrender.com` |
   | `CSRF_TRUSTED_ORIGINS` | `https://<servicio>.onrender.com` |

   `SECRET_KEY` la genera el Blueprint (`generateValue: true`); `DEBUG` ya viene
   en `false` y `DB_DISABLE_SERVER_SIDE_CURSORS` en `false`.

5. **Verificar el servicio.** Con el primer deploy terminado:
   - `GET /salud/` → `200 {"status": "ok"}` (no consulta la base).
   - `GET /` → 200 con la landing. Si la base está vacía, dice «Todavía no hay
     productos publicados.» y no falla.
   - `GET /catalogo/` y `GET /panel/` → responden en su ruta de siempre.

6. **Sembrar la base una sola vez**, desde Render → Shell:

   ```bash
   python manage.py createsuperuser
   python manage.py seed
   ```

   **Nunca `seed --reset` en producción**: borra catálogo, tallas y los pedidos
   de los usuarios demo. `build.sh` no lo corre y no debe agregarse.

## Limitaciones conocidas

- **Spin-down:** el plan free duerme el servicio a los 15 minutos sin tráfico y
  tarda cerca de un minuto en despertar. No es una falla.
- **Disco efímero:** las imágenes subidas a `media/` se pierden en cada redeploy.
- **Media sin servir:** con `DEBUG=false` Django no sirve `media/`; las fichas usan
  el placeholder y las imágenes ya subidas responden 404. La portada y el catálogo
  siguen respondiendo 200 (deuda documentada con `TODO(usuario)` en `settings.py`).
- **gunicorn no corre en Windows:** el `startCommand` se verifica en el primer
  deploy; en local la aproximación es `manage.py runserver` con `DEBUG=false`.

## Avisos de `check --deploy` que quedan abiertos

`manage.py check --deploy` con `DEBUG=false` termina sin errores y deja:

- `security.W004` — no hay HSTS (`SECURE_HSTS_SECONDS`). Se activa recién cuando
  el dominio propio esté verificado y `/salud/` responda 200 en producción.
- `security.W009` — el aviso de `SECRET_KEY` sólo aparece si se prueba con una
  clave corta como la del comando de verificación; la que genera Render es larga
  y aleatoria.

## Lo que queda del lado del usuario

1. Proyecto y cadena de Supabase (pasos 1 y 2).
2. `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` con el dominio real (paso 4).
3. Conectar el repo en Render y aplicar el Blueprint (paso 3).
4. `createsuperuser` y `seed` una vez en la Shell (paso 6).
5. Decidir el almacenamiento de imágenes (Supabase Storage o cualquier S3).
6. Si hay dominio propio: agregarlo en Render y a las dos variables del paso 4;
   recién entonces activar HSTS.
