from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    AcompanhanteViewSet,
    AtendenteViewSet,
    ConsultaViewSet,
    EnfermeiroViewSet,
    ExameViewSet,
    MedicoViewSet,
    PacienteViewSet,
    ReceitaMedicaViewSet,
    TransacaoFinanceiraViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register("doctors", MedicoViewSet, basename="doctor")
router.register("nurses", EnfermeiroViewSet, basename="nurse")
router.register("attendants", AtendenteViewSet, basename="attendant")
router.register("patients", PacienteViewSet, basename="patient")
router.register("companions", AcompanhanteViewSet, basename="companion")
router.register("appointments", ConsultaViewSet, basename="appointment")
router.register("financial-transactions", TransacaoFinanceiraViewSet, basename="transaction")
router.register("prescriptions", ReceitaMedicaViewSet, basename="prescription")
router.register("exams", ExameViewSet, basename="exam")
router.register("users", UserViewSet, basename="user")

urlpatterns = [
    *router.urls,
]
