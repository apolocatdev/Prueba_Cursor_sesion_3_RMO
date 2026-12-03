from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Bitacora, Solicitud


@receiver(post_save, sender=Solicitud)
def registrar_alta(sender, instance, created, **kwargs):
    if created:
        Bitacora.registrar_registro(instance)
