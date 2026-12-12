from datetime import datetime, timedelta, timezone

from django.test import TestCase
from rest_framework.test import APITestCase

from .models import (
    Acompanhante,
    Atendente,
    Consulta,
    Enfermeiro,
    Exame,
    Medico,
    Paciente,
    ReceitaMedica,
    User,
)


class ClinicApiTests(APITestCase):
    def setUp(self):
        self.manager = User.objects.create_user(
            username="gerente", password="Senha-forte-123", role=User.Role.GERENTE
        )
        self.secretary = User.objects.create_user(
            username="secretaria",
            password="Senha-forte-123",
            role=User.Role.SECRETARIO,
        )
        self.doctor = Medico.objects.create(
            nome_completo="Dra. Ana",
            crm="12345",
            uf_crm="DF",
            especialidade="Clínica geral",
        )
        self.doctor_user = User.objects.create_user(
            username="medica",
            password="Senha-forte-123",
            role=User.Role.MEDICO,
            pessoa=self.doctor,
        )
        self.patient = Paciente.objects.create(nome_completo="João da Silva")
        self.patient.medicos_responsaveis.add(self.doctor)

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_login_returns_access_and_refresh_tokens(self):
        response = self.client.post(
            "/api/auth/token/",
            {"username": "gerente", "password": "Senha-forte-123"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_invalid_api_login_returns_unauthorized_instead_of_server_error(self):
        response = self.client.post(
            "/api/auth/token/",
            {"username": "gerente", "password": "incorreta"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    def test_doctor_only_sees_assigned_patients_and_own_agenda(self):
        other_patient = Paciente.objects.create(nome_completo="Paciente privado")
        foreign_doctor = Medico.objects.create(
            nome_completo="Dr. Bruno",
            crm="54321",
            uf_crm="DF",
            especialidade="Pediatria",
        )
        Consulta.objects.create(
            medico=self.doctor,
            paciente=self.patient,
            inicio=datetime(2026, 12, 12, 9, tzinfo=timezone.utc),
        )
        Consulta.objects.create(
            medico=foreign_doctor,
            paciente=other_patient,
            inicio=datetime(2026, 12, 12, 10, tzinfo=timezone.utc),
        )
        self.authenticate(self.doctor_user)

        patients = self.client.get("/api/patients/")
        appointments = self.client.get("/api/appointments/")

        self.assertEqual(patients.status_code, 200)
        self.assertEqual([p["id"] for p in patients.data["results"]], [self.patient.pk])
        self.assertEqual(appointments.status_code, 200)
        self.assertEqual(len(appointments.data["results"]), 1)
        self.assertEqual(
            appointments.data["results"][0]["medico"], self.doctor.pk
        )

    def test_doctor_cannot_access_finances_or_other_doctors(self):
        self.authenticate(self.doctor_user)
        self.assertEqual(
            self.client.get("/api/financial-transactions/").status_code, 403
        )
        self.assertEqual(self.client.get("/api/doctors/").status_code, 403)

    def test_secretary_can_manage_schedule_and_finances_but_not_patients(self):
        self.authenticate(self.secretary)
        appointment_response = self.client.post(
            "/api/appointments/",
            {
                "medico": self.doctor.pk,
                "paciente": self.patient.pk,
                "inicio": "2026-12-20T12:00:00Z",
                "duracao_minutos": 30,
            },
            format="json",
        )
        finance_response = self.client.post(
            "/api/financial-transactions/",
            {
                "tipo": "receita",
                "valor": "25.00",
                "descricao": "Taxa de serviço",
                "ocorrido_em": "2026-12-20T12:00:00Z",
            },
            format="json",
        )

        self.assertEqual(appointment_response.status_code, 201)
        self.assertEqual(finance_response.status_code, 201)
        self.assertEqual(finance_response.data["registrado_por"], "secretaria")
        self.assertEqual(self.client.get("/api/patients/").status_code, 403)

    def test_overlapping_appointment_is_rejected(self):
        self.authenticate(self.secretary)
        start = datetime.now(timezone.utc) + timedelta(days=2)
        Consulta.objects.create(
            medico=self.doctor,
            paciente=self.patient,
            inicio=start,
            duracao_minutos=30,
        )
        response = self.client.post(
            "/api/appointments/",
            {
                "medico": self.doctor.pk,
                "paciente": self.patient.pk,
                "inicio": (start + timedelta(minutes=15)).isoformat(),
                "duracao_minutos": 30,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("consulta", str(response.data).lower())

    def test_user_api_is_read_only_for_managers(self):
        self.authenticate(self.manager)
        response = self.client.post(
            "/api/users/",
            {
                "username": "nova-conta",
                "password": "Senha-forte-456",
                "role": "secretario",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 405)

    def test_doctor_can_create_and_only_see_their_new_patient(self):
        self.authenticate(self.doctor_user)
        response = self.client.post(
            "/api/patients/",
            {"nome_completo": "Paciente novo", "diagnostico": "Acompanhamento"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            self.client.get("/api/patients/").data["count"],
            2,
        )

    def test_current_user_endpoint_requires_authentication_and_shows_role(self):
        self.assertEqual(self.client.get("/api/users/me/").status_code, 401)
        self.authenticate(self.doctor_user)
        response = self.client.get("/api/users/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["role"], User.Role.MEDICO)

    def test_manager_session_can_browse_api_root(self):
        self.client.force_login(self.manager)

        response = self.client.get("/api/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("patients", response.data)
        self.assertIn("exams", response.data)
        self.assertIn("prescriptions", response.data)

    def test_api_metadata_describes_field_types_and_input_limits(self):
        self.client.force_login(self.manager)

        response = self.client.options("/api/patients/")

        self.assertEqual(response.status_code, 200)
        fields = response.data["actions"]["POST"]
        self.assertEqual(fields["nome_completo"]["max_length"], 180)
        self.assertEqual(fields["cpf"]["max_length"], 14)
        self.assertEqual(fields["data_nascimento"]["type"], "date")
        self.assertEqual(fields["email"]["type"], "email")
        self.assertIn("allow_null", fields["data_nascimento"])
        appointment_fields = self.client.options("/api/appointments/").data[
            "actions"
        ]["POST"]
        self.assertEqual(appointment_fields["inicio"]["type"], "datetime")
        self.assertEqual(appointment_fields["duracao_minutos"]["min_value"], 5)
        self.assertEqual(appointment_fields["duracao_minutos"]["max_value"], 240)
        self.assertTrue(fields["enfermeiros_responsaveis"]["many"])

    def test_manager_can_assign_nurses_to_patients_from_the_portal(self):
        nurse = Enfermeiro.objects.create(
            nome_completo="Enfermeira Carla",
            coren="123456",
            uf_coren="DF",
        )
        self.authenticate(self.manager)

        options = self.client.get("/api/appointments/booking-options/")
        response = self.client.post(
            "/api/patients/",
            {
                "nome_completo": "Paciente com enfermeira",
                "enfermeiros_responsaveis": [nurse.pk],
            },
            format="json",
        )

        self.assertEqual(options.status_code, 200)
        self.assertEqual(
            options.data["nurses"],
            [{"id": nurse.pk, "nome_completo": nurse.nome_completo}],
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            list(
                Paciente.objects.get(pk=response.data["id"])
                .enfermeiros_responsaveis.values_list("pk", flat=True)
            ),
            [nurse.pk],
        )

    def test_schedule_options_expose_only_minimal_patient_data(self):
        self.authenticate(self.secretary)

        response = self.client.get("/api/appointments/booking-options/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["patients"],
            [{"id": self.patient.pk, "nome_completo": self.patient.nome_completo}],
        )
        self.assertEqual(
            response.data["doctors"],
            [{"id": self.doctor.pk, "nome_completo": self.doctor.nome_completo}],
        )

    def test_doctor_can_create_clinical_records_and_companions_for_assigned_patients(self):
        self.authenticate(self.doctor_user)

        prescription_response = self.client.post(
            "/api/prescriptions/",
            {
                "paciente": self.patient.pk,
                "medicamentos": "Medicamento de exemplo; usar conforme orientação.",
                "orientacoes": "Exemplo fictício.",
            },
            format="json",
        )
        exam_response = self.client.post(
            "/api/exams/",
            {
                "paciente": self.patient.pk,
                "nome": "Hemograma",
            },
            format="json",
        )
        companion_response = self.client.post(
            "/api/companions/",
            {
                "nome_completo": "Maria da Silva",
                "paciente": self.patient.pk,
                "vinculo": "Familiar",
                "contato_principal": True,
            },
            format="json",
        )

        self.assertEqual(prescription_response.status_code, 201)
        self.assertEqual(prescription_response.data["medico"], self.doctor.pk)
        self.assertEqual(exam_response.status_code, 201)
        self.assertEqual(exam_response.data["solicitante"], self.doctor.pk)
        self.assertEqual(companion_response.status_code, 201)
        self.assertEqual(companion_response.data["paciente"], self.patient.pk)
        self.assertEqual(ReceitaMedica.objects.count(), 1)
        self.assertEqual(Exame.objects.count(), 1)
        self.assertEqual(Acompanhante.objects.count(), 1)

    def test_doctor_reads_patient_prescriptions_and_own_or_patient_exams(self):
        other_doctor = Medico.objects.create(
            nome_completo="Dra. Beatriz",
            crm="67890",
            uf_crm="DF",
            especialidade="Pediatria",
        )
        other_patient = Paciente.objects.create(nome_completo="Paciente não atribuído")
        ReceitaMedica.objects.create(
            medico=other_doctor,
            paciente=self.patient,
            medicamentos="Prescrição do paciente atribuído",
        )
        ReceitaMedica.objects.create(
            medico=self.doctor,
            paciente=other_patient,
            medicamentos="Prescrição de paciente não atribuído",
        )
        patient_exam = Exame.objects.create(
            paciente=self.patient,
            solicitante=other_doctor,
            nome="Encaminhamento do paciente",
        )
        doctor_exam = Exame.objects.create(
            paciente=other_patient,
            solicitante=self.doctor,
            nome="Encaminhamento do médico",
        )
        unrelated_exam = Exame.objects.create(
            paciente=other_patient,
            solicitante=other_doctor,
            nome="Encaminhamento não relacionado",
        )
        self.authenticate(self.doctor_user)

        prescriptions = self.client.get("/api/prescriptions/")
        exams = self.client.get("/api/exams/")
        prescription_update = self.client.patch(
            f"/api/prescriptions/{prescriptions.data['results'][0]['id']}/",
            {"orientacoes": "Alteração não autorizada"},
            format="json",
        )
        patient_exam_update = self.client.patch(
            f"/api/exams/{patient_exam.pk}/",
            {"resultado": "Alteração não autorizada"},
            format="json",
        )

        self.assertEqual(prescriptions.status_code, 200)
        self.assertEqual(prescriptions.data["count"], 1)
        self.assertEqual(prescriptions.data["results"][0]["paciente"], self.patient.pk)
        self.assertEqual(exams.status_code, 200)
        self.assertEqual(
            {item["id"] for item in exams.data["results"]},
            {patient_exam.pk, doctor_exam.pk},
        )
        self.assertNotIn(
            unrelated_exam.pk,
            {item["id"] for item in exams.data["results"]},
        )
        self.assertEqual(prescription_update.status_code, 404)
        self.assertEqual(patient_exam_update.status_code, 404)

    def test_nurse_sees_only_assigned_patients_and_cannot_change_records(self):
        nurse = Enfermeiro.objects.create(
            nome_completo="Enfermeira Carla",
            coren="123456",
            uf_coren="DF",
            salario="4200.00",
        )
        nurse_user = User.objects.create_user(
            username="enfermeira",
            password="Senha-forte-123",
            role=User.Role.ENFERMEIRO,
            pessoa=nurse,
        )
        self.patient.enfermeiros_responsaveis.add(nurse)
        exam = Exame.objects.create(
            paciente=self.patient,
            solicitante=self.doctor,
            nome="Exame vinculado",
        )
        other_patient = Paciente.objects.create(nome_completo="Paciente não atribuído")
        self.authenticate(nurse_user)

        response = self.client.get("/api/patients/")
        exams_response = self.client.get("/api/exams/")
        update_response = self.client.patch(
            f"/api/exams/{exam.pk}/",
            {"resultado": "Não autorizado"},
            format="json",
        )
        create_response = self.client.post(
            "/api/patients/",
            {"nome_completo": "Cadastro não permitido"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.data["results"]], [self.patient.pk])
        self.assertNotIn(other_patient.pk, [item["id"] for item in response.data["results"]])
        self.assertEqual(exams_response.data["count"], 1)
        self.assertEqual(update_response.status_code, 403)
        self.assertEqual(create_response.status_code, 403)

    def test_attendant_can_manage_schedule_without_patient_or_finance_access(self):
        attendant = Atendente.objects.create(
            nome_completo="Atendente Paulo",
            setor="Recepção",
            turno=Atendente.Turno.MANHA,
            salario="2800.00",
        )
        attendant_user = User.objects.create_user(
            username="atendente",
            password="Senha-forte-123",
            role=User.Role.ATENDENTE,
            pessoa=attendant,
        )
        self.authenticate(attendant_user)

        appointment_response = self.client.post(
            "/api/appointments/",
            {
                "medico": self.doctor.pk,
                "paciente": self.patient.pk,
                "inicio": "2027-01-20T12:00:00Z",
                "duracao_minutos": 30,
            },
            format="json",
        )

        self.assertEqual(appointment_response.status_code, 201)
        self.assertEqual(self.client.get("/api/patients/").status_code, 403)
        self.assertEqual(self.client.get("/api/financial-transactions/").status_code, 403)


class ManagerAdminTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user(
            username="gerente-admin",
            password="Senha-forte-123",
            role=User.Role.GERENTE,
            is_staff=True,
        )

    def test_homepage_provides_working_site_and_api_links(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cuidado organizado.")
        self.assertContains(response, "href=\"/portal/\"")
        self.assertContains(response, "/static/api/home.css")
        portal = self.client.get("/portal/")
        self.assertEqual(portal.status_code, 200)
        self.assertContains(portal, 'id="login-form"')
        self.assertContains(portal, 'href="/api/"')

    def test_invalid_admin_login_returns_login_page_with_failure_alert(self):
        response = self.client.post(
            "/admin/login/",
            {
                "username": "gerente-admin",
                "password": "senha-incorreta",
                "next": "/admin/",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "window.alert")
        self.assertContains(response, "Usuário ou senha inválidos.")
        self.assertNotContains(response, "conta de equipe")

    def test_only_managers_can_sign_in_to_admin(self):
        secretary = User.objects.create_user(
            username="secretario-admin",
            password="Senha-forte-123",
            role=User.Role.SECRETARIO,
            is_staff=True,
        )
        response = self.client.post(
            "/admin/login/",
            {
                "username": secretary.username,
                "password": "Senha-forte-123",
                "next": "/admin/",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Usuário ou senha inválidos.")

        response = self.client.post(
            "/admin/login/",
            {
                "username": self.manager.username,
                "password": "Senha-forte-123",
                "next": "/admin/",
            },
        )
        self.assertEqual(response.status_code, 302)

    def test_manager_can_register_users_only_in_admin(self):
        self.client.force_login(self.manager)
        response = self.client.post(
            "/admin/api/user/add/",
            {
                "username": "nova-secretaria",
                "first_name": "Nova",
                "last_name": "Secretária",
                "email": "secretaria@example.test",
                "role": User.Role.SECRETARIO,
                "password1": "Senha-forte-456",
                "password2": "Senha-forte-456",
            },
        )
        self.assertEqual(response.status_code, 302)
        secretary = User.objects.get(username="nova-secretaria")
        self.assertEqual(secretary.role, User.Role.SECRETARIO)
        self.assertFalse(secretary.is_staff)

    def test_admin_manager_account_is_enabled_but_not_superuser(self):
        self.client.force_login(self.manager)
        response = self.client.post(
            "/admin/api/user/add/",
            {
                "username": "novo-gerente",
                "role": User.Role.GERENTE,
                "password1": "Senha-forte-789",
                "password2": "Senha-forte-789",
            },
        )
        self.assertEqual(response.status_code, 302)
        manager = User.objects.get(username="novo-gerente")
        self.assertTrue(manager.is_staff)
        self.assertFalse(manager.is_superuser)

    def test_admin_requires_explicit_role_for_new_account(self):
        self.client.force_login(self.manager)
        response = self.client.post(
            "/admin/api/user/add/",
            {
                "username": "sem-papel",
                "password1": "Senha-forte-789",
                "password2": "Senha-forte-789",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="sem-papel").exists())

    def test_admin_hides_generic_people_and_shows_employee_salary_and_examples(self):
        self.client.force_login(self.manager)

        self.assertEqual(self.client.get("/admin/api/pessoa/add/").status_code, 404)
        patient_form = self.client.get("/admin/api/paciente/add/")
        employee_form = self.client.get("/admin/api/atendente/add/")
        appointment_form = self.client.get("/admin/api/consulta/add/")

        self.assertEqual(patient_form.status_code, 200)
        self.assertContains(patient_form, 'placeholder="000.000.000-00"')
        self.assertContains(patient_form, 'placeholder="(00) 00000-0000"')
        self.assertContains(patient_form, 'name="data_nascimento"')
        self.assertContains(patient_form, 'type="date"')
        self.assertEqual(employee_form.status_code, 200)
        self.assertContains(employee_form, 'name="salario"')
        self.assertEqual(appointment_form.status_code, 200)
        self.assertContains(appointment_form, 'name="inicio"')
        self.assertContains(appointment_form, 'type="datetime-local"')

    def test_admin_user_form_exposes_groups_and_direct_permissions(self):
        self.client.force_login(self.manager)

        response = self.client.get("/admin/api/user/add/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="groups"')
        self.assertContains(response, 'name="user_permissions"')

    def test_admin_requires_employee_accounts_to_match_their_professional_record(self):
        nurse = Enfermeiro.objects.create(
            nome_completo="Enfermeira da recepção",
            coren="987654",
            uf_coren="DF",
        )
        doctor = Medico.objects.create(
            nome_completo="Médico para validação",
            crm="67890",
            uf_crm="DF",
            especialidade="Clínica geral",
        )
        self.client.force_login(self.manager)
        valid_response = self.client.post(
            "/admin/api/user/add/",
            {
                "username": "conta-enfermeira",
                "role": User.Role.ENFERMEIRO,
                "pessoa": nurse.pk,
                "password1": "Senha-forte-456",
                "password2": "Senha-forte-456",
            },
        )
        invalid_response = self.client.post(
            "/admin/api/user/add/",
            {
                "username": "conta-enfermeira-invalida",
                "role": User.Role.ENFERMEIRO,
                "pessoa": doctor.pk,
                "password1": "Senha-forte-789",
                "password2": "Senha-forte-789",
            },
        )

        self.assertEqual(valid_response.status_code, 302)
        self.assertEqual(
            User.objects.get(username="conta-enfermeira").pessoa_id, nurse.pk
        )
        self.assertEqual(invalid_response.status_code, 200)
        self.assertFalse(
            User.objects.filter(username="conta-enfermeira-invalida").exists()
        )
