# Revisión de EntregaLab

Revisión de lectura del 3 de diciembre de 2026. Alcance: `docs/requerimiento.md`, `docs/matriz.md` y las pruebas de `solicitudes/tests.py`, contrastadas con el código que esas pruebas citan.

No se ejecutó `manage.py test` ni el servidor. Los resultados «OK» de `docs/matriz.md` quedan como registro de una corrida anterior. Esta revisión no los vuelve a comprobar.

No se abrió `.env`, `db.sqlite3` ni archivos fuera del proyecto. No se muestra ningún valor de clave.

## Lo que ya no está vigente

Estos dos comportamientos del inicio ya no están en el código actual. No se reportan como defectos abiertos.

- El detalle ya no carga una solicitud por clave primaria sin mirar al propietario. `detalle` pasa por `obtener_propia`, que filtra `solicitudes_autorizadas`.
- Un GET a `cerrar` ya no cambia el estado. La vista resuelve la solicitud y, si el método no es POST, responde `HttpResponseNotAllowed` antes de llamar a `Solicitud.cerrar`.

## Hallazgos

### 1. Defecto confirmado — la prueba de CA-01 no afirma el destino que la matriz le atribuye

| Campo | Contenido |
|---|---|
| Severidad | Baja |
| Archivo y símbolo | `solicitudes/tests.py`, `PruebasIniciales.test_listado_exige_login`. La frase que excede la prueba está en `docs/matriz.md`, fila CA-01. |
| Criterio | CA-01 |

Evidencia. La prueba del listado solo compara el código de estado:

```python
self.assertEqual(self.client.get(reverse("listado")).status_code, 302)
```

No lee `respuesta.url`. La matriz dice que listado, detalle y cierre anónimos responden 302 hacia `/accounts/login/`. El destino sí está afirmado para el detalle y el cierre, en `PruebasContrato.test_anonimo_no_entra_a_detalle_ni_cierre` (`assertIn("/accounts/login/", ...)`). Para el listado, la matriz atribuye a la prueba una comprobación que esa prueba no hace.

`listado` tiene `@login_required` y `LOGIN_URL` es `"login"` en `config/settings.py`. El destino correcto es esperable al leer el código. Esta revisión no lo ejecutó, así que no queda probado el fallo del producto: queda probado el hueco de la evidencia citada.

Escenario. Un listado que responda 302 hacia cualquier otra ruta dejaría `test_listado_exige_login` en verde. La matriz podría seguir diciendo que el destino es el login.

Corrección mínima. Afirmar que `respuesta.url` contiene `/accounts/login/`, igual que en la prueba del detalle y del cierre. Ajustar la fila CA-01 de la matriz para que no atribuya al listado una comprobación que la prueba no hace, hasta que esa afirmación exista.

Prueba propuesta. Un cliente anónimo pide `reverse("listado")`. El código es 302 y `Location` contiene `/accounts/login/`.

Comprobación concreta. Leer `test_listado_exige_login` y la fila CA-01 de `docs/matriz.md` lado a lado: la prueba no menciona `/accounts/login/`; la matriz sí se lo atribuye.

### 2. Defecto confirmado — la prueba de CA-12 no mira si el árbol trae una clave

| Campo | Contenido |
|---|---|
| Severidad | Baja |
| Archivo y símbolo | `solicitudes/tests.py`, `PruebasContrato.test_clave_procede_del_entorno_y_no_esta_versionada`. La frase que excede la prueba está en `docs/matriz.md`, fila CA-12. |
| Criterio | CA-12 |

Evidencia. La prueba hace dos cosas: compara `settings.SECRET_KEY` con `os.environ["DJANGO_SECRET_KEY"]` y busca las cadenas `.env` y `*.sqlite3` dentro de `.gitignore`. No recorre el árbol ni abre `.env.example`.

Al leer el código, `config/settings.py` toma la clave solo con `os.environ.get("DJANGO_SECRET_KEY", "")` y no arranca si está vacía. `.env.example` contiene el marcador `REEMPLAZAR_EN_LA_TERMINAL`, no una clave generada. Esta revisión no abrió `.env`. No se observó una clave escrita en los archivos leídos, y tampoco se demostró que no exista un archivo local ignorado.

