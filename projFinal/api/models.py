from decimal import Decimal

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class Pessoa(models.Model):
    nome_completo = models.CharField(max_length=180)
    cpf = models.CharField(max_length=14, unique=True, null=True, blank=True)
    data_nascimento = models.DateField(null=True, blank=True)
    telefone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    endereco = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Pessoa"
        verbose_name_plural = "Pessoas"

    def __str__(self):
        return self.nome_completo


class Profissional(Pessoa):
    registro_profissional = models.CharField(max_length=40, blank=True)
    cargo = models.CharField(max_length=100, blank=True)
    data_admissao = models.DateField(null=True, blank=True)
    salario = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
        verbose_name="Salário mensal",
    )
    ativo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Profissional"
        verbose_name_plural = "Profissionais"


class Medico(Profissional):
    crm = models.CharField(max_length=20)
    uf_crm = models.CharField(max_length=2)
    especialidade = models.CharField(max_length=120)
    licenca_valida_ate = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Médico"
        verbose_name_plural = "Médicos"
        constraints = [
            models.UniqueConstraint(
                fields=("crm", "uf_crm"), name="unique_medico_crm_por_uf"
            )
        ]

    def __str__(self):
        return f"Dr(a). {self.nome_completo} ({self.especialidade})"


class Enfermeiro(Profissional):
    coren = models.CharField(max_length=20)
    uf_coren = models.CharField(max_length=2)
    especialidade = models.CharField(max_length=120, blank=True)
    licenca_valida_ate = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Enfermeiro"
        verbose_name_plural = "Enfermeiros"
        constraints = [
            models.UniqueConstraint(
                fields=("coren", "uf_coren"), name="unique_enfermeiro_coren_por_uf"
            )
        ]

    def __str__(self):
        return f"Enf. {self.nome_completo}"


class Atendente(Profissional):
    class Turno(models.TextChoices):
        MANHA = "manha", "Manhã"
        TARDE = "tarde", "Tarde"
        NOITE = "noite", "Noite"
        ROTATIVO = "rotativo", "Rotativo"

    setor = models.CharField(max_length=100, blank=True)
    turno = models.CharField(
        max_length=10, choices=Turno.choices, default=Turno.ROTATIVO
    )

    class Meta:
        verbose_name = "Atendente"
        verbose_name_plural = "Atendentes"

    def __str__(self):
        return self.nome_completo


class Paciente(Pessoa):
    cartao_sus = models.CharField(max_length=20, blank=True)
    diagnostico = models.TextField(blank=True)
    situacao_internacao = models.CharField(
        max_length=20,
        choices=[
            ("ambulatorial", "Ambulatorial"),
            ("internado", "Internado"),
            ("alta", "Alta"),
        ],
        default="ambulatorial",
    )
    internado_em = models.DateField(null=True, blank=True)
    alta_em = models.DateField(null=True, blank=True)
    alergias = models.TextField(blank=True)
    medicos_responsaveis = models.ManyToManyField(
        Medico, blank=True, related_name="pacientes"
    )
    enfermeiros_responsaveis = models.ManyToManyField(
        Enfermeiro, blank=True, related_name="pacientes"
    )

    class Meta:
        verbose_name = "Paciente"
        verbose_name_plural = "Pacientes"

    def __str__(self):
        return self.nome_completo


class Acompanhante(Pessoa):
    paciente_atendido = models.ForeignKey(
        Paciente,
        on_delete=models.PROTECT,
        related_name="acompanhantes",
        verbose_name="Paciente",
    )
    vinculo = models.CharField(max_length=80)
    contato_principal = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Acompanhante"
        verbose_name_plural = "Acompanhantes"

    def __str__(self):
        return f"{self.nome_completo} ({self.paciente_atendido.nome_completo})"


class User(AbstractUser):
    class Role(models.TextChoices):
        MEDICO = "medico", "Médico"
        ENFERMEIRO = "enfermeiro", "Enfermeiro"
        ATENDENTE = "atendente", "Atendente"
        SECRETARIO = "secretario", "Secretário"
        GERENTE = "gerente", "Gerente"

    role = models.CharField(
        max_length=12, choices=Role.choices, default=Role.GERENTE
    )
    pessoa = models.OneToOneField(
        Pessoa,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="conta",
    )

    class Meta:
        verbose_name = "Usuário"
        verbose_name_plural = "Usuários"

    def __str__(self):
        return self.username

    def clean(self):
        super().clean()
        required_professionals = {
            self.Role.MEDICO: Medico,
            self.Role.ENFERMEIRO: Enfermeiro,
            self.Role.ATENDENTE: Atendente,
        }
        professional_model = required_professionals.get(self.role)
        if professional_model and (
            self.pessoa_id is None
            or not professional_model.objects.filter(pk=self.pessoa_id).exists()
        ):
            raise ValidationError(
                {
                    "pessoa": (
                        f"Vincule esta conta a um cadastro de "
                        f"{self.get_role_display().lower()}."
                    )
                }
            )


