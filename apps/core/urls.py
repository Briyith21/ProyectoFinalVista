from django.urls import path
from . import views

urlpatterns = [
    # Vista pública para cualquier cliente (SIN login)
    path("", views.portal_cliente, name="portal_cliente"),

    # Vistas internas del personal (CON login: Meseros y Admin/Root)
    path("panel/", views.inicio, name="inicio"),
    path("reservas/", views.reservas, name="reservas"),
    path("reservas/<int:reserva_id>/estado/", views.cambiar_estado_reserva, name="cambiar_estado_reserva"),
    path("mesas/", views.mesas, name="mesas"),
    path("mesas/<int:mesa_id>/estado/", views.cambiar_estado_mesa, name="cambiar_estado_mesa"),
]