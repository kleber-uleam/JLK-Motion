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
   `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 60`
   y sonda de salud en `/salud/`.

4. **Cargar las variables que no van en el repo.** En Render → Environment:

   | Variable | Valor |
   | --- | --- |
   | `DATABASE_URL` | la cadena del paso 2, con `?sslmode=require` |
   | `ALLOWED_HOSTS` | `<servicio>.onrender.com` |
   | `CSRF_TRUSTED_ORIGINS` | `https://<servicio>.onrender.com` |

   `SECRET_KEY` la genera el Blueprint (`generateValue: true`); `DEBUG` ya viene
   en `false` y `DB_DISABLE_SERVER_SIDE_CURSORS` en `false`.

5. **Crear el bucket de imágenes en Supabase.** En Supabase → Storage, creá un
   bucket llamado `media` y marcalo **público**: con bucket privado las fichas
   del catálogo devuelven 403. En Supabase → Storage → S3, copiá el endpoint, la
   región y generá un par de claves.

   En Render → Environment agregá:

   | Variable | Valor |
   | --- | --- |
   | `SUPABASE_S3_BUCKET` | `media` |
   | `SUPABASE_S3_ENDPOINT_URL` | `https://<project-ref>.storage.supabase.co/storage/v1/s3` |
   | `SUPABASE_S3_REGION` | la región del proyecto, por ejemplo `us-east-1` |
   | `SUPABASE_S3_ACCESS_KEY_ID` | la clave generada |
   | `SUPABASE_S3_SECRET_ACCESS_KEY` | el secreto generado |
   | `SUPABASE_S3_CUSTOM_DOMAIN` | `<project-ref>.supabase.co/storage/v1/object/public/media` |

   Las claves S3 dan acceso total a todos los buckets: van solo del lado del
   servidor y nunca al repositorio. Si falta una, el arranque falla con
   «Falta la variable de entorno …».

6. **Verificar el servicio.** Con el primer deploy terminado:
   - `GET /salud/` → `200 {"status": "ok"}` (no consulta la base).
   - `GET /` → 200 con la landing. Si la base está vacía, dice «Todavía no hay
     productos publicados.» y no falla.
   - `GET /catalogo/` y `GET /panel/` → responden en su ruta de siempre.

7. **La semilla la corre el build y, si hace falta, el arranque.** `build.sh`
   ejecuta `python manage.py seed --reset` salvo que `SEED_DEMO=false`. Al
   arrancar, `config/wsgi.py` ejecuta `seed --if-empty`: si el catálogo está
   vacío lo siembra y deja en el log de Render una línea `SEMILLA: ...`. El
   comando crea los 12 productos, las 48 variantes, el usuario `demo` y el
   usuario `admin` staff, así que no hace falta Shell ni `createsuperuser`.
   Cada deploy **vuelve la demo al estado inicial**: se borran los pedidos y las
   ediciones del panel. Es el compromiso aceptado para que el sitio nunca
   arranque vacío en el plan free.

## Limitaciones conocidas

- **Spin-down:** el plan free duerme el servicio a los 15 minutos sin tráfico y
  tarda cerca de un minuto en despertar. No es una falla. Conviene abrir la URL
  unos minutos antes de la demo.
- **Datos efímeros:** cada deploy reinicia la demo (`seed --reset` en el build).
  Si el build no alcanza la base, el arranque siembra solo cuando el catálogo
  está vacío, así que no borra datos de un servicio ya sembrado.
  Los pedidos y los cambios hechos desde el panel se pierden. Las cuentas de
  visitantes se conservan.
- **Supabase en pausa:** un proyecto free se pausa tras una semana sin uso y el
  build falla al migrar. Antes de desplegar, abrir el panel de Supabase para
  despertarlo.
- **Imágenes en Supabase Storage:** el `media/` local queda solo para desarrollo.
  La cuota de Storage y de egreso depende del plan de Supabase; si se agota, las
  imágenes nuevas fallan al subir y las viejas dejan de verse.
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
4. Opcional: `SEED_DEMO=false` desactiva la semilla. Si no está definida, la
   demo se siembra igual: en el build y, con el catálogo vacío, al arrancar.
5. Crear el bucket público `media` y cargar las seis variables `SUPABASE_S3_*`
   en Render (paso 5).
6. Si hay dominio propio: agregarlo en Render y a las dos variables del paso 4;
   recién entonces activar HSTS.
