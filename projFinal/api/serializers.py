from datetime import timedelta

from django.contrib.auth.password_validation import validate_password
from django.db.models import Q
from rest_framework import serializers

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


class MedicoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Medico
        fields = (
            "id",
            "nome_completo",
            "cpf",
            "data_nascimento",
            "telefone",
            "email",
            "endereco",
            "registro_profissional",
            "cargo",
            "data_admissao",
            "salario",
            "ativo",
            "crm",
            "uf_crm",
            "especialidade",
            "licenca_valida_ate",
            "criado_em",
            "atualizado_em",
        )
        read_only_fields = ("id", "criado_em", "atualizado_em")


class PacienteSerializer(serializers.ModelSerializer):
    enfermeiros_responsaveis = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Enfermeiro.objects.all(),
        required=False,
    )

    class Meta:
        model = Paciente
        fields = (
            "id",
            "nome_completo",
            "cpf",
            "data_nascimento",
            "telefone",
            "email",
            "endereco",
            "cartao_sus",
            "diagnostico",
            "situacao_internacao",
            "internado_em",
            "alta_em",
            "alergias",
            "enfermeiros_responsaveis",
            "criado_em",
            "atualizado_em",
        )
        read_only_fields = ("id", "criado_em", "atualizado_em")

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if request and request.user.role != User.Role.GERENTE:
            fields["enfermeiros_responsaveis"].read_only = True
        return fields


class EnfermeiroSerializer(serializers.ModelSerializer):
    class Meta:
        model = Enfermeiro
        fields = (
            "id",
            "nome_completo",
            "cpf",
            "data_nascimento",
            "telefone",
            "email",
            "endereco",
            "registro_profissional",
            "cargo",
            "data_admissao",
            "salario",
            "ativo",
            "coren",
            "uf_coren",
            "especialidade",
            "licenca_valida_ate",
            "criado_em",
            "atualizado_em",
        )
        read_only_fields = ("id", "criado_em", "atualizado_em")


class AtendenteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Atendente
        fields = (
            "id",
            "nome_completo",
            "cpf",
            "data_nascimento",
            "telefone",
            "email",
            "endereco",
            "registro_profissional",
            "cargo",
            "data_admissao",
            "salario",
            "ativo",
            "setor",
            "turno",
            "criado_em",
            "atualizado_em",
        )
        read_only_fields = ("id", "criado_em", "atualizado_em")


class AcompanhanteSerializer(serializers.ModelSerializer):
    paciente = serializers.PrimaryKeyRelatedField(
        source="paciente_atendido", queryset=Paciente.objects.all()
    )

    class Meta:
        model = Acompanhante
        fields = (
            "id",
            "nome_completo",
            "cpf",
            "data_nascimento",
            "telefone",
            "email",
            "endereco",
            "paciente",
            "vinculo",
            "contato_principal",
            "criado_em",
            "atualizado_em",
        )
        read_only_fields = ("id", "criado_em", "atualizado_em")


class ConsultaSerializer(serializers.ModelSerializer):
    medico_nome = serializers.CharField(source="medico.nome_completo", read_only=True)
    paciente_nome = serializers.CharField(
        source="paciente.nome_completo", read_only=True
    )

    class Meta:
        model = Consulta
        fields = (
            "id",
            "medico",
            "medico_nome",
            "paciente",
            "paciente_nome",
            "inicio",
            "duracao_minutos",
            "status",
            "motivo",
            "observacoes",
            "criada_em",
        )
        read_only_fields = ("id", "criada_em")

    def validate(self, attrs):
        medico = attrs.get("medico", getattr(self.instance, "medico", None))
        paciente = attrs.get("paciente", getattr(self.instance, "paciente", None))
        inicio = attrs.get("inicio", getattr(self.instance, "inicio", None))
        duracao = attrs.get(
            "duracao_minutos",
            getattr(self.instance, "duracao_minutos", 30),
        )
        status = attrs.get(
            "status", getattr(self.instance, "status", Consulta.Status.AGENDADA)
        )
        if inicio is None or status == Consulta.Status.CANCELADA:
            return attrs

        fim = inicio + timedelta(minutes=duracao)
        conflitos = Consulta.objects.filter(inicio__lt=fim).exclude(
            status=Consulta.Status.CANCELADA
        )
        if self.instance:
            conflitos = conflitos.exclude(pk=self.instance.pk)
        conflitos = conflitos.filter(Q(medico=medico) | Q(paciente=paciente))
        for consulta in conflitos:
            consulta_fim = consulta.inicio + timedelta(
                minutes=consulta.duracao_minutos
            )
            if consulta_fim > inicio:
                raise serializers.ValidationError(
                    "O médico ou paciente já possui uma consulta nesse horário."
                )
        return attrs


class TransacaoFinanceiraSerializer(serializers.ModelSerializer):
    registrado_por = serializers.CharField(
        source="registrado_por.username", read_only=True
    )

    class Meta:
        model = TransacaoFinanceira
        fields = (
            "id",
            "paciente",
            "tipo",
            "valor",
            "descricao",
            "ocorrido_em",
            "registrado_por",
            "criado_em",
        )
        read_only_fields = ("id", "registrado_por", "criado_em")


class PacienteClinicalRecordSerializer(serializers.ModelSerializer):
    clinician_field = "medico"
    paciente_nome = serializers.CharField(
        source="paciente.nome_completo", read_only=True
    )

    def validate(self, attrs):
        request = self.context.get("request")
        if request and request.user.role == User.Role.MEDICO:
            medico = attrs.get(
                self.clinician_field,
                getattr(self.instance, self.clinician_field, None),
            )
            paciente = attrs.get("paciente", getattr(self.instance, "paciente", None))
            if medico and medico.pk != request.user.pessoa_id:
                raise serializers.ValidationError(
                    {
                        self.clinician_field: (
                            "Médicos só podem registrar documentos em seu nome."
                        )
                    }
                )
            if paciente and not paciente.medicos_responsaveis.filter(
                pk=request.user.pessoa_id
            ).exists():
                raise serializers.ValidationError(
                    {"paciente": "O paciente não está vinculado a este médico."}
                )
        return attrs


class ReceitaMedicaSerializer(PacienteClinicalRecordSerializer):
    medico_nome = serializers.CharField(source="medico.nome_completo", read_only=True)
    medico = serializers.PrimaryKeyRelatedField(
        queryset=Medico.objects.all(), required=False
    )

    class Meta:
        model = ReceitaMedica
        fields = (
            "id",
            "medico",
            "medico_nome",
            "paciente",
            "paciente_nome",
            "emitida_em",
            "valida_ate",
            "medicamentos",
            "orientacoes",
            "status",
        )
        read_only_fields = ("id", "emitida_em")

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if (
            self.context["request"].user.role == User.Role.GERENTE
            and not attrs.get("medico", getattr(self.instance, "medico", None))
        ):
            raise serializers.ValidationError(
                {"medico": "Informe o médico responsável pela receita."}
            )
        return attrs


class ExameSerializer(PacienteClinicalRecordSerializer):
    clinician_field = "solicitante"
    solicitante = serializers.PrimaryKeyRelatedField(
        queryset=Medico.objects.all(), required=False
    )
    solicitante_nome = serializers.CharField(
        source="solicitante.nome_completo", read_only=True
    )

    class Meta:
        model = Exame
        fields = (
            "id",
            "paciente",
            "paciente_nome",
            "solicitante",
            "solicitante_nome",
            "nome",
            "solicitado_em",
            "agendado_para",
            "status",
            "resultado",
            "concluido_em",
        )
        read_only_fields = ("id", "solicitado_em")

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if (
            self.context["request"].user.role == User.Role.GERENTE
            and not attrs.get("solicitante", getattr(self.instance, "solicitante", None))
        ):
            raise serializers.ValidationError(
                {"solicitante": "Informe o médico solicitante do exame."}
            )
        return attrs


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=8)
    role = serializers.ChoiceField(choices=User.Role.choices, required=True)
    pessoa_id = serializers.PrimaryKeyRelatedField(
        source="pessoa",
        queryset=Pessoa.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "pessoa_id",
            "is_active",
            "password",
        )
        read_only_fields = ("id",)

    def validate(self, attrs):
        role = attrs.get("role", getattr(self.instance, "role", None))
        pessoa = attrs.get("pessoa", getattr(self.instance, "pessoa", None))
        required_professionals = {
            User.Role.MEDICO: Medico,
            User.Role.ENFERMEIRO: Enfermeiro,
            User.Role.ATENDENTE: Atendente,
        }
        professional_model = required_professionals.get(role)
        if professional_model and (
            pessoa is None or not professional_model.objects.filter(pk=pessoa.pk).exists()
        ):
            raise serializers.ValidationError(
                {
                    "pessoa_id": (
                        f"Uma conta de {dict(User.Role.choices)[role].lower()} "
                        "deve estar vinculada ao cadastro correspondente."
                    )
                }
            )
        password = attrs.get("password")
        if password:
            validate_password(password, user=self.instance)
        if self.instance is None and not password:
            raise serializers.ValidationError(
                {"password": "A senha é obrigatória para criar uma conta."}
            )
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        instance = super().update(instance, validated_data)
        if password:
            instance.set_password(password)
            instance.save(update_fields=("password",))
        return instance
