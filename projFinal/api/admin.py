from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db import models
from django.utils.translation import gettext_lazy as _

from .admin_site import manager_admin_site
from .models import (
    Acompanhante,
    Atendente,
    Consulta,
    Enfermeiro,
    Exame,
    Medico,
    Paciente,
    Pessoa,
    ReceitaMedica,
    TransacaoFinanceira,
    User,
)


class ManagerOnlyAdminMixin:
    field_placeholders = {
        "cpf": "000.000.000-00",
        "telefone": "(00) 00000-0000",
        "cartao_sus": "000 0000 0000 0000",
        "email": "nome@exemplo.com",
    }

    def _is_manager(self, request):
        return (
            request.user.is_authenticated
            and request.user.role == User.Role.GERENTE
        )

    def has_module_permission(self, request):
        return self._is_manager(request)

    def has_view_permission(self, request, obj=None):
        return self._is_manager(request)

    def has_add_permission(self, request):
        return self._is_manager(request)

    def has_change_permission(self, request, obj=None):
        return self._is_manager(request)

    def has_delete_permission(self, request, obj=None):
        return self._is_manager(request)

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if isinstance(db_field, models.DateTimeField):
            kwargs["widget"] = forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M",
                attrs={"type": "datetime-local"},
            )
        elif isinstance(db_field, models.DateField):
            kwargs["widget"] = forms.DateInput(
                format="%Y-%m-%d",
                attrs={"type": "date"},
            )

        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if field:
            placeholder = self.field_placeholders.get(db_field.name)
            if placeholder:
                field.widget.attrs["placeholder"] = placeholder
            if db_field.name in ("cpf", "telefone", "cartao_sus"):
                field.widget.attrs["inputmode"] = "numeric"
            if isinstance(field, forms.DateTimeField):
                field.input_formats = [
                    "%Y-%m-%dT%H:%M",
                    "%Y-%m-%dT%H:%M:%S",
                    *field.input_formats,
                ]
        return field


class ManagerOnlyModelAdmin(ManagerOnlyAdminMixin, admin.ModelAdmin):
    pass


@admin.register(User, site=manager_admin_site)
class ClinicUserAdmin(ManagerOnlyAdminMixin, UserAdmin):
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        (_("Dados pessoais"), {"fields": ("first_name", "last_name", "email")}),
        (_("Acesso ao sistema"), {"fields": ("role", "pessoa", "is_active")}),
        (
            _("Permissões do Django"),
            {"fields": ("groups", "user_permissions")},
        ),
        (_("Datas"), {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "first_name",
                    "last_name",
                    "email",
                    "role",
                    "pessoa",
                    "password1",
                    "password2",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
    )
    list_display = ("username", "email", "role", "is_active")
    list_filter = ("role", "is_active")

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if "role" in form.base_fields:
            role_field = form.base_fields["role"]
            role_field.label = "Papel do sistema"
            if obj is None:
                role_field.choices = [("", "---------"), *role_field.choices]
                role_field.initial = None
        if "pessoa" in form.base_fields:
            pessoa_field = form.base_fields["pessoa"]
            pessoa_field.empty_label = "---------"
            role = request.POST.get("role") or (obj.role if obj else None)
            professional_models = {
                User.Role.MEDICO: Medico,
                User.Role.ENFERMEIRO: Enfermeiro,
                User.Role.ATENDENTE: Atendente,
            }
            professional_model = professional_models.get(role)
            if professional_model:
                pessoa_field.queryset = Pessoa.objects.filter(
                    pk__in=professional_model.objects.values("pk")
                )
        if "groups" in form.base_fields:
            form.base_fields["groups"].label = "Grupos de permissões"
        if "user_permissions" in form.base_fields:
            permission_field = form.base_fields["user_permissions"]
            permission_field.label = "Permissões individuais"
            permission_field.help_text = (
                "Permissões adicionais do Django; os limites de acesso por papel "
                "do sistema continuam vigentes."
            )
        return form

    def save_model(self, request, obj, form, change):
        if not obj.is_superuser:
            obj.is_staff = obj.role == User.Role.GERENTE
        super().save_model(request, obj, form, change)

    def get_readonly_fields(self, request, obj=None):
        readonly_fields = list(super().get_readonly_fields(request, obj))
        if obj and obj.is_superuser:
            readonly_fields.append("role")
        return tuple(readonly_fields)


manager_admin_site.register(Medico, ManagerOnlyModelAdmin)
manager_admin_site.register(Enfermeiro, ManagerOnlyModelAdmin)
manager_admin_site.register(Atendente, ManagerOnlyModelAdmin)
manager_admin_site.register(Paciente, ManagerOnlyModelAdmin)
manager_admin_site.register(Acompanhante, ManagerOnlyModelAdmin)
manager_admin_site.register(Consulta, ManagerOnlyModelAdmin)
manager_admin_site.register(TransacaoFinanceira, ManagerOnlyModelAdmin)
manager_admin_site.register(ReceitaMedica, ManagerOnlyModelAdmin)
manager_admin_site.register(Exame, ManagerOnlyModelAdmin)
