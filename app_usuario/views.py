from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.tokens import default_token_generator
from django.core.files.storage import FileSystemStorage, default_storage
from django.core.mail import send_mail
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import (
    url_has_allowed_host_and_scheme,
    urlsafe_base64_decode,
    urlsafe_base64_encode,
)
from django.views.decorators.http import require_POST
from django.db import IntegrityError, transaction

from app_usuario.forms import (
    LoginForm,
    RecuperarContrasenaForm,
    RegistroForm,
    RestablecerContrasenaForm,
)
from app_usuario.models import Usuario
from app_cliente.models import Cliente
from app_repartidor.models import Repartidor
from app_vendedor.models import Vendedor
from app_notificacion.servicios import notificar_administradores
from app_usuario.decorators import DESTINOS_POR_ROL, rol_requerido
from app_usuario.forms import clean_colombian_phone


def _destino_usuario(usuario):
    return DESTINOS_POR_ROL.get(usuario.TD, "inicio_principal")


def _guardar_imagen(uploaded, directory, private=False):
    extension = Path(uploaded.name).suffix.lower()
    token = uuid4()
    if private:
        storage = FileSystemStorage(
            location=settings.PRIVATE_MEDIA_ROOT,
            file_permissions_mode=0o600,
            directory_permissions_mode=0o700,
        )
        name = f"verificacion/{token}{extension}"
        saved_name = storage.save(name, uploaded)
        url = reverse("usuario:archivo_privado", kwargs={"token": token})
    else:
        storage = default_storage
        name = f"{directory}/{token}{extension}"
        saved_name = storage.save(name, uploaded)
        url = storage.url(saved_name)
    return url, (storage, saved_name)


def registro_view(request):
    if request.user.is_authenticated:
        return redirect(_destino_usuario(request.user))

    role = request.POST.get("role", request.GET.get("role", "cliente"))
    form = RegistroForm(request.POST or None, request.FILES or None, initial={"role": role})
    if request.method == "POST" and form.is_valid():
        role = form.cleaned_data["role"]
        uploaded_files = []
        try:
            with transaction.atomic():
                profile_photo = ""
                if form.cleaned_data.get("foto_perfil"):
                    profile_photo, saved = _guardar_imagen(
                        form.cleaned_data["foto_perfil"], "perfiles"
                    )
                    uploaded_files.append(saved)

                nombre = (
                    form.cleaned_data.get("nombre_negocio")
                    if role == "vendedor"
                    else form.cleaned_data.get("nombre")
                )
                user = Usuario(
                    Correo=form.cleaned_data["correo"],
                    Nombre=nombre,
                    Telefono=form.cleaned_data["telefono"],
                    TD={
                        "cliente": "Cliente",
                        "vendedor": "Vendedor",
                        "repartidor": "Repartidor",
                    }[role],
                    Estado="Activo" if role == "cliente" else "Pendiente",
                    Genero="",
                )
                user.set_password(form.cleaned_data["contrasena"])
                user.save()

                if role == "cliente":
                    profile_photo_name = (
                        profile_photo.removeprefix(settings.MEDIA_URL)
                        if profile_photo
                        else ""
                    )
                    Cliente.objects.create(
                        Id_clie=user,
                        Dire=form.cleaned_data["direccion"],
                        Foto_perfil=profile_photo_name,
                    )
                elif role == "vendedor":
                    rut_url, saved = _guardar_imagen(
                        form.cleaned_data["rut_imagen"],
                        "verificacion",
                        private=True,
                    )
                    uploaded_files.append(saved)
                    Vendedor.objects.create(
                        Id_ven=user,
                        Nom_Nego=nombre,
                        Dire_Nego=(
                            f"{form.cleaned_data['calle']} "
                            f"{form.cleaned_data['numero']}, "
                            f"{form.cleaned_data['ciudad']}"
                        ),
                        Foto_Perf=profile_photo,
                        rut_foto_url=rut_url,
                        nit_rut=form.cleaned_data["nit_rut"],
                        verificado=False,
                    )
                else:
                    document_url, saved = _guardar_imagen(
                        form.cleaned_data["documento_imagen"],
                        "verificacion",
                        private=True,
                    )
                    uploaded_files.append(saved)
                    documentos_vehiculo = {}
                    for campo, columna in (
                        ("licencia_imagen", "Foto_Licencia"),
                        ("soat_imagen", "Foto_Soat"),
                    ):
                        if form.cleaned_data.get(campo):
                            url, saved = _guardar_imagen(
                                form.cleaned_data[campo], "verificacion", private=True
                            )
                            uploaded_files.append(saved)
                            documentos_vehiculo[columna] = url
                    Repartidor.objects.create(
                        Id_repar=user,
                        Tipo_Vehi=form.cleaned_data["tipo_vehiculo"].title(),
                        Num_Lice=form.cleaned_data.get("placa") or "N/A",
                        Foto_Docu=document_url,
                        Foto_Vehi="",
                        Foto_Perfil=profile_photo,
                        Veri=0,
                        Gana_Totales=0,
                        disponible=False,
                        **documentos_vehiculo,
                    )
        except IntegrityError:
            for storage, filename in uploaded_files:
                storage.delete(filename)
            form.add_error("correo", "Ya existe una cuenta con este correo.")
        else:
            if role == "cliente":
                login(request, user)
                messages.success(request, f"¡Bienvenido, {user.Nombre}!")
                return redirect("inicio_principal")
            notificar_administradores(
                "Nueva solicitud de " + ("tienda" if role == "vendedor" else "repartidor"),
                f"{user.Nombre} envió sus documentos para verificación.",
                reverse("administrador:verificaciones"),
            )
            messages.success(
                request,
                "Documentos recibidos. En un plazo de 24 horas revisaremos tu "
                "cuenta y te avisaremos por correo.",
            )
            return redirect("usuario:login")

    return render(
        request,
        "app_usuario/registro.html",
        {"form": form, "selected_role": form.selected_role},
    )


