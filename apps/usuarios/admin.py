
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import PermissionDenied
from django.urls import reverse
from django.utils.html import format_html
from django.contrib.auth.models import Group
from django.contrib.admin.sites import NotRegistered

from .models import Usuario, Docente, Estudiante


# Ocultar Grupos del panel administrativo.
# No elimina el modelo ni sus permisos internos.
try:
    admin.site.unregister(Group)
except NotRegistered:
    pass


class UsuarioAdminBase(UserAdmin):

    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "rol",
        "is_active",
    )

    search_fields = (
        "username",
        "email",
        "first_name",
        "last_name",
    )

    ordering = ("username",)

    fieldsets = UserAdmin.fieldsets + (
        ("Información académica", {"fields": ("rol",)}),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Información académica", {"fields": ("rol",)}),
    )

    # Desactivar eliminación masiva.
    actions = None

    def save_model(self, request, obj, form, change):
        """
        Configura automáticamente los indicadores de Django
        según el rol seleccionado en EduPlatform.
        """

        if obj.rol == Usuario.Rol.ADMINISTRADOR:
            obj.is_staff = True
            obj.is_superuser = True

        elif obj.rol in (
            Usuario.Rol.DOCENTE,
            Usuario.Rol.ESTUDIANTE,
        ):
            obj.is_staff = False
            obj.is_superuser = False

        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        """
        Solo permite eliminar estudiantes y docentes.
        Protege las cuentas administrativas y la cuenta actual.
        """

        if obj is None:
            return super().has_delete_permission(request, obj)

        if obj.pk == request.user.pk:
            return False

        if obj.rol not in (
            Usuario.Rol.ESTUDIANTE,
            Usuario.Rol.DOCENTE,
        ):
            return False

        return super().has_delete_permission(request, obj)

    def delete_model(self, request, obj):
        """
        Verificación adicional en el servidor.
        """

        if obj.pk == request.user.pk:
            raise PermissionDenied(
                "No puedes eliminar tu propia cuenta."
            )

        if obj.rol not in (
            Usuario.Rol.ESTUDIANTE,
            Usuario.Rol.DOCENTE,
        ):
            raise PermissionDenied(
                "No está permitido eliminar cuentas administrativas."
            )

        super().delete_model(request, obj)

    def get_list_display(self, request):
        """
        Añade una columna de acciones sin guardar la solicitud
        del usuario en la instancia compartida del administrador.
        """

        columnas = list(super().get_list_display(request))

        def boton_acciones(obj):
            return self.acciones(request, obj)

        boton_acciones.short_description = "Acciones"

        columnas.append(boton_acciones)
        return columnas

    def acciones(self, request, obj):
        """
        Muestra una papelera para las cuentas que pueden eliminarse.
        """

        if not self.has_delete_permission(request, obj):
            return "—"

        url = reverse(
            f"admin:{obj._meta.app_label}_{obj._meta.model_name}_delete",
            args=[obj.pk],
        )

        return format_html(
            '<a href="{}" title="Eliminar usuario" '
            'style="display:inline-flex;align-items:center;'
            'justify-content:center;width:34px;height:34px;'
            'border-radius:8px;background:#FDECEC;'
            'color:#C0392B;text-decoration:none;font-size:17px;">'
            '🗑</a>',
            url,
        )


@admin.register(Usuario)
class UsuarioAdmin(UsuarioAdminBase):
    list_filter = ("rol", "is_active", "is_staff")


@admin.register(Docente)
class DocenteAdmin(UsuarioAdminBase):

    list_display = (
        "username",
        "first_name",
        "last_name",
        "email",
        "is_active",
    )

    list_filter = ("is_active",)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(
            rol=Usuario.Rol.DOCENTE
        )

    def save_model(self, request, obj, form, change):
        obj.rol = Usuario.Rol.DOCENTE
        obj.is_staff = False
        obj.is_superuser = False

        super().save_model(request, obj, form, change)

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        initial["rol"] = Usuario.Rol.DOCENTE
        return initial


@admin.register(Estudiante)
class EstudianteAdmin(UsuarioAdminBase):

    list_display = (
        "username",
        "first_name",
        "last_name",
        "email",
        "is_active",
    )

    list_filter = ("is_active",)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(
            rol=Usuario.Rol.ESTUDIANTE
        )

    def has_add_permission(self, request):
        return False
