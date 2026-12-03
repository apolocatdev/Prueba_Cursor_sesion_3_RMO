# Plan de pruebas de EntregaLab

Laboratorio local con datos ficticios. La aplicación se prueba solo en `127.0.0.1`. Este plan no autoriza un despliegue.

## 1. Objetivo

Comprobar el contrato de `docs/requerimiento.md` (CA-01 a CA-12) y las funciones agregadas sobre esa base: casos distintos por solicitud, bitácora, cuenta de administrador y ubicación ficticia en el detalle.

El resultado esperado de cada criterio es el del contrato. Si la observación no coincide, se anota como fallo. No se reescribe el criterio para que coincida con el código.

## 2. Alcance

- Ingreso, salida y acceso anónimo.
- Listado propio de cada cuenta, incluida la administradora, paginación y filtros.
- Detalle, cierre, respuesta y bitácora.
- Escape de texto ingresado por una persona.
- Rechazo de un POST sin CSRF.
- Ubicación ficticia del detalle.
- Semilla repetible y ausencia de claves locales en el repositorio.

## 3. Fuera de alcance

- Servidor público, HTTPS, HSTS y cookies seguras de producción.
- Datos reales de personas o de obras.
- Rendimiento, carga y compatibilidad con navegadores distintos del usado en la sesión.
- La búsqueda por título descrita como ejercicio en el README: no forma parte de esta versión.

## 4. Entorno

- Python 3.10 o posterior, Django 5.2.20 y la base SQLite local.
- Variables de la terminal, sin imprimir su valor: `DJANGO_SECRET_KEY` no vacía y `DJANGO_DEBUG=1`.
- Servidor: `manage.py runserver 127.0.0.1:8000`.
- Navegador con la sesión iniciada y, para los casos de ancho, una ventana de al menos 800 px y otra menor de 760 px.
- Zona horaria de la aplicación: `America/Santiago`.

Preparación:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py sembrar_demo
.\.venv\Scripts\python.exe manage.py test -v 2
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

`manage.py test` usa una base temporal. No modifica las solicitudes de demostración.

## 5. Datos

| Usuario | Papel | Solicitudes de la semilla |
|---|---|---|
| ana | Persona usuaria | 12, lugares de Los Lagos |
| bruno | Persona usuaria | 12, lugares de Atacama |
| administrador | `is_staff` | Ninguna propia. Ve, responde y cierra solo las suyas |

La clave es la definida al ejecutar `sembrar_demo`. Este documento no la copia. Las tres cuentas usan la misma clave. Volver a sembrar no cambia las claves ya existentes.

Ejemplos estables para los pasos:

- Ana: «Sumidero tapado en el paso bajo nivel de Castro» y «Luminarias apagadas en la costanera de Quellón».
- Bruno: «Bacheo en avenida Copayapu, Copiapó».

Las fechas se leen del listado en el momento de la prueba. La semilla las calcula respecto del día local, así que no se fijan en este plan.

## 6. Inicio y cierre de la corrida

Se empieza cuando migraciones y semilla terminaron, el servidor responde en `http://127.0.0.1:8000/accounts/login/` y `manage.py test` pudo ejecutarse.

Se cierra cuando todos los casos tienen resultado Observado, Evidencia y Estado (`pasa`, `falla` o `bloqueado`). Un fallo no se cierra cambiando el caso.

## 7. Pruebas ya automatizadas

`solicitudes/tests.py` tiene 15 pruebas: las cuatro iniciales y las de `PruebasContrato`, que recorren CA-01 a CA-12. El recorrido manual de este plan sigue haciendo falta para la bitácora visible, el mapa y la semilla.

