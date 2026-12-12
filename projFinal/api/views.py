from django.db.models import ProtectedError, Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, PermissionDenied
from rest_framework.permissions import IsAuthenticated, SAFE_METHODS
from rest_framework.response import Response

from .models import (
    Acompanhante,
    Atendente,
    Consulta,
    Enfermeiro,
    Exame,
    Medico,
    Paciente,
    ReceitaMedica,
    TransacaoFinanceira,
    User,
)
from .permissions import (
    IsAgendaManager,
    IsFinancialManager,
    IsManager,
    IsPatientClinician,
)
from .serializers import (
    AcompanhanteSerializer,
    AtendenteSerializer,
    ConsultaSerializer,
    EnfermeiroSerializer,
    ExameSerializer,
    MedicoSerializer,
    PacienteSerializer,
    ReceitaMedicaSerializer,
    TransacaoFinanceiraSerializer,
    UserSerializer,
)


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "O registro está vinculado a outros dados e não pode ser excluído."
    default_code = "registro_vinculado"


class MedicoViewSet(viewsets.ModelViewSet):
    queryset = Medico.objects.all().order_by("nome_completo")
    serializer_class = MedicoSerializer
    permission_classes = (IsManager,)

    def perform_destroy(self, instance):
        if (
            instance.consultas.exists()
            or instance.pacientes.exists()
            or User.objects.filter(pessoa=instance).exists()
        ):
            raise Conflict()
        try:
            instance.delete()
        except ProtectedError as exc:
            raise Conflict() from exc


class EnfermeiroViewSet(viewsets.ModelViewSet):
    queryset = Enfermeiro.objects.all().order_by("nome_completo")
    serializer_class = EnfermeiroSerializer
    permission_classes = (IsManager,)

    def perform_destroy(self, instance):
        if (
            instance.pacientes.exists()
            or User.objects.filter(pessoa=instance).exists()
        ):
            raise Conflict()
        try:
            instance.delete()
        except ProtectedError as exc:
            raise Conflict() from exc


class AtendenteViewSet(viewsets.ModelViewSet):
    queryset = Atendente.objects.all().order_by("nome_completo")
    serializer_class = AtendenteSerializer
    permission_classes = (IsManager,)

    def perform_destroy(self, instance):
        if User.objects.filter(pessoa=instance).exists():
            raise Conflict()
        try:
            instance.delete()
        except ProtectedError as exc:
            raise Conflict() from exc


class PacienteViewSet(viewsets.ModelViewSet):
    serializer_class = PacienteSerializer
    permission_classes = (IsPatientClinician,)

    def get_queryset(self):
        queryset = Paciente.objects.all().order_by("nome_completo")
        if self.request.user.role == User.Role.MEDICO:
            if not self.request.user.pessoa_id:
                return queryset.none()
            return queryset.filter(
                medicos_responsaveis__pk=self.request.user.pessoa_id
            ).distinct()
        if self.request.user.role == User.Role.ENFERMEIRO:
            if not self.request.user.pessoa_id:
                return queryset.none()
            return queryset.filter(
                enfermeiros_responsaveis__pk=self.request.user.pessoa_id
            ).distinct()
        return queryset

    def perform_create(self, serializer):
        medico = None
        if self.request.user.role == User.Role.MEDICO:
            medico = Medico.objects.filter(pk=self.request.user.pessoa_id).first()
            if medico is None:
                raise PermissionDenied("A conta não está vinculada a um médico.")
        paciente = serializer.save()
        if medico is not None:
            paciente.medicos_responsaveis.add(medico)

    def perform_destroy(self, instance):
        if instance.consultas.exists() or instance.transacoes.exists():
            raise Conflict()
        try:
            instance.delete()
        except ProtectedError as exc:
            raise Conflict() from exc


class ConsultaViewSet(viewsets.ModelViewSet):
    serializer_class = ConsultaSerializer
    permission_classes = (IsAgendaManager,)

    def get_queryset(self):
        queryset = Consulta.objects.select_related("medico", "paciente")
        if self.request.user.role == User.Role.MEDICO:
            if not self.request.user.pessoa_id:
                return queryset.none()
            return queryset.filter(medico_id=self.request.user.pessoa_id)
        if self.request.user.role == User.Role.ENFERMEIRO:
            if not self.request.user.pessoa_id:
                return queryset.none()
            return queryset.filter(
                paciente__enfermeiros_responsaveis__pk=self.request.user.pessoa_id
            )
        return queryset

    def perform_create(self, serializer):
        consulta = serializer.save()
        consulta.paciente.medicos_responsaveis.add(consulta.medico)

    @action(detail=False, methods=("get",), url_path="booking-options")
    def booking_options(self, request):
        medicos = Medico.objects.filter(ativo=True)
        pacientes = Paciente.objects.all()
        if request.user.role == User.Role.MEDICO:
            medicos = medicos.filter(pk=request.user.pessoa_id)
            pacientes = pacientes.filter(
                medicos_responsaveis__pk=request.user.pessoa_id
            )
        elif request.user.role == User.Role.ENFERMEIRO:
            medicos = medicos.filter(
                consultas__paciente__enfermeiros_responsaveis__pk=request.user.pessoa_id
            )
            pacientes = pacientes.filter(
                enfermeiros_responsaveis__pk=request.user.pessoa_id
            )
        options = {
            "doctors": list(
                medicos.order_by("nome_completo").values("id", "nome_completo")
            ),
            "patients": list(
                pacientes.order_by("nome_completo")
                .distinct()
                .values("id", "nome_completo")
            ),
        }
        if request.user.role == User.Role.GERENTE:
            options["nurses"] = list(
                Enfermeiro.objects.order_by("nome_completo")
                .values("id", "nome_completo")
            )
        return Response(options)


