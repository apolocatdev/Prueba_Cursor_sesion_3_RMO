from datetime import timedelta
from decimal import Decimal
from getpass import getpass
from typing import NamedTuple
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from solicitudes.models import Bitacora, Solicitud

ABIERTA = Solicitud.Estado.ABIERTA
CERRADA = Solicitud.Estado.CERRADA


class Caso(NamedTuple):
    dias: int
    estado: str
    titulo: str
    descripcion: str
    lugar: str
    latitud: Decimal
    longitud: Decimal


def caso(dias, estado, titulo, descripcion, lugar, latitud, longitud):
    return Caso(dias, estado, titulo, descripcion, lugar, latitud, longitud)


CASOS = {
    "ana": [
        caso(2, ABIERTA, "Baches en calle Los Aromos, Castro",
         "La calzada tiene baches entre los números 120 y 280. El agua se acumula "
         "y los vehículos esquivan el eje. Los vecinos piden reponer la carpeta antes del invierno.",
         "Calle Los Aromos 210, Castro, Los Lagos", Decimal("-42.48050"), Decimal("-73.76280")),
        caso(6, ABIERTA, "Baranda suelta en la pasarela del río Chepu",
         "La baranda oriente se mueve cuando alguien se apoya. La usan estudiantes "
         "del internado. Se pide inspección de los anclajes y reparación.",
         "Pasarela del río Chepu, Chonchi, Los Lagos", Decimal("-42.04820"), Decimal("-74.02460")),
        caso(1, ABIERTA, "Solera colapsada frente a la posta de Dalcahue",
         "Faltan 14 metros de solera y el sumidero quedó a la vista. El agua de la "
         "calle entra al acceso peatonal de la posta.",
         "Posta de Dalcahue, Los Lagos", Decimal("-42.37940"), Decimal("-73.65110")),
        caso(21, CERRADA, "Señal de prioridad instalada en el cruce a Chonchi",
         "Faltaba la señal de prioridad en el empalme de la ruta 5 con el camino a "
         "Chonchi. La faena fue recibida y el caso queda cerrado.",
         "Empalme ruta 5 y camino a Chonchi, Los Lagos", Decimal("-42.60580"), Decimal("-73.78540")),
        caso(36, CERRADA, "Ripio repuesto en el camino a isla Aucar",
         "Se perfiló la calzada y se repuso ripio en dos puntos bajos que se inundaban. "
         "Quedó acta de recepción del encargado provincial.",
         "Camino a isla Aucar, Quemchi, Los Lagos", Decimal("-42.16390"), Decimal("-73.47850")),
        caso(4, ABIERTA, "Luminarias apagadas en la costanera de Quellón",
         "Ocho luminarias seguidas no encienden desde el último temporal. La bajada "
         "de pasajeros de las lanchas queda a oscuras después de las 19:00.",
         "Costanera de Quellón, Los Lagos", Decimal("-43.12240"), Decimal("-73.62010")),
        caso(9, ABIERTA, "Vereda incompleta en pasaje Los Cipreses, Ancud",
         "Faltan 30 metros de vereda entre la escuela y el paradero. Adultos mayores "
         "caminan por la calzada a la hora de salida.",
         "Pasaje Los Cipreses, Ancud, Los Lagos", Decimal("-41.87260"), Decimal("-73.81680")),
        caso(3, ABIERTA, "Sumidero tapado en el paso bajo nivel de Castro",
         "El sumidero norte no evacua. Con lluvia moderada el agua cubre el carril "
         "derecho y obliga a cerrar el paso.",
         "Paso bajo nivel, Castro, Los Lagos", Decimal("-42.46890"), Decimal("-73.78120")),
        caso(12, ABIERTA, "Muro de contención agrietado en la subida a Tenaún",
         "Hay una grieta vertical de unos 4 metros en el muro de la curva. No se ha "
         "desprendido material, pero la comunidad pidió una revisión urgente.",
         "Subida a Tenaún, Dalcahue, Los Lagos", Decimal("-42.32870"), Decimal("-73.37240")),
        caso(8, ABIERTA, "Losa hundida en el acceso al muelle de Queilen",
         "La losa del acceso vehicular se hundió junto al cabezal. Los camiones de "
         "abastecimiento entran con precaución. Se solicita levantamiento y reparación.",
         "Acceso al muelle de Queilen, Los Lagos", Decimal("-42.88710"), Decimal("-73.46890")),
        caso(15, CERRADA, "Faja despejada en el camino hacia Detif",
         "La vegetación tapaba la curva de acceso. La cuadrilla despejó 180 metros "
         "de faja. El caso se cierra con la faena terminada.",
         "Camino a Detif, Puqueldón, Los Lagos", Decimal("-42.69150"), Decimal("-73.64120")),
        caso(5, ABIERTA, "Demarcación borrada en el cruce escolar de Achao",
         "El paso de cebra y la leyenda de escuela ya no se leen. El colegio pidió "
         "repintar la demarcación antes del inicio de clases.",
         "Cruce escolar de Achao, Quinchao, Los Lagos", Decimal("-42.46980"), Decimal("-73.48960")),
    ],
    "bruno": [
        caso(1, ABIERTA, "Bacheo en avenida Copayapu, Copiapó",
         "Hay una serie de baches entre el parque El Pretil y calle Maipú. De noche "
         "los conductores los toman a velocidad de avenida.",
         "Avenida Copayapu, Copiapó, Atacama", Decimal("-27.37020"), Decimal("-70.32840")),
        caso(2, ABIERTA, "Semáforo intermitente en el cruce Paipote",
         "El semáforo del cruce con la ruta C-35 quedó en amarillo intermitente "
         "después de un corte de energía. Se pide revisar el controlador.",
         "Cruce Paipote con ruta C-35, Copiapó, Atacama", Decimal("-27.40860"), Decimal("-70.25980")),
        caso(7, ABIERTA, "Badén destruido en la quebrada Paipote",
         "El badén no resistió la última crecida. Quedó un desnivel de unos 30 "
         "centímetros y los vehículos bajos tocan fondo.",
         "Quebrada Paipote, Copiapó, Atacama", Decimal("-27.39240"), Decimal("-70.24150")),
        caso(28, CERRADA, "Curva señalizada en la ruta C-17, Inca de Oro",
         "Se instalaron señales de curva y de velocidad máxima. La recepción "
         "provincial cerró el encargo.",
         "Ruta C-17, Inca de Oro, Atacama", Decimal("-26.75340"), Decimal("-69.90820")),
        caso(10, ABIERTA, "Piso despegado en la pasarela de Los Carrera",
         "En el bandejón de avenida Los Carrera el piso de goma está levantado. "
         "Una persona mayor tropezó, sin lesiones graves.",
         "Avenida Los Carrera, Copiapó, Atacama", Decimal("-27.36610"), Decimal("-70.33970")),
        caso(6, ABIERTA, "Defensas camineras dobladas en la cuesta Paipote",
         "Tres tramos de contención metálica quedaron doblados hacia la pista. "
         "Se pide reponerlos antes del fin de semana largo.",
         "Cuesta Paipote, Copiapó, Atacama", Decimal("-27.35580"), Decimal("-70.21860")),
        caso(14, ABIERTA, "Enrocado desplazado en el río Copiapó, El Palomar",
         "El enrocado se movió en unos 20 metros. Con otro aumento de caudal el "
         "agua puede entrar a la calle lateral.",
         "Río Copiapó, sector El Palomar, Atacama", Decimal("-27.38490"), Decimal("-70.35120")),
        caso(45, CERRADA, "Calzada reparada en la ruta 31-CH",
         "Se fresó y se repuso asfalto en el tramo ondulado de la salida oriente. "
         "La dirección regional recibió la faena.",
         "Ruta 31-CH, salida oriente de Copiapó, Atacama", Decimal("-27.36150"), Decimal("-70.19840")),
        caso(11, ABIERTA, "Acceso sin rampa en el consultorio de Tierra Amarilla",
         "El acceso principal tiene un peldaño y no hay rampa. Las personas en "
         "silla de ruedas entran por el estacionamiento.",
         "Consultorio de Tierra Amarilla, Atacama", Decimal("-27.47820"), Decimal("-70.26510")),
        caso(3, ABIERTA, "Sumideros colmados en calle Atacama, Copiapó",
         "Hojas y áridos tapan cuatro sumideros. La calle se anega con lluvias "
         "cortas, poco habituales pero intensas.",
         "Calle Atacama, Copiapó, Atacama", Decimal("-27.36340"), Decimal("-70.34580")),
        caso(9, ABIERTA, "Junta expuesta en el puente de acceso a Chañaral",
         "Se ve el acero de la junta de dilatación. Hay golpes secos al pasar "
         "camiones. Se pide inspección del tablero.",
         "Puente de acceso a Chañaral, Atacama", Decimal("-26.35120"), Decimal("-70.62890")),
        caso(19, CERRADA, "Material suelto compactado en el camino a El Salvador",
         "Tras el perfilado quedó ripio suelto en dos curvas. Una segunda pasada "
         "lo compactó y el caso quedó cerrado.",
         "Camino a El Salvador, Diego de Almagro, Atacama", Decimal("-26.31280"), Decimal("-69.74150")),
    ],
}