La matriz deja CA-12 en «Ninguno» y añade que `.env.example` solo tiene el marcador y que esta copia no tiene directorio `.git`. Ninguna de esas dos frases sale de la prueba.

Escenario. Un archivo de clave presente en la carpeta y excluido por `.gitignore` no hace fallar la prueba. La matriz puede seguir en «Ninguno» sin haber buscado esa clave.

Corrección mínima. La prueba debe fallar si aparece una asignación de clave distinta del marcador de `.env.example`, sin imprimir el valor. La matriz no debe presentar como resultado de esta prueba observaciones que la prueba no hace.

Prueba propuesta. Recorrer el proyecto, sin abrir `.env` ni `db.sqlite3`, y fallar si hay una clave distinta de `REEMPLAZAR_EN_LA_TERMINAL`.

Comprobación concreta. Leer el cuerpo de `test_clave_procede_del_entorno_y_no_esta_versionada`: las únicas lecturas de archivo son `.gitignore`. La fila CA-12 de la matriz habla además de `.env.example` y de la ausencia de `.git`.

### 3. Hipótesis — el POST de respuesta no entra en la prueba de CSRF

| Campo | Contenido |
|---|---|
| Severidad | Baja |
| Archivo y símbolo | `solicitudes/tests.py`, `PruebasContrato.test_post_sin_csrf_no_cierra`. Vista no cubierta: `solicitudes/views.py`, `responder`. |
| Criterio | CA-08 |

Evidencia. La prueba crea `Client(enforce_csrf_checks=True)` y publica solo en `cerrar`. Espera 403 y que el estado siga abierto. No hay un POST equivalente contra `responder`.

`CsrfViewMiddleware` está en `MIDDLEWARE`. En las vistas de la aplicación no hay `csrf_exempt`. Con el código leído, la hipótesis de un POST de respuesta exento no se sostiene. Lo que falta es la prueba, no una exención visible.

Esta revisión no ejecutó ese POST. El rechazo de `responder` sin token queda sin comprobar en esta pasada.

Escenario. Un cambio que exima solo a `responder` dejaría verde la prueba actual, que solo publica en `cerrar`.

Corrección mínima. Repetir el cliente con CSRF activo contra `reverse("responder", args=[pk])`, sin token.

Prueba propuesta. Usuario autenticado y dueño de la solicitud. POST sin token a `responder`. Resultado esperado: 403 y ninguna fila de bitácora con acción `respuesta`.

Comprobación concreta. En `test_post_sin_csrf_no_cierra` el único `cliente.post` usa `reverse("cerrar", ...)`. `responder` no aparece en esa prueba.

### 4. Mejora opcional — CA-06 no ejercita el GET de cierre sobre una solicitud ajena

| Campo | Contenido |
|---|---|
| Severidad | Baja |
| Archivo y símbolo | `solicitudes/views.py`, `cerrar`. Prueba parcial: `PruebasContrato.test_no_ve_ni_cierra_solicitud_ajena`. |
| Criterio | CA-06 y CA-07 |

Evidencia. La prueba cubre el GET del detalle ajeno y el POST del cierre ajeno: ambos responden 404, el estado sigue abierto y no hay fila de cierre. No pide `GET` de `cerrar` con la clave de otra persona.

En la vista, `obtener_propia` ocurre antes del control de método. Un GET ajeno sale por 404 y no llega a `Solicitud.cerrar`. El GET propio sí está cubierto: `test_get_no_cierra_y_post_es_idempotente` espera 405 y el estado abierto.

No es un defecto del producto. Es un caso del contrato que la prueba no nombra.

Escenario. Un cambio que resolviera la solicitud ajena antes de responder 404, y cerrara en GET, no lo vería esta prueba. El GET propio seguiría en 405.

Corrección mínima. Añadir el GET ajeno a `test_no_ve_ni_cierra_solicitud_ajena`.

Prueba propuesta. Ana pide por GET el cierre de la solicitud de Bruno. El código es 404. El estado y la cantidad de filas `cierre` no cambian.

Comprobación concreta. En `test_no_ve_ni_cierra_solicitud_ajena` las llamadas son `get` al detalle y `post` al cierre. No hay `get` a `reverse("cerrar", args=[self.ajena.pk])`. En `cerrar`, la línea de `obtener_propia` está antes del `if request.method != "POST"`.
