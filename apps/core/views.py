from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from .models import Mesa, Reserva


def _es_admin(user):
    return user.is_superuser


def _puede_operar(user):
    return user.is_authenticated and (
        user.is_superuser or user.groups.filter(name="Mesero").exists()
    )


def portal_cliente(request):
    """Vista pública: cualquier cliente reserva sin necesidad de iniciar sesión."""
    if request.method == "POST":
        cliente = request.POST.get("cliente", "").strip()
        telefono = request.POST.get("telefono", "").strip()
        fecha = request.POST.get("fecha", "").strip()
        hora = request.POST.get("hora", "").strip()
        personas = int(request.POST.get("personas", 1) or 1)
        solicitud = request.POST.get("solicitud", "").strip() or "Ninguna"

        siguiente_num = Reserva.objects.count() + 1
        codigo = f"R-{siguiente_num:03d}"
        while Reserva.objects.filter(codigo=codigo).exists():
            siguiente_num += 1
            codigo = f"R-{siguiente_num:03d}"

        if cliente and telefono and fecha and hora:
            Reserva.objects.create(
                codigo=codigo,
                cliente=cliente,
                telefono=telefono,
                fecha=fecha,
                hora=hora,
                personas=personas,
                estado="Pendiente",
                solicitud=solicitud,
            )
            messages.success(
                request,
                f"¡Reserva registrada con éxito! Tu código es {codigo}. Un mesero la confirmará pronto.",
            )
            return redirect("portal_cliente")

    mesas_libres = Mesa.objects.filter(estado="Disponible").count()
    return render(request, "pages/portal_cliente.html", {"mesas_libres": mesas_libres})


@login_required
def inicio(request):
    if not _puede_operar(request.user):
        messages.error(request, "No tienes un rol asignado (Mesero o Administrador).")
        return redirect("portal_cliente")

    contexto = {
        "reservas_hoy": Reserva.objects.count(),
        "mesas_disponibles": Mesa.objects.filter(estado="Disponible").count(),
        "solicitudes_pendientes": Reserva.objects.exclude(solicitud__iexact="Ninguna")
        .exclude(solicitud="")
        .count(),
        "es_admin": _es_admin(request.user),
    }
    return render(request, "pages/home.html", contexto)


@login_required
def reservas(request):
    if not _puede_operar(request.user):
        return redirect("portal_cliente")

    mesas_lista = Mesa.objects.order_by("numero")

    if request.method == "POST":
        cliente = request.POST.get("cliente", "").strip()
        telefono = request.POST.get("telefono", "").strip()
        fecha = request.POST.get("fecha", "").strip()
        hora = request.POST.get("hora", "").strip()
        personas = int(request.POST.get("personas", 1) or 1)
        mesa_id = request.POST.get("mesa_id") or None
        estado = request.POST.get("estado", "Confirmada")
        solicitud = request.POST.get("solicitud", "").strip() or "Ninguna"

        mesa_obj = Mesa.objects.filter(pk=mesa_id).first() if mesa_id else None
        siguiente_num = Reserva.objects.count() + 1
        codigo = f"R-{siguiente_num:03d}"
        while Reserva.objects.filter(codigo=codigo).exists():
            siguiente_num += 1
            codigo = f"R-{siguiente_num:03d}"

        if cliente and telefono and fecha and hora:
            Reserva.objects.create(
                codigo=codigo,
                cliente=cliente,
                telefono=telefono,
                fecha=fecha,
                hora=hora,
                personas=personas,
                mesa=mesa_obj,
                estado=estado,
                solicitud=solicitud,
            )
            messages.success(request, f"Reserva {codigo} registrada correctamente.")
            return redirect("reservas")

    lista_reservas = Reserva.objects.select_related("mesa").all()
    return render(
        request,
        "pages/reservas.html",
        {
            "reservas": lista_reservas,
            "mesas": mesas_lista,
            "es_admin": _es_admin(request.user),
        },
    )


@login_required
def cambiar_estado_reserva(request, reserva_id):
    if not _puede_operar(request.user):
        return redirect("portal_cliente")

    if request.method == "POST":
        reserva = get_object_or_404(Reserva, pk=reserva_id)
        nuevo_estado = request.POST.get("estado")
        mesa_id = request.POST.get("mesa_id")

        if nuevo_estado in {"Pendiente", "Confirmada", "Atendida", "Cancelada"}:
            reserva.estado = nuevo_estado
        if mesa_id is not None:
            reserva.mesa = Mesa.objects.filter(pk=mesa_id).first() if mesa_id else None

        reserva.save()
        messages.success(request, f"Reserva {reserva.codigo} actualizada a {reserva.estado}.")
    return redirect("reservas")


@login_required
def mesas(request):
    if not _puede_operar(request.user):
        return redirect("portal_cliente")

    # Solo el Administrador (root) puede crear mesas nuevas
    if request.method == "POST":
        if not _es_admin(request.user):
            messages.error(request, "Solo el Administrador (root) puede registrar nuevas mesas.")
            return redirect("mesas")

        numero = request.POST.get("numero", "").strip()
        capacidad = int(request.POST.get("capacidad", 2) or 2)
        ubicacion = request.POST.get("ubicacion", "").strip()

        if numero and ubicacion:
            Mesa.objects.get_or_create(
                numero=numero,
                defaults={"capacidad": capacidad, "ubicacion": ubicacion, "estado": "Disponible"},
            )
            messages.success(request, f"{numero} agregada correctamente.")
            return redirect("mesas")

    lista_mesas = Mesa.objects.order_by("numero")
    return render(
        request,
        "pages/mesas.html",
        {"mesas": lista_mesas, "es_admin": _es_admin(request.user)},
    )


@login_required
def cambiar_estado_mesa(request, mesa_id):
    if not _puede_operar(request.user):
        return redirect("portal_cliente")

    if request.method == "POST":
        mesa = get_object_or_404(Mesa, pk=mesa_id)
        nuevo_estado = request.POST.get("estado")
        if nuevo_estado in {"Disponible", "Reservada", "Ocupada", "Mantenimiento"}:
            mesa.estado = nuevo_estado
            mesa.save()
            messages.success(request, f"{mesa.numero} marcada como {mesa.estado}.")
    return redirect("mesas")