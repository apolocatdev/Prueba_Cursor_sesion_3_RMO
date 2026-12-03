# Plan de pruebas de regresión de EntregaLab

Laboratorio local con datos ficticios. Se ejecuta solo contra `127.0.0.1`. Complementa `docs/plan-de-pruebas.md`: allí están los pasos y el resultado esperado de cada PP. Aquí se define qué se vuelve a ejecutar después de un cambio y cuándo la regresión queda aprobada.

## 1. Objetivo

Después de un cambio, comprobar que lo ya aceptado sigue cumpliendo el contrato y que la bitácora, la cuenta administradora y la ubicación ficticia siguen comportándose como en su plan.

Una regresión aprobada no consiste en adaptar una prueba para que un fallo deje de verse.

## 2. Cuándo se ejecuta

Siempre que cambie alguno de estos puntos:

- `solicitudes/` (modelos, vistas, formularios, selectores, señales, semilla, plantillas de la app).
- `templates/`, `solicitudes/static/app.css` o las rutas de `config/urls.py`.
- `config/settings.py`, `requirements.txt` o las migraciones.
- Cualquier corrección declarada de CA-01 a CA-12.

No hace falta la pasada completa para un cambio de texto en el README. Sí hace falta el humo si ese texto describe pasos que una persona va a ejecutar.

## 3. Niveles

| Nivel | Duración orientativa | Cuándo |
|---|---|---|
| Automático | Un minuto | Todo cambio de código o de migración |
| Humo | Un recorrido corto en el navegador | Todo cambio que se vaya a mostrar o entregar |
| Completo | Todos los PP del plan de pruebas | Cambio de autorización, cierre, filtros, bitácora, semilla o antes de dar por cerrada una corrección |

El automático va primero. Si falla, no se interpreta el humo como aprobación.

## 4. Regresión automática

En una terminal con `DJANGO_SECRET_KEY` y `DJANGO_DEBUG=1`, sin imprimir la clave:

```powershell
.\.venv\Scripts\python.exe manage.py test -v 2
```

Condición: 15 pruebas en `PruebasIniciales` y `PruebasContrato`, todas en OK, sin modificar el archivo para ocultar un fallo.

| Prueba que debe seguir pasando | Protege |
|---|---|
| `test_listado_exige_login` | El listado anónimo no responde 200 |
| `test_listado_solo_propias` | Ana no ve en su listado una solicitud de Bruno |
| `test_rango_invertido` | El formulario rechaza desde > hasta |
| `test_fecha_normalizada` | Una fecha `aaaa-mm-dd` se conserva como fecha |

`PruebasContrato` cubre además detalle, cierre, CSRF, paginación, escape, la cuenta administradora y la clave de entorno. El mapa y la bitácora visible siguen en el humo manual. Un OK automático deja pendiente el nivel de la sección 3 cuando el cambio toca pantallas.

`manage.py test` no debe borrar ni reescribir `db.sqlite3` de demostración: corre sobre una base temporal.

## 5. Humo manual

Datos: semilla ya cargada, servidor en `127.0.0.1:8000`, clave de demostración. Recorrer en este orden. El detalle de cada PP está en el plan de pruebas.

| Id | Caso del plan | Qué no puede romperse |
|---|---|---|
| RG-01 | PP-01 y PP-03 | Sin sesión, `/` redirige al login. Con `ana`, entra y **Salir** vuelve a exigirlo |
| RG-02 | PP-04 y PP-06 | `ana` no ve un título de bruno. `administrador` tampoco ve títulos de ana ni de bruno |
| RG-03 | PP-10 | Desde posterior a hasta muestra el error y ninguna fila |
| RG-04 | PP-15 y PP-30 | El detalle propio muestra bitácora y, a la derecha en una ventana de al menos 800 px, lugar, coordenadas y mapa |
| RG-05 | PP-18 y PP-19 | Un GET al cierre propio responde 405 y deja la solicitud abierta. Un POST la cierra una sola vez |