| Prueba | Qué afirma | Criterio |
|---|---|---|
| `test_listado_exige_login` | El listado anónimo responde 302 | CA-01 |
| `test_anonimo_no_entra_a_detalle_ni_cierre` | Detalle y cierre anónimos redirigen al login | CA-01 |
| `test_listado_solo_propias` | Ana ve «Propia» y no ve «Ajena» | CA-02 |
| `test_paginacion_de_diez_conserva_filtros` | Hay 10 filas por página y un solo `page` | CA-02, CA-11 |
| `test_fecha_normalizada` | Una fecha válida queda como fecha | CA-03 |
| `test_filtros_vacios_siguen_siendo_validos` | Sin filtros se ven las solicitudes propias | CA-03 |
| `test_rango_invertido` | El formulario rechaza desde > hasta | CA-04 |
| `test_fechas_inclusivas_y_combinadas` | Los límites entran y el estado se combina con AND | CA-04 |
| `test_filtro_invalido_no_muestra_resultados` | Un filtro inválido muestra el error y ninguna fila | CA-05 |
| `test_no_ve_ni_cierra_solicitud_ajena` | Ver o cerrar lo ajeno responde 404 | CA-06 |
| `test_staff_tambien_queda_en_sus_solicitudes` | La cuenta administradora tampoco entra a lo ajeno | CA-02, CA-06 |
| `test_get_no_cierra_y_post_es_idempotente` | GET responde 405; el segundo POST no agrega otro cierre | CA-07, CA-09 |
| `test_post_sin_csrf_no_cierra` | Un POST sin token responde 403 | CA-08 |
| `test_descripcion_se_muestra_escapada` | El HTML de la descripción se muestra como texto | CA-10 |
| `test_clave_procede_del_entorno_y_no_esta_versionada` | La clave sale del entorno y `.gitignore` excluye secretos locales | CA-12 |

## 8. Casos

En cada caso: precondición, pasos, resultado esperado y criterio. La evidencia es la URL, el código HTTP o una captura del resultado visible.

### Acceso

**PP-01. Anónimo no entra a las pantallas protegidas.** CA-01.

Sin sesión, abrir estas rutas (sustituir `pk` por una solicitud existente):

- `/`
- `/solicitudes/<pk>/`
- `/solicitudes/<pk>/cerrar/`
- `/solicitudes/<pk>/responder/`

Esperado: redirección a `/accounts/login/` y ninguna de esas acciones cambia datos.

**PP-02. Clave incorrecta.**

En el login, usuario `ana` y una clave distinta de la de demostración.

Esperado: sigue en el login y no aparece el listado.

**PP-03. Ingreso y salida.**

Ingresar con `ana` y la clave de demostración. Pulsar **Salir**. Volver a abrir `/`.

Esperado: el ingreso muestra «Mis solicitudes». Después de salir, `/` vuelve a pedir autenticación.

### Listado y filtros

**PP-04. Cada persona ve solo lo suyo.** CA-02.

Con `ana`, buscar en el listado y en la página siguiente «Bacheo en avenida Copayapu, Copiapó». Repetir el listado con `bruno` y buscar «Sumidero tapado en el paso bajo nivel de Castro».

Esperado: ninguna de las dos ve el título de la otra. El título de la página para estas cuentas es «Mis solicitudes».

**PP-05. Paginación de 10.** CA-02.

Con `ana`, contar las filas de la primera página y abrir **Siguiente**.

Esperado: 10 filas en la primera, 2 en la segunda, texto «Página 1 de 2» y «Página 2 de 2». **Anterior** regresa a la primera sin perder filas ni duplicarlas.

**PP-06. La cuenta administradora también ve solo lo suyo.** CA-02, CA-06.

Ingresar con `administrador`.

Esperado: título «Mis solicitudes» y ninguna fila de ana ni de bruno. Abrir el detalle o el cierre de una solicitud de ellos responde 404.

**PP-07. Filtros vacíos.** CA-03.

Pulsar **Filtrar** con estado «Todos» y fechas vacías.

Esperado: el listado completo de esa cuenta, sin mensaje de error.

**PP-08. Estado, desde y hasta por separado.** CA-03, CA-04.

Anotar en el listado una fila abierta y una cerrada, con sus fechas.

- Filtrar solo «Abierta»: aparecen abiertas y no aparece una cerrada conocida.
- Filtrar solo «Cerrada»: el recíproco.
- **Desde** igual a la fecha de una fila: esa fila aparece y una fila de un día anterior no.
- **Hasta** igual a la fecha de una fila: esa fila aparece y una fila de un día posterior no.

Esperado: los límites son inclusivos.

**PP-09. Filtros combinados.** CA-04.

Elegir el estado y el rango de un solo día de una fila conocida.

Esperado: se aplican a la vez. Una fila del mismo día con el otro estado no aparece.

**PP-10. Rango invertido.** CA-05.

**Desde** posterior a **Hasta**. Pulsar **Filtrar**.

