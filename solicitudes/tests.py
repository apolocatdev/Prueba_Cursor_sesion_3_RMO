import os
from datetime import date
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from .forms import FiltroSolicitudForm
from .models import Bitacora, Solicitud

class PruebasIniciales(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = get_user_model().objects.create_user(username="ana")
        cls.bruno = get_user_model().objects.create_user(username="bruno")
        cls.propia = Solicitud.objects.create(titulo="Propia", propietario=cls.ana)
        cls.ajena = Solicitud.objects.create(titulo="Ajena", propietario=cls.bruno)

    def test_listado_exige_login(self):
        self.assertEqual(self.client.get(reverse("listado")).status_code, 302)

    def test_listado_solo_propias(self):
        self.client.force_login(self.ana)
        respuesta = self.client.get(reverse("listado"))
        self.assertContains(respuesta, "Propia")
        self.assertNotContains(respuesta, "Ajena")

    def test_rango_invertido(self):
        form = FiltroSolicitudForm({"desde": "2026-12-02", "hasta": "2026-12-01"})
        self.assertFalse(form.is_valid())

    def test_fecha_normalizada(self):
        form = FiltroSolicitudForm({"desde": "2026-12-01"})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["desde"], date(2026, 12, 1))


class PruebasContrato(TestCase):
    @classmethod
    def setUpTestData(cls):
        usuario = get_user_model()
        cls.ana = usuario.objects.create_user(username="ana")
        cls.bruno = usuario.objects.create_user(username="bruno")
        cls.admin = usuario.objects.create_user(username="admin-contrato", is_staff=True)
        cls.propia = Solicitud.objects.create(
            titulo="Propia", descripcion="texto propio", propietario=cls.ana, fecha=date(2026, 6, 15),
        )
        cls.ajena = Solicitud.objects.create(
            titulo="Ajena", descripcion="texto ajeno", propietario=cls.bruno, fecha=date(2026, 6, 15),
        )

    def test_anonimo_no_entra_a_detalle_ni_cierre(self):
        detalle = self.client.get(reverse("detalle", args=[self.propia.pk]))
        cierre = self.client.get(reverse("cerrar", args=[self.propia.pk]))
        self.assertEqual(detalle.status_code, 302)
        self.assertEqual(cierre.status_code, 302)
        self.assertIn("/accounts/login/", detalle.url)
        self.assertIn("/accounts/login/", cierre.url)
        self.propia.refresh_from_db()
        self.assertEqual(self.propia.estado, Solicitud.Estado.ABIERTA)

    def test_filtros_vacios_siguen_siendo_validos(self):
        self.client.force_login(self.ana)
        respuesta = self.client.get(reverse("listado"))
        self.assertContains(respuesta, "Propia")

    def test_fechas_inclusivas_y_combinadas(self):
        Solicitud.objects.create(
            titulo="Antes", propietario=self.ana, fecha=date(2026, 6, 14), estado=Solicitud.Estado.ABIERTA,
        )
        Solicitud.objects.create(
            titulo="Inicio", propietario=self.ana, fecha=date(2026, 6, 15), estado=Solicitud.Estado.ABIERTA,
        )
        Solicitud.objects.create(
            titulo="Fin cerrado", propietario=self.ana, fecha=date(2026, 6, 16), estado=Solicitud.Estado.CERRADA,
        )
        Solicitud.objects.create(
            titulo="Despues", propietario=self.ana, fecha=date(2026, 6, 17), estado=Solicitud.Estado.ABIERTA,
        )
        self.client.force_login(self.ana)
        rango = {"desde": "2026-06-15", "hasta": "2026-06-16"}
        combinado = self.client.get(reverse("listado"), {**rango, "estado": "abierta"})
        self.assertContains(combinado, "Inicio")
        self.assertNotContains(combinado, "Antes")
        self.assertNotContains(combinado, "Fin cerrado")
        self.assertNotContains(combinado, "Despues")
        self.assertNotContains(combinado, "Ajena")
        inclusive = self.client.get(reverse("listado"), rango)
        self.assertContains(inclusive, "Inicio")
        self.assertContains(inclusive, "Fin cerrado")
        self.assertNotContains(inclusive, "Antes")
        self.assertNotContains(inclusive, "Despues")

    def test_filtro_invalido_no_muestra_resultados(self):
        self.client.force_login(self.ana)
        invertido = self.client.get(reverse("listado"), {"desde": "2026-06-16", "hasta": "2026-06-15"})
        self.assertContains(invertido, "Desde no puede ser posterior a hasta.")
        self.assertContains(invertido, "Corrige los filtros para consultar resultados.")
        self.assertNotContains(invertido, "Propia")
        self.assertNotContains(invertido, "Ajena")
        invalida = self.client.get(reverse("listado"), {"desde": "16-06-2026"})
        self.assertTrue(invalida.context["form"].errors)
        self.assertContains(invalida, "errorlist")
        self.assertNotContains(invalida, "Propia")

    def test_paginacion_de_diez_conserva_filtros(self):
        for numero in range(12):
            Solicitud.objects.create(
                titulo=f"Lote {numero:02d}",
                propietario=self.ana,
                fecha=date(2026, 1, 1),
                estado=Solicitud.Estado.ABIERTA,
            )
        self.client.force_login(self.ana)
        primera = self.client.get(reverse("listado"))
        self.assertEqual(len(primera.context["page_obj"]), 10)
        self.assertContains(primera, "Página 1 de 2")
        consulta = {"estado": "abierta", "desde": "2026-01-01", "hasta": "2026-01-01", "page": ["1", "2"]}
        pagina = self.client.get(reverse("listado"), consulta)
        self.assertEqual(pagina.context["page_obj"].number, 2)
        html = pagina.content.decode()
        self.assertEqual(html.count("page="), 1)
        self.assertIn("page=1", html)
        self.assertIn("estado=abierta", html)
        self.assertIn("desde=2026-01-01", html)
        self.assertIn("hasta=2026-01-01", html)
        self.assertNotIn("page=2", html)

    def test_no_ve_ni_cierra_solicitud_ajena(self):
        self.client.force_login(self.ana)
        self.assertEqual(self.client.get(reverse("detalle", args=[self.ajena.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("cerrar", args=[self.ajena.pk])).status_code, 404)
        self.ajena.refresh_from_db()
        self.assertEqual(self.ajena.estado, Solicitud.Estado.ABIERTA)
        self.assertFalse(Bitacora.objects.filter(solicitud=self.ajena, accion=Bitacora.Accion.CIERRE).exists())

    def test_staff_tambien_queda_en_sus_solicitudes(self):
        self.client.force_login(self.admin)
        listado = self.client.get(reverse("listado"))
        self.assertNotContains(listado, "Propia")
        self.assertNotContains(listado, "Ajena")
        self.assertEqual(self.client.get(reverse("detalle", args=[self.propia.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("cerrar", args=[self.propia.pk])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("responder", args=[self.propia.pk]), {"texto": "respuesta"}).status_code,
            404,
        )
        self.propia.refresh_from_db()
        self.assertEqual(self.propia.estado, Solicitud.Estado.ABIERTA)

    def test_get_no_cierra_y_post_es_idempotente(self):
        self.client.force_login(self.ana)
        consulta = self.client.get(reverse("cerrar", args=[self.propia.pk]))
        self.assertEqual(consulta.status_code, 405)
        self.propia.refresh_from_db()
        self.assertEqual(self.propia.estado, Solicitud.Estado.ABIERTA)
        self.assertFalse(Bitacora.objects.filter(solicitud=self.propia, accion=Bitacora.Accion.CIERRE).exists())
        primero = self.client.post(reverse("cerrar", args=[self.propia.pk]))
        self.assertRedirects(primero, reverse("detalle", args=[self.propia.pk]))
        self.propia.refresh_from_db()
        self.assertEqual(self.propia.estado, Solicitud.Estado.CERRADA)
        self.assertEqual(Bitacora.objects.filter(solicitud=self.propia, accion=Bitacora.Accion.CIERRE).count(), 1)
        self.client.post(reverse("cerrar", args=[self.propia.pk]))
        self.propia.refresh_from_db()
        self.assertEqual(self.propia.estado, Solicitud.Estado.CERRADA)
        self.assertEqual(Bitacora.objects.filter(solicitud=self.propia, accion=Bitacora.Accion.CIERRE).count(), 1)

    def test_post_sin_csrf_no_cierra(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.ana)
        respuesta = cliente.post(reverse("cerrar", args=[self.propia.pk]))
        self.assertEqual(respuesta.status_code, 403)
        self.propia.refresh_from_db()
        self.assertEqual(self.propia.estado, Solicitud.Estado.ABIERTA)

    def test_descripcion_se_muestra_escapada(self):
        self.propia.descripcion = '<script>alert("x")</script>'
        self.propia.save(update_fields=["descripcion"])
        self.client.force_login(self.ana)
        respuesta = self.client.get(reverse("detalle", args=[self.propia.pk]))
        self.assertContains(respuesta, "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;")
        self.assertNotContains(respuesta, '<script>alert("x")</script>')

    def test_clave_procede_del_entorno_y_no_esta_versionada(self):
        self.assertTrue(
            bool(os.environ.get("DJANGO_SECRET_KEY"))
            and settings.SECRET_KEY == os.environ["DJANGO_SECRET_KEY"],
            "SECRET_KEY no proviene del entorno",
        )
        ignorados = (settings.BASE_DIR / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".env", ignorados)
        self.assertIn("*.sqlite3", ignorados)
