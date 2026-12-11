from django.contrib.admin import AdminSite
from django.contrib.admin.forms import AdminAuthenticationForm
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import User


class ManagerAuthenticationForm(AdminAuthenticationForm):
    def confirm_login_allowed(self, user):
        try:
            super().confirm_login_allowed(user)
        except ValidationError as exc:
            raise ValidationError(
                _("Usuário ou senha inválidos."),
                code="invalid_login",
            ) from exc

        if user.role != User.Role.GERENTE:
            raise ValidationError(
                _("Usuário ou senha inválidos."),
                code="invalid_login",
            )


class ManagerAdminSite(AdminSite):
    site_header = "Gestão do Posto de Saúde"
    site_title = "Administração do Posto"
    index_title = "Painel de gerenciamento"
    login_form = ManagerAuthenticationForm

    def has_permission(self, request):
        return (
            super().has_permission(request)
            and request.user.role == User.Role.GERENTE
        )


manager_admin_site = ManagerAdminSite(name="admin")