Esperado: se ve el error «Desde no puede ser posterior a hasta.» y el aviso «Corrige los filtros para consultar resultados.». No hay filas de solicitudes.

**PP-11. Fecha con formato inválido.** CA-03, CA-05.

Forzar en la URL `?desde=03-12-2026` (el formulario solo acepta `aaaa-mm-dd`).

Esperado: error de fecha y ninguna fila. No hay error 500.

**PP-12. Limpiar.**

Aplicar un filtro que reduzca el listado y pulsar **Limpiar**.

Esperado: la URL queda sin `estado`, `desde`, `hasta` ni `page`, y vuelve el listado completo de la cuenta.

**PP-13. La paginación conserva los filtros.** CA-11.

Con `ana`, filtrar estado «Abierta» de forma que exista página 2 (si el filtro deja 10 o menos, ampliar el rango hasta que haya **Siguiente**). Abrir **Siguiente** y mirar la URL.

Esperado: la URL incluye `estado=abierta` y un solo `page=2`. No aparece `page` repetido. **Anterior** conserva `estado=abierta` y usa `page=1`.

**PP-14. Orden.**

En un listado sin filtros, comparar las fechas de arriba hacia abajo.

Esperado: fecha descendente. En la misma fecha, la de mayor identificador queda primero.

### Detalle, cierre y CSRF

**PP-15. Detalle propio.**

Con `ana`, abrir una solicitud propia.

Esperado: título, estado, descripción, enlace «Volver al listado» y sección Bitácora. No aparece el formulario Responder.

**PP-16. No ver una solicitud ajena.** CA-06.

Anotar el `pk` de una solicitud de bruno. Ingresar como `ana` y abrir `/solicitudes/<pk>/`.

Esperado: 404. No se muestra título, descripción, bitácora ni ubicación.

**PP-17. No cerrar una solicitud ajena.** CA-06.

Con la sesión de `ana`, enviar POST con CSRF a `/solicitudes/<pk-de-bruno>/cerrar/`.

Esperado: 404. El estado de la solicitud de bruno no cambia y no se agrega un cierre.

**PP-18. GET no cierra.** CA-07.

Elegir una solicitud propia abierta. Anotar estado y cantidad de filas «Cierre» en su bitácora. Abrir con GET `/solicitudes/<pk>/cerrar/`.

Esperado: respuesta 405. El estado sigue «Abierta» y la bitácora no gana un cierre.

**PP-19. POST cierra una vez.** CA-09.

En una solicitud propia abierta, pulsar **Cerrar solicitud**.

Esperado: redirección al detalle, estado «Cerrada», desaparece el botón para la persona dueña y la bitácora suma una fila «Cierre» con su usuario y el texto «Se cerró la solicitud.».

**PP-20. Repetir el cierre.** CA-09.

Enviar otra vez POST con CSRF a la ruta de cierre de esa solicitud ya cerrada.

Esperado: sigue «Cerrada» y sigue habiendo una sola fila «Cierre».

**PP-21. POST sin CSRF.** CA-08.

Repetir, con la sesión iniciada, un POST de cierre y un POST de respuesta sin el token. Se puede hacer desde las herramientas del navegador, quitando el campo `csrfmiddlewaretoken`.

Esperado: 403 en ambos. No cambian estado ni bitácora.

### Texto escapado

**PP-22. La respuesta no se interpreta como HTML.** CA-10.

En una solicitud cuyo dueño sea `administrador`, responder con el texto `<script>alert("entrega")</script> <b>negrita</b>`. Volver a abrir ese detalle.

Esperado: el texto se lee tal cual en la bitácora. No hay alerta y «negrita» no se ve en negrita. El código fuente de la página muestra el texto escapado.

**PP-23. La descripción no se interpreta como HTML.** CA-10.

En una base de prueba, no en un pantallazo que se vaya a conservar como dato de obra, crear una solicitud cuya descripción sea `<img src=x onerror=alert(1)>`. Abrir su detalle.

Esperado: se ve el texto y no se dispara el alerta. `manage.py test` no sirve para este paso porque no crea esa descripción; hace falta una comprobación de vista o de plantilla.

### Bitácora y administrador

**PP-24. Registro inicial.**

Abrir una solicitud sembrada que nadie haya respondido ni cerrado después de la semilla.

Esperado: una fila «Registro», usuario «Sistema», hora 09:00 del día de la solicitud. Si nació cerrada, el detalle dice «Se registró la solicitud en estado cerrada.» Si nació abierta, dice «Se registró la solicitud.»

**PP-25. Respuesta solo sobre una solicitud propia.**

Con `administrador`, abrir una solicitud de ana.

Esperado: 404 y ninguna fila «Respuesta». En una solicitud de prueba cuyo dueño sea `administrador`, el formulario sí aparece: al responder, la bitácora suma «Respuesta» con su usuario. `ana` no ve el formulario en las suyas.

**PP-26. Respuesta vacía.**

Enviar el formulario con el texto vacío o solo espacios.

Esperado: el detalle se vuelve a mostrar con el error del campo. No se agrega una fila «Respuesta».

**PP-27. Quién puede responder.**

- Con `ana`, enviar POST `/solicitudes/<pk>/responder/` con CSRF y un texto.
- Con `administrador`, abrir GET `/solicitudes/<pk-de-ana>/responder/`.

Esperado: los dos reciben 404 y no se crea bitácora. Un GET sobre una solicitud propia de la cuenta administradora recibe 405.

**PP-28. La cuenta administradora no cierra lo ajeno.** CA-06.

Elegir una solicitud abierta de bruno y enviar su cierre con `administrador`.

Esperado: 404. El estado sigue «Abierta» y no aparece una fila «Cierre».

**PP-29. Solicitud ya cerrada.**

Abrir como dueña una solicitud cerrada. Con `administrador`, abrir esa misma URL.

Esperado: la dueña no ve **Cerrar solicitud** ni **Responder**. La cuenta administradora recibe 404.

### Ubicación

**PP-30. Cada detalle sembrado tiene su punto.**

Abrir el sumidero de Castro y las luminarias de Quellón, con una ventana de al menos 800 px de ancho.

Esperado: a la derecha del detalle, un panel «Ubicación» con el lugar, las coordenadas y un mapa. Castro muestra «Paso bajo nivel, Castro, Los Lagos». Quellón muestra «Costanera de Quellón, Los Lagos». Los números no coinciden entre las dos. El enlace «Abrir mapa» apunta a OpenStreetMap con esas coordenadas. El panel dice que el punto es ficticio.

**PP-31. Pantalla angosta.**

Reducir el ancho por debajo de 760 px en uno de esos detalles.

Esperado: el panel Ubicación queda debajo de la ficha, con el mismo lugar y las mismas coordenadas.

**PP-32. Solicitud sin coordenadas.**

Crear en una base de prueba una solicitud sin lugar ni coordenadas y abrir su detalle.

Esperado: el panel muestra «Sin ubicación registrada.» y no muestra mapa.

### Semilla y configuración

**PP-33. Sembrar de nuevo conserva la historia.**

Anotar el estado, la cantidad de filas de bitácora y el lugar de una solicitud ya cerrada y respondida. Ejecutar otra vez `sembrar_demo` con una clave válida. No hace falta que sea la clave actual: las cuentas existentes no la cambian.

Esperado: siguen las tres cuentas, las 24 solicitudes, el estado anotado, las respuestas, el cierre y el lugar. No aparece un segundo «Registro». Ingresar con la clave anterior sigue funcionando.

**PP-34. La clave de Django no está en el repositorio.** CA-12.

Revisar el árbol del proyecto, sin abrir ni imprimir `.env` ni el valor de la variable.

Esperado: `config/settings.py` obtiene `DJANGO_SECRET_KEY` del entorno y no arranca si falta. El repositorio no contiene `.env`, `db.sqlite3` ni una clave real. `.env.example` solo tiene un marcador.

## 9. Registro

Anotar cada caso en una tabla con estas columnas:

| Caso | Criterio | Resultado esperado | Resultado observado | Evidencia | Estado |
|---|---|---|---|---|---|

El comando y el resumen de `manage.py test` se copian junto a esa tabla. No se copia un resultado de otra carpeta o de otra corrida.

## 10. Resultado vigente del contrato

El detalle solo abre una solicitud de la persona autenticada. El cierre solo acepta POST y, si la solicitud ya está cerrada, no vuelve a grabar estado ni bitácora. Esas reglas valen también para `administrador`. PP-16 y PP-18 describen el comportamiento que debe observarse.
