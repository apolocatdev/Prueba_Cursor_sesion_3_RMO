from datetime import datetime, time
from django.conf import settings
from django.db import models
from django.utils import timezone

class Solicitud(models.Model):
    class Estado(models.TextChoices):
        ABIERTA = "abierta", "Abierta"
        CERRADA = "cerrada", "Cerrada"

    titulo = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    propietario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    fecha = models.DateField(default=timezone.localdate)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.ABIERTA)
    lugar = models.CharField(max_length=140, blank=True)
    latitud = models.DecimalField(max_digits=8, decimal_places=5, null=True, blank=True)
    longitud = models.DecimalField(max_digits=8, decimal_places=5, null=True, blank=True)

    class Meta:
        ordering = ["-fecha", "-pk"]

    def __str__(self):
        return self.titulo

    def puede_cerrar(self, usuario):
        return self.estado == self.Estado.ABIERTA and self.propietario_id == usuario.pk

    def puede_responder(self, usuario):
        return usuario.is_staff and self.propietario_id == usuario.pk

    def cerrar(self, usuario):
        if not self.puede_cerrar(usuario):
            return False
        self.estado = self.Estado.CERRADA
        self.save(update_fields=["estado"])
        Bitacora.registrar_cierre(self, usuario)
        return True

    def coordenadas(self):
        if self.latitud is None or self.longitud is None:
            return None
        return float(self.latitud), float(self.longitud)

    def mapa_embebido(self):
        punto = self.coordenadas()
        if punto is None:
            return ""
        lat, lon = punto
        margen = 0.02
        return (
            "https://www.openstreetmap.org/export/embed.html"
            f"?bbox={lon - margen:.5f},{lat - margen:.5f},{lon + margen:.5f},{lat + margen:.5f}"
            f"&layer=mapnik&marker={lat:.5f},{lon:.5f}"
        )

    def enlace_mapa(self):
        punto = self.coordenadas()
        if punto is None:
            return ""
        lat, lon = punto
        return f"https://www.openstreetmap.org/?mlat={lat:.5f}&mlon={lon:.5f}#map=15/{lat:.5f}/{lon:.5f}"


class Bitacora(models.Model):
    class Accion(models.TextChoices):
        REGISTRO = "registro", "Registro"
        RESPUESTA = "respuesta", "Respuesta"
        CIERRE = "cierre", "Cierre"

    solicitud = models.ForeignKey(Solicitud, on_delete=models.CASCADE, related_name="bitacora")
    accion = models.CharField(max_length=20, choices=Accion.choices)
    detalle = models.TextField()
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    creada = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["creada", "pk"]

    def __str__(self):
        return f"{self.get_accion_display()} · {self.solicitud}"

    @classmethod
    def registrar_registro(cls, solicitud):
        if cls.objects.filter(solicitud=solicitud, accion=cls.Accion.REGISTRO).exists():
            return
        momento = timezone.make_aware(
            datetime.combine(solicitud.fecha, time(9, 0)),
            timezone.get_current_timezone(),
        )
        if solicitud.estado == Solicitud.Estado.CERRADA:
            detalle = "Se registró la solicitud en estado cerrada."
        else:
            detalle = "Se registró la solicitud."
        cls.objects.create(
            solicitud=solicitud,
            accion=cls.Accion.REGISTRO,
            detalle=detalle,
            creada=momento,
        )

    @classmethod
    def registrar_respuesta(cls, solicitud, usuario, texto):
        return cls.objects.create(
            solicitud=solicitud,
            accion=cls.Accion.RESPUESTA,
            detalle=texto,
            usuario=usuario,
        )

    @classmethod
    def registrar_cierre(cls, solicitud, usuario):
        if solicitud.bitacora.filter(accion=cls.Accion.CIERRE).exists():
            return
        cls.objects.create(
            solicitud=solicitud,
            accion=cls.Accion.CIERRE,
            detalle="Se cerró la solicitud.",
            usuario=usuario,
        )