class Consulta(models.Model):
    class Status(models.TextChoices):
        AGENDADA = "agendada", "Agendada"
        CONFIRMADA = "confirmada", "Confirmada"
        REALIZADA = "realizada", "Realizada"
        CANCELADA = "cancelada", "Cancelada"
        FALTOU = "faltou", "Paciente faltou"

    medico = models.ForeignKey(
        Medico, on_delete=models.PROTECT, related_name="consultas"
    )
    paciente = models.ForeignKey(
        Paciente, on_delete=models.PROTECT, related_name="consultas"
    )
    inicio = models.DateTimeField()
    duracao_minutos = models.PositiveSmallIntegerField(
        default=30, validators=[MinValueValidator(5), MaxValueValidator(240)]
    )
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.AGENDADA
    )
    motivo = models.CharField(max_length=240, blank=True)
    observacoes = models.TextField(blank=True)
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("inicio",)
        verbose_name = "Consulta"
        verbose_name_plural = "Consultas"
        constraints = [
            models.CheckConstraint(
                condition=Q(duracao_minutos__gte=5) & Q(duracao_minutos__lte=240),
                name="consulta_duracao_entre_5_e_240",
            )
        ]

    def __str__(self):
        return f"{self.inicio:%Y-%m-%d %H:%M} - {self.paciente}"


class TransacaoFinanceira(models.Model):
    class Tipo(models.TextChoices):
        RECEITA = "receita", "Receita"
        DESPESA = "despesa", "Despesa"

    paciente = models.ForeignKey(
        Paciente,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="transacoes",
    )
    tipo = models.CharField(max_length=8, choices=Tipo.choices)
    valor = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    descricao = models.CharField(max_length=240)
    ocorrido_em = models.DateTimeField()
    registrado_por = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="transacoes_registradas"
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-ocorrido_em",)
        verbose_name = "Lançamento financeiro"
        verbose_name_plural = "Lançamentos financeiros"
        constraints = [
            models.CheckConstraint(
                condition=Q(valor__gt=0), name="transacao_valor_positivo"
            )
        ]

    def __str__(self):
        return f"{self.get_tipo_display()}: {self.valor}"


class ReceitaMedica(models.Model):
    class Status(models.TextChoices):
        ATIVA = "ativa", "Ativa"
        ENCERRADA = "encerrada", "Encerrada"
        CANCELADA = "cancelada", "Cancelada"

    medico = models.ForeignKey(
        Medico, on_delete=models.PROTECT, related_name="receitas"
    )
    paciente = models.ForeignKey(
        Paciente, on_delete=models.PROTECT, related_name="receitas"
    )
    emitida_em = models.DateTimeField(auto_now_add=True)
    valida_ate = models.DateField(null=True, blank=True)
    medicamentos = models.TextField()
    orientacoes = models.TextField(blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.ATIVA
    )

    class Meta:
        ordering = ("-emitida_em",)
        verbose_name = "Receita médica"
        verbose_name_plural = "Receitas médicas"

    def __str__(self):
        return f"Receita de {self.paciente.nome_completo} - {self.emitida_em:%Y-%m-%d}"


class Exame(models.Model):
    class Status(models.TextChoices):
        SOLICITADO = "solicitado", "Solicitado"
        AGENDADO = "agendado", "Agendado"
        REALIZADO = "realizado", "Realizado"
        CANCELADO = "cancelado", "Cancelado"

    paciente = models.ForeignKey(
        Paciente, on_delete=models.PROTECT, related_name="exames"
    )
    solicitante = models.ForeignKey(
        Medico, on_delete=models.PROTECT, related_name="exames_solicitados"
    )
    nome = models.CharField(max_length=180)
    solicitado_em = models.DateTimeField(auto_now_add=True)
    agendado_para = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.SOLICITADO
    )
    resultado = models.TextField(blank=True)
    concluido_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-solicitado_em",)
        verbose_name = "Exame"
        verbose_name_plural = "Exames"

    def __str__(self):
        return f"{self.nome} - {self.paciente.nome_completo}"
