from rest_framework.permissions import BasePermission

from .models import User


class IsManager(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.GERENTE
        )


class IsPatientClinician(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.role in (User.Role.MEDICO, User.Role.GERENTE):
            return True
        return request.user.role == User.Role.ENFERMEIRO and request.method in (
            "GET",
            "HEAD",
            "OPTIONS",
        )


class IsAgendaManager(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.role in (
            User.Role.GERENTE,
            User.Role.SECRETARIO,
            User.Role.ATENDENTE,
        ):
            return True
        return request.user.role in (
            User.Role.MEDICO,
            User.Role.ENFERMEIRO,
        ) and request.method in (
            "GET",
            "HEAD",
            "OPTIONS",
        )


class IsFinancialManager(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (User.Role.SECRETARIO, User.Role.GERENTE)
        )