class Command(BaseCommand):
    help = "Crea ana y bruno con 12 solicitudes distintas cada uno; no cambia claves existentes."

    def handle(self, *args, **options):
        clave = getpass("Clave local para usuarios nuevos (no se muestra): ")
        try:
            validate_password(clave)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages))
        hoy = timezone.localdate()
        for nombre, casos in CASOS.items():
            usuario, creado = get_user_model().objects.get_or_create(username=nombre)
            if creado:
                usuario.set_password(clave)
                usuario.save()
            titulos = [item.titulo for item in casos]
            Solicitud.objects.filter(propietario=usuario).exclude(titulo__in=titulos).delete()
            for item in casos:
                solicitud, _ = Solicitud.objects.get_or_create(
                    propietario=usuario,
                    titulo=item.titulo,
                    defaults={
                        "descripcion": item.descripcion,
                        "fecha": hoy - timedelta(days=item.dias),
                        "estado": item.estado,
                        "lugar": item.lugar,
                        "latitud": item.latitud,
                        "longitud": item.longitud,
                    },
                )
                if (
                    solicitud.lugar != item.lugar
                    or solicitud.latitud != item.latitud
                    or solicitud.longitud != item.longitud
                ):
                    solicitud.lugar = item.lugar
                    solicitud.latitud = item.latitud
                    solicitud.longitud = item.longitud
                    solicitud.save(update_fields=["lugar", "latitud", "longitud"])
        for solicitud in Solicitud.objects.filter(propietario__username__in=CASOS):
            Bitacora.registrar_registro(solicitud)
        admin, creado = get_user_model().objects.get_or_create(username="administrador")
        if creado:
            admin.is_staff = True
            admin.set_password(clave)
            admin.save()
        elif not admin.is_staff:
            admin.is_staff = True
            admin.save(update_fields=["is_staff"])
        self.stdout.write(self.style.SUCCESS("Datos listos. Usuarios: ana, bruno y administrador."))
        self.stdout.write("Las claves de usuarios existentes se conservan.")
