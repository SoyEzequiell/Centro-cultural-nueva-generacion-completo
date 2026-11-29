# Inicio de sesión con Google

## Política (segura por defecto)

1. Google **no crea cuentas ni asigna roles**. Administración crea el usuario en `/gestion/usuarios/`
   con su correo y su rol.
2. Al pulsar "Entrar con Google", el sistema exige que Google confirme el correo (`email_verified`),
   que pertenezca al dominio permitido (si se configuró en `/gestion/accesos/`) y que exista **un**
   usuario activo con ese correo. La primera vez, la cuenta de Google queda vinculada a ese usuario.
3. Usuario desactivado = no entra, tampoco con Google.
4. Un usuario con sesión iniciada puede vincular o desvincular Google desde **Mi cuenta**.
   Administración puede quitar la vinculación desde Usuarios.
5. El interruptor "Permitir iniciar sesión con Google" en `/gestion/accesos/` lo apaga al instante.

La lógica está en `cuentas/google.py` (función pura con pruebas) y se aplica en
`cuentas/adapters.py → GoogleAdapter.pre_social_login`. El registro público de allauth está cerrado
y sus pantallas propias redirigen a las del sistema.

## Configurar Google Cloud Console

1. Entra en https://console.cloud.google.com/ y crea (o elige) un proyecto.
2. Ve a **Google Auth Platform** (antes "Pantalla de consentimiento OAuth"):
   - *Branding*: nombre de la app (p. ej. el del centro), correo de soporte y logo opcional.
   - *Audience*: **Interno** si todo el personal usa Google Workspace del centro; si no, **Externo**
     y publica la app (los permisos `openid`, `email` y `profile` no requieren verificación de Google).
   - *Data access*: añade los alcances `openid`, `.../auth/userinfo.email` y `.../auth/userinfo.profile`.
3. En **Clients → Create client**: tipo **Web application**.
   - *Authorized JavaScript origins*: `http://127.0.0.1:8000` (local) y `https://tu-dominio` (producción).
   - *Authorized redirect URIs* (debe coincidir exactamente, con la barra final):
     - `http://127.0.0.1:8000/cuentas/google/login/callback/`
     - `https://tu-dominio/cuentas/google/login/callback/`
   La URI exacta de tu servidor también aparece en `/gestion/accesos/`.
4. Copia el **Client ID** y el **Client secret** a las variables de entorno (o al archivo `.env`):
   ```
   GOOGLE_CLIENT_ID=xxxxxxxx.apps.googleusercontent.com
   GOOGLE_CLIENT_SECRET=GOCSPX-xxxxxxxx
   ```
5. Reinicia el servidor. El botón "Entrar con Google" aparece en el login cuando hay credenciales
   y el interruptor de `/gestion/accesos/` está activado.

Notas: si entras por `http://localhost:8000` en lugar de `127.0.0.1`, registra también esa variante.
En producción, el sitio debe servirse por HTTPS. El secreto nunca va en el código ni en el repositorio.