@rol_requerido("Administrador")
def archivo_privado(request, token):
    root = Path(settings.PRIVATE_MEDIA_ROOT) / "verificacion"
    for extension in (".jpg", ".jpeg", ".png", ".webp"):
        path = root / f"{token}{extension}"
        if path.is_file():
            return FileResponse(path.open("rb"))
    raise Http404("El archivo solicitado no existe.")


def _buscar_por_correo_o_celular(valor):
    if "@" in valor:
        return Usuario.objects.filter(Correo__iexact=valor).first()
    try:
        celular = clean_colombian_phone(valor)
    except Exception:
        return None
    coincidencias = list(Usuario.objects.filter(Telefono=celular)[:2])
    # Un celular repetido no identifica a nadie: se exige el correo.
    return coincidencias[0] if len(coincidencias) == 1 else None


def login_view(request):
    if request.user.is_authenticated:
        if request.user.Estado == "Pendiente":
            logout(request)
            messages.error(
                request,
                "Tu cuenta está en revisión. Te avisaremos cuando sea aprobada.",
            )
        else:
            return redirect(_destino_usuario(request.user))

    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        correo = form.cleaned_data["correo"].strip()
        usuario = _buscar_por_correo_o_celular(correo)

        usuario_autenticado = authenticate(
            request,
            Correo=usuario.Correo if usuario else correo,
            password=form.cleaned_data["contrasena"],
        )
        # ModelBackend rechaza a los usuarios inactivos, así que el estado
        # se revisa aparte, solo cuando la contraseña es correcta.
        if (
            usuario_autenticado is None
            and usuario is not None
            and not usuario.is_active
            and usuario.check_password(form.cleaned_data["contrasena"])
        ):
            messages.error(request, "Esta cuenta no está activa.")
        elif usuario_autenticado is None:
            messages.error(request, "El correo o la contraseña no son correctos.")
        elif usuario_autenticado.Estado == "Pendiente":
            messages.error(
                request,
                "Tu cuenta está en revisión. Te avisaremos cuando sea aprobada.",
            )
        elif usuario_autenticado.Estado in ("Bloqueado", "Inactivo"):
            messages.error(request, "Esta cuenta no está activa.")
        else:
            login(request, usuario_autenticado)
            messages.success(request, f"¡Bienvenido, {usuario_autenticado.Nombre}!")
            destino = request.POST.get("next", "")
            if destino and url_has_allowed_host_and_scheme(
                destino,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(destino)
            return redirect(_destino_usuario(usuario_autenticado))

    return render(request, "app_usuario/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "Has cerrado sesión.")
    return redirect("inicio_principal")


def recuperar_contrasena(request):
    form = RecuperarContrasenaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        correo = form.cleaned_data["correo"]
        usuario = Usuario.objects.filter(Correo__iexact=correo).first()
        if usuario:
            uid = urlsafe_base64_encode(force_bytes(usuario.pk))
            token = default_token_generator.make_token(usuario)
            enlace = request.build_absolute_uri(
                reverse(
                    "usuario:restablecer",
                    kwargs={"uidb64": uid, "token": token},
                )
            )
            send_mail(
                "Recupera tu contraseña de MarketExpress",
                f"Para crear una nueva contraseña, visita este enlace: {enlace}",
                None,
                [usuario.Correo],
                fail_silently=False,
            )
        messages.success(request, "✓ Revisa tu correo para continuar.")
        return redirect("usuario:recuperar")
    return render(
        request,
        "app_usuario/recuperar.html",
        {"form": form},
    )


def restablecer_contrasena(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        usuario = Usuario.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, Usuario.DoesNotExist):
        usuario = None

    if usuario is None or not default_token_generator.check_token(usuario, token):
        messages.error(request, "El enlace no es válido o ya venció.")
        return redirect("usuario:recuperar")

    form = RestablecerContrasenaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario.set_password(form.cleaned_data["contrasena"])
        usuario.save(update_fields=("password",))
        messages.success(request, "Tu contraseña fue actualizada.")
        return redirect("usuario:login")
    return render(
        request,
        "app_usuario/recuperar_confirmar.html",
        {"form": form},
    )