Si el cambio no toca cierre ni respuesta, RG-05 puede limitarse a abrir una solicitud que ya tenga esas filas y comprobar que siguen ahí, sin crear otra.

## 6. Regresión completa

Ejecutar PP-01 a PP-34. Agrupadas por lo que suelen romper los cambios:

**Autorización y métodos.** PP-01, PP-04, PP-06, PP-16, PP-17, PP-18, PP-21, PP-27.

**Listado.** PP-05, PP-07, PP-08, PP-09, PP-11, PP-12, PP-13, PP-14.

**Cierre e historial.** PP-19, PP-20, PP-24, PP-28, PP-29, PP-33.

**Texto y configuración.** PP-22, PP-23, PP-34.

**Ubicación.** PP-30, PP-31, PP-32.

PP-02 y PP-26 se incluyen cuando el cambio toca el login o el formulario de respuesta.

## 7. Trazabilidad

| Criterio o función | Debe seguir comprobándose con | Suite automática |
|---|---|---|
| CA-01 | PP-01 | `test_listado_exige_login`, `test_anonimo_no_entra_a_detalle_ni_cierre` |
| CA-02 | PP-04, PP-05, PP-06 | `test_listado_solo_propias`, `test_paginacion_de_diez_conserva_filtros`, `test_staff_tambien_queda_en_sus_solicitudes` |
| CA-03 | PP-07, PP-08, PP-11 | `test_fecha_normalizada`, `test_filtros_vacios_siguen_siendo_validos` |
| CA-04 | PP-08, PP-09, PP-10 | `test_fechas_inclusivas_y_combinadas`, `test_rango_invertido` |
| CA-05 | PP-10, PP-11 | `test_filtro_invalido_no_muestra_resultados` |
| CA-06 | PP-16, PP-17, PP-06 | `test_no_ve_ni_cierra_solicitud_ajena`, `test_staff_tambien_queda_en_sus_solicitudes` |
| CA-07 | PP-18 | `test_get_no_cierra_y_post_es_idempotente` |
| CA-08 | PP-21 | `test_post_sin_csrf_no_cierra` |
| CA-09 | PP-19, PP-20 | `test_get_no_cierra_y_post_es_idempotente` |
| CA-10 | PP-22, PP-23 | `test_descripcion_se_muestra_escapada` |
| CA-11 | PP-13 | `test_paginacion_de_diez_conserva_filtros` |
| CA-12 | PP-34 | `test_clave_procede_del_entorno_y_no_esta_versionada` |
| Bitácora de cierre | PP-19, PP-20 | El POST de `test_get_no_cierra_y_post_es_idempotente` |
| Ubicación ficticia | PP-30, PP-31, PP-32 | No; queda en el humo manual |

## 8. Aprobación

La regresión queda aprobada si:

1. `manage.py test -v 2` termina con las 15 pruebas en OK.
2. El nivel elegido en la sección 3 se ejecutó y sus casos pasan según el plan de pruebas.
3. Ningún caso que ya pasaba contra el contrato pasa a fallar.
4. Las funciones de bitácora, administrador y ubicación incluidas en el nivel elegido siguen con el resultado de su PP.

Queda rechazada si una prueba se editó para no ver el fallo, si solo se ejecutó la suite automática y el cambio toca pantallas o permisos, o si el resultado se copió de otra corrida.

## 9. Comportamiento protegido

Ver o cerrar una solicitud de otra persona responde 404, también con la cuenta administradora. Un GET al cierre responde 405 y no cambia el estado. Un segundo POST no agrega otro «Cierre».

Eso queda protegido por `test_no_ve_ni_cierra_solicitud_ajena`, `test_staff_tambien_queda_en_sus_solicitudes` y `test_get_no_cierra_y_post_es_idempotente`. Una regresión no puede volver a mostrar lo ajeno ni a cerrar por GET. No se editan esas pruebas para que un fallo deje de verse.