class TransacaoFinanceiraViewSet(viewsets.ModelViewSet):
    queryset = TransacaoFinanceira.objects.select_related("paciente", "registrado_por")
    serializer_class = TransacaoFinanceiraSerializer
    permission_classes = (IsFinancialManager,)

    def perform_create(self, serializer):
        serializer.save(registrado_por=self.request.user)


class AcompanhanteViewSet(viewsets.ModelViewSet):
    serializer_class = AcompanhanteSerializer
    permission_classes = (IsPatientClinician,)

    def get_queryset(self):
        queryset = Acompanhante.objects.select_related(
            "paciente_atendido"
        ).order_by("nome_completo")
        user = self.request.user
        if user.role == User.Role.MEDICO:
            return queryset.filter(
                paciente_atendido__medicos_responsaveis__pk=user.pessoa_id
            ).distinct()
        if user.role == User.Role.ENFERMEIRO:
            return queryset.filter(
                paciente_atendido__enfermeiros_responsaveis__pk=user.pessoa_id
            ).distinct()
        return queryset

    def perform_create(self, serializer):
        paciente = serializer.validated_data["paciente_atendido"]
        self._check_patient_assignment(paciente)
        serializer.save()

    def perform_update(self, serializer):
        paciente = serializer.validated_data.get(
            "paciente_atendido", serializer.instance.paciente_atendido
        )
        self._check_patient_assignment(paciente)
        serializer.save()

    def _check_patient_assignment(self, paciente):
        user = self.request.user
        if user.role == User.Role.MEDICO and not paciente.medicos_responsaveis.filter(
            pk=user.pessoa_id
        ).exists():
            raise PermissionDenied("O paciente não está vinculado a este médico.")


class ReceitaMedicaViewSet(viewsets.ModelViewSet):
    serializer_class = ReceitaMedicaSerializer
    permission_classes = (IsPatientClinician,)

    def get_queryset(self):
        queryset = ReceitaMedica.objects.select_related(
            "medico", "paciente"
        )
        user = self.request.user
        if user.role == User.Role.MEDICO:
            if not user.pessoa_id:
                return queryset.none()
            if self.request.method in SAFE_METHODS:
                return queryset.filter(
                    paciente__medicos_responsaveis__pk=user.pessoa_id
                ).distinct()
            return queryset.filter(medico_id=user.pessoa_id)
        if user.role == User.Role.ENFERMEIRO:
            return queryset.filter(
                paciente__enfermeiros_responsaveis__pk=user.pessoa_id
            )
        return queryset

    def perform_create(self, serializer):
        if self.request.user.role == User.Role.MEDICO:
            serializer.save(medico_id=self.request.user.pessoa_id)
        else:
            serializer.save()


class ExameViewSet(viewsets.ModelViewSet):
    serializer_class = ExameSerializer
    permission_classes = (IsPatientClinician,)

    def get_queryset(self):
        queryset = Exame.objects.select_related("solicitante", "paciente")
        user = self.request.user
        if user.role == User.Role.MEDICO:
            if not user.pessoa_id:
                return queryset.none()
            if self.request.method not in SAFE_METHODS:
                return queryset.filter(solicitante_id=user.pessoa_id)
            return queryset.filter(
                Q(solicitante_id=user.pessoa_id)
                | Q(paciente__medicos_responsaveis__pk=user.pessoa_id)
            ).distinct()
        if user.role == User.Role.ENFERMEIRO:
            return queryset.filter(
                paciente__enfermeiros_responsaveis__pk=user.pessoa_id
            )
        return queryset

    def perform_create(self, serializer):
        if self.request.user.role == User.Role.MEDICO:
            serializer.save(solicitante_id=self.request.user.pessoa_id)
        else:
            serializer.save()


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.select_related("pessoa").order_by("username")
    serializer_class = UserSerializer
    permission_classes = (IsManager,)

    @action(detail=False, methods=("get",), permission_classes=(IsAuthenticated,))
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
