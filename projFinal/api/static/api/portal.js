(() => {
    const apiBase = document.getElementById("portal-app").dataset.apiBase;
    const tokenKeys = {
        access: "clinic-portal.access",
        refresh: "clinic-portal.refresh",
    };
    const roleLabels = {
        gerente: "Gerente",
        medico: "Médico",
        enfermeiro: "Enfermeiro",
        atendente: "Atendente",
        secretario: "Secretário",
    };
    const resources = [
        {
            key: "patients",
            label: "Pacientes",
            endpoint: "patients/",
            description: "Cadastros e informações clínicas no seu escopo.",
            roles: ["gerente", "medico", "enfermeiro"],
            writeRoles: ["gerente", "medico"],
            columns: [
                ["nome_completo", "Paciente"],
                ["cpf", "CPF"],
                ["telefone", "Telefone"],
                ["situacao_internacao", "Situação"],
            ],
        },
        {
            key: "appointments",
            label: "Agenda",
            endpoint: "appointments/",
            description: "Consultas e horários de atendimento.",
            roles: ["gerente", "medico", "enfermeiro", "atendente", "secretario"],
            writeRoles: ["gerente", "atendente", "secretario"],
            columns: [
                ["inicio", "Data e horário"],
                ["medico_nome", "Médico"],
                ["paciente_nome", "Paciente"],
                ["status", "Situação"],
                ["motivo", "Motivo"],
            ],
        },
        {
            key: "companions",
            label: "Acompanhantes",
            endpoint: "companions/",
            description: "Contatos vinculados aos pacientes.",
            roles: ["gerente", "medico", "enfermeiro"],
            writeRoles: ["gerente", "medico"],
            columns: [
                ["nome_completo", "Nome"],
                ["paciente", "Paciente (ID)"],
                ["vinculo", "Vínculo"],
                ["telefone", "Telefone"],
            ],
        },
        {
            key: "prescriptions",
            label: "Receitas médicas",
            endpoint: "prescriptions/",
            description: "Prescrições emitidas para pacientes autorizados.",
            roles: ["gerente", "medico", "enfermeiro"],
            writeRoles: ["gerente", "medico"],
            columns: [
                ["emitida_em", "Emitida em"],
                ["paciente_nome", "Paciente"],
                ["medico_nome", "Médico"],
                ["status", "Situação"],
            ],
        },
        {
            key: "exams",
            label: "Exames",
            endpoint: "exams/",
            description: "Solicitações, agendamentos e resultados.",
            roles: ["gerente", "medico", "enfermeiro"],
            writeRoles: ["gerente", "medico"],
            columns: [
                ["nome", "Exame"],
                ["paciente_nome", "Paciente"],
                ["solicitante_nome", "Solicitante"],
                ["agendado_para", "Agendado para"],
                ["status", "Situação"],
            ],
        },
        {
            key: "financial-transactions",
            label: "Financeiro",
            endpoint: "financial-transactions/",
            description: "Receitas e despesas financeiras.",
            roles: ["gerente", "secretario"],
            writeRoles: ["gerente", "secretario"],
            columns: [
                ["ocorrido_em", "Data"],
                ["tipo", "Tipo"],
                ["descricao", "Descrição"],
                ["valor", "Valor"],
                ["registrado_por", "Registrado por"],
            ],
        },
        {
            key: "doctors",
            label: "Médicos",
            endpoint: "doctors/",
            description: "Cadastro profissional, especialidade e licença.",
            roles: ["gerente"],
            writeRoles: ["gerente"],
            columns: [
                ["nome_completo", "Nome"],
                ["crm", "CRM"],
                ["especialidade", "Especialidade"],
                ["salario", "Salário"],
                ["ativo", "Ativo"],
            ],
        },
        {
            key: "nurses",
            label: "Enfermeiros",
            endpoint: "nurses/",
            description: "Cadastro profissional e vínculo com pacientes.",
            roles: ["gerente"],
            writeRoles: ["gerente"],
            columns: [
                ["nome_completo", "Nome"],
                ["coren", "COREN"],
                ["especialidade", "Especialidade"],
                ["salario", "Salário"],
                ["ativo", "Ativo"],
            ],
        },
        {
            key: "attendants",
            label: "Atendentes",
            endpoint: "attendants/",
            description: "Cadastro profissional e informações de trabalho.",
            roles: ["gerente"],
            writeRoles: ["gerente"],
            columns: [
                ["nome_completo", "Nome"],
                ["setor", "Setor"],
                ["turno", "Turno"],
                ["salario", "Salário"],
                ["ativo", "Ativo"],
            ],
        },
        {
            key: "users",
            label: "Usuários",
            endpoint: "users/",
            description: "Contas cadastradas. A criação e edição permanecem no Admin.",
            roles: ["gerente"],
            writeRoles: [],
            columns: [
                ["username", "Usuário"],
                ["email", "E-mail"],
                ["role", "Papel"],
                ["is_active", "Ativo"],
            ],
        },
    ];
    const relationFields = {
        paciente: "patients",
        paciente_atendido: "patients",
        medico: "doctors",
        solicitante: "doctors",
        enfermeiros_responsaveis: "nurses",
    };
    const longTextFields = new Set([
        "alergias",
        "diagnostico",
        "endereco",
        "medicamentos",
        "observacoes",
        "orientacoes",
        "resultado",
    ]);
    const state = {
        accessToken: sessionStorage.getItem(tokenKeys.access),
        refreshToken: sessionStorage.getItem(tokenKeys.refresh),
        user: null,
        resource: null,
        rows: [],
        next: null,
        previous: null,
        options: null,
        metadata: new Map(),
        currentFields: {},
    };

    const elements = {
        loginView: document.getElementById("login-view"),
        loginForm: document.getElementById("login-form"),
        loginMessage: document.getElementById("login-message"),
        workspace: document.getElementById("workspace"),
        account: document.getElementById("portal-account"),
        accountName: document.getElementById("account-name"),
        accountRole: document.getElementById("account-role"),
        overview: document.getElementById("overview-view"),
        overviewName: document.getElementById("overview-name"),
        overviewCopy: document.getElementById("overview-copy"),
        overviewGrid: document.getElementById("overview-grid"),
        resourceNav: document.getElementById("resource-nav"),
        adminLink: document.getElementById("admin-link"),
        workspaceTitle: document.getElementById("workspace-title"),
        resourceView: document.getElementById("resource-view"),
        resourceTitle: document.getElementById("resource-title"),
        resourceDescription: document.getElementById("resource-description"),
        createButton: document.getElementById("create-button"),
        tableHead: document.getElementById("table-head"),
        tableBody: document.getElementById("table-body"),
        tableSearch: document.getElementById("table-search"),
        recordCount: document.getElementById("record-count"),
        previousPage: document.getElementById("previous-page"),
        nextPage: document.getElementById("next-page"),
        message: document.getElementById("portal-message"),
        modal: document.getElementById("record-modal"),
        modalTitle: document.getElementById("modal-title"),
        recordForm: document.getElementById("record-form"),
        recordFields: document.getElementById("record-fields"),
        recordMessage: document.getElementById("record-message"),
    };

    function showMessage(element, message, isError = false) {
        element.textContent = message;
        element.classList.toggle("is-error", isError);
        element.hidden = !message;
    }

    function clearTokens() {
        state.accessToken = null;
        state.refreshToken = null;
        sessionStorage.removeItem(tokenKeys.access);
        sessionStorage.removeItem(tokenKeys.refresh);
    }

    function saveTokens(tokens) {
        state.accessToken = tokens.access;
        state.refreshToken = tokens.refresh || state.refreshToken;
        sessionStorage.setItem(tokenKeys.access, state.accessToken);
        if (state.refreshToken) {
            sessionStorage.setItem(tokenKeys.refresh, state.refreshToken);
        }
    }

    async function refreshAccessToken() {
        if (!state.refreshToken) {
            throw new Error("Sua sessão expirou. Entre novamente.");
        }
        const response = await fetch(`${apiBase}auth/token/refresh/`, {
            method: "POST",
            headers: { "Content-Type": "application/json", Accept: "application/json" },
            body: JSON.stringify({ refresh: state.refreshToken }),
        });
        const tokens = await response.json();
        if (!response.ok || !tokens.access) {
            clearTokens();
            showLogin();
            throw new Error("Sua sessão expirou. Entre novamente.");
        }
        saveTokens(tokens);
    }

    function errorText(data, fallback) {
        if (!data) {
            return fallback;
        }
        if (typeof data.detail === "string") {
            return data.detail;
        }
        return Object.entries(data)
            .map(([field, messages]) => {
                const text = Array.isArray(messages) ? messages.join(" ") : String(messages);
                return `${field}: ${text}`;
            })
            .join(" ");
    }

    async function apiRequest(path, options = {}, canRefresh = true) {
        const url = new URL(path.startsWith("http") ? path : `${apiBase}${path}`, location.origin);
        if (url.origin !== location.origin) {
            throw new Error("A API deve ser acessada pelo mesmo site.");
        }
        const headers = new Headers(options.headers || {});
        headers.set("Accept", "application/json");
        if (state.accessToken) {
            headers.set("Authorization", `Bearer ${state.accessToken}`);
        }
        if (options.body !== undefined) {
            headers.set("Content-Type", "application/json");
        }
        let response = await fetch(url, { ...options, headers });
        if (response.status === 401 && canRefresh && state.refreshToken) {
            await refreshAccessToken();
            return apiRequest(path, options, false);
        }
        if (response.status === 401 && state.accessToken) {
            clearTokens();
            showLogin();
            throw new Error("Sua sessão expirou. Entre novamente.");
        }
        const raw = await response.text();
        let data = null;
        if (raw) {
            try {
                data = JSON.parse(raw);
            } catch {
                data = { detail: raw };
            }
        }
        if (!response.ok) {
            throw new Error(errorText(data, `Falha na API (${response.status}).`));
        }
        return data;
    }

    function showLogin() {
        state.user = null;
        elements.workspace.hidden = true;
        elements.account.hidden = true;
        elements.loginView.hidden = false;
    }

    function allowedResources() {
        return resources.filter((resource) => resource.roles.includes(state.user.role));
    }

    function canWrite(resource) {
        return resource.writeRoles.includes(state.user.role);
    }

    function renderNavigation() {
        elements.resourceNav.replaceChildren();
        allowedResources().forEach((resource) => {
            const button = document.createElement("button");
            button.className = "nav-item";
            button.dataset.resource = resource.key;
            button.textContent = resource.label;
            elements.resourceNav.append(button);
        });
        elements.adminLink.hidden = state.user.role !== "gerente";
    }

    function renderOverviewCards(counts = {}) {
        elements.overviewGrid.replaceChildren();
        allowedResources().forEach((resource) => {
            const card = document.createElement("button");
            card.className = "overview-tile";
            card.dataset.resource = resource.key;
            const count = counts[resource.key];
            card.innerHTML = `<span>${escapeHtml(resource.label)}</span><strong>${count ?? "—"}</strong><small>Abrir registros</small>`;
            elements.overviewGrid.append(card);
        });
    }

    async function loadOverview() {
        showMessage(elements.message, "Carregando informações…");
        const counts = {};
        const results = await Promise.allSettled(
            allowedResources().map(async (resource) => {
                const response = await apiRequest(resource.endpoint);
                counts[resource.key] = response.count ?? response.length ?? 0;
            }),
        );
        const failed = results
            .map((result, index) => ({ result, resource: allowedResources()[index] }))
            .filter(({ result }) => result.status === "rejected");
        renderOverviewCards(counts);
        showMessage(
            elements.message,
            failed.length
                ? `Falha ao carregar ${failed.map(({ resource, result }) => `${resource.label}: ${result.reason.message}`).join("; ")}`
                : "",
            failed.length > 0,
        );
    }

    async function enterWorkspace(user) {
        state.user = user;
        elements.loginView.hidden = true;
        elements.workspace.hidden = false;
        elements.account.hidden = false;
        elements.accountName.textContent =
            [user.first_name, user.last_name].filter(Boolean).join(" ") || user.username;
        elements.accountRole.textContent = roleLabels[user.role] || user.role;
        elements.overviewName.textContent = elements.accountName.textContent;
        elements.overviewCopy.textContent =
            `Seu acesso está configurado como ${roleLabels[user.role] || user.role}.`;
        elements.workspaceTitle.textContent = "Visão geral";
        elements.overview.hidden = false;
        elements.resourceView.hidden = true;
        renderNavigation();
        await loadOverview();
    }

    async function authenticate(username, password) {
        const response = await fetch(`${apiBase}auth/token/`, {
            method: "POST",
            headers: { "Content-Type": "application/json", Accept: "application/json" },
            body: JSON.stringify({ username, password }),
        });
        const tokens = await response.json();
        if (!response.ok) {
            throw new Error("Usuário ou senha inválidos.");
        }
        saveTokens(tokens);
        const user = await apiRequest("users/me/");
        await enterWorkspace(user);
    }

    function escapeHtml(value) {
        return String(value ?? "").replace(/[&<>"']/g, (character) => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;",
        })[character]);
    }

    function displayValue(key, value, row) {
        if (key === "paciente" && row.paciente_nome) {
            return row.paciente_nome;
        }
        if (value === null || value === undefined || value === "") {
            return "—";
        }
        if (typeof value === "boolean") {
            return value ? "Sim" : "Não";
        }
        if (key === "valor" || key === "salario") {
            return new Intl.NumberFormat("pt-BR", {
                style: "currency",
                currency: "BRL",
            }).format(Number(value));
        }
        if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}T/.test(value)) {
            return new Date(value).toLocaleString("pt-BR");
        }
        if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value)) {
            return new Date(`${value}T12:00:00`).toLocaleDateString("pt-BR");
        }
        if (typeof value === "string" && value.includes("_")) {
            return value.replaceAll("_", " ");
        }
        return value;
    }

    function filteredRows() {
        const query = elements.tableSearch.value.trim().toLocaleLowerCase("pt-BR");
        if (!query) {
            return state.rows;
        }
        return state.rows.filter((row) =>
            Object.values(row).some((value) =>
                String(value ?? "").toLocaleLowerCase("pt-BR").includes(query),
            ),
        );
    }

    function renderRows() {
        const resource = state.resource;
        const columns = resource.columns;
        elements.tableHead.innerHTML =
            `<tr>${columns.map(([, label]) => `<th scope="col">${escapeHtml(label)}</th>`).join("")}` +
            `${canWrite(resource) ? "<th scope=\"col\">Ações</th>" : ""}</tr>`;
        const rows = filteredRows();
        elements.tableBody.replaceChildren();
        rows.forEach((row) => {
            const tr = document.createElement("tr");
            tr.innerHTML = columns
                .map(([key]) => `<td>${escapeHtml(displayValue(key, row[key], row))}</td>`)
                .join("");
            if (canWrite(resource)) {
                const actions = document.createElement("td");
                actions.className = "row-actions";
                actions.innerHTML =
                    `<button class="text-button" data-edit="${row.id}" type="button">Editar</button>` +
                    `<button class="text-button text-danger" data-delete="${row.id}" type="button">Excluir</button>`;
                tr.append(actions);
            }
            elements.tableBody.append(tr);
        });
        if (!rows.length) {
            const empty = document.createElement("tr");
            empty.innerHTML = `<td class="empty-cell" colspan="${columns.length + (canWrite(resource) ? 1 : 0)}">Nenhum registro encontrado nesta página.</td>`;
            elements.tableBody.append(empty);
        }
    }

    async function loadResource(key, pageUrl = null) {
        const resource = resources.find((item) => item.key === key);
        if (!resource || !resource.roles.includes(state.user.role)) {
            showMessage(elements.message, "Você não tem permissão para acessar esta área.", true);
            return;
        }
        state.resource = resource;
        elements.overview.hidden = true;
        elements.resourceView.hidden = false;
        elements.resourceTitle.textContent = resource.label;
        elements.workspaceTitle.textContent = resource.label;
        elements.resourceDescription.textContent = resource.description;
        elements.createButton.hidden = !canWrite(resource);
        elements.tableBody.innerHTML = `<tr><td class="empty-cell" colspan="${resource.columns.length + 1}">Carregando…</td></tr>`;
        elements.tableSearch.value = "";
        showMessage(elements.message, "");
        try {
            const data = await apiRequest(pageUrl || resource.endpoint);
            state.rows = Array.isArray(data) ? data : data.results || [];
            state.next = Array.isArray(data) ? null : data.next;
            state.previous = Array.isArray(data) ? null : data.previous;
            elements.recordCount.textContent = `${data.count ?? state.rows.length} registro(s)`;
            elements.previousPage.disabled = !state.previous;
            elements.nextPage.disabled = !state.next;
            renderRows();
        } catch (error) {
            showMessage(elements.message, error.message, true);
            elements.tableBody.replaceChildren();
        }
    }

    async function getMetadata(resource) {
        if (state.metadata.has(resource.key)) {
            return state.metadata.get(resource.key);
        }
        const data = await apiRequest(resource.endpoint, { method: "OPTIONS" });
        const fields = data.actions?.POST || data.actions?.PUT;
        if (!fields) {
            throw new Error("A API não forneceu os campos deste formulário.");
        }
        state.metadata.set(resource.key, fields);
        return fields;
    }

    async function getOptions() {
        if (!state.options) {
            state.options = await apiRequest("appointments/booking-options/");
        }
        return state.options;
    }

    function inputType(fieldName, field) {
        if (field.type === "email") {
            return "email";
        }
        if (field.type === "date") {
            return "date";
        }
        if (field.type === "datetime") {
            return "datetime-local";
        }
        if (field.type === "integer" || field.type === "decimal" || field.type === "float") {
            return "number";
        }
        if (fieldName === "telefone") {
            return "tel";
        }
        return "text";
    }

    function valueForInput(field, value) {
        if (value === null || value === undefined) {
            return "";
        }
        if (field.type === "datetime" && value) {
            const date = new Date(value);
            const offset = date.getTimezoneOffset();
            return new Date(date.getTime() - offset * 60000).toISOString().slice(0, 16);
        }
        if (field.type === "date" && typeof value === "string") {
            return value.slice(0, 10);
        }
        return value;
    }

    function addValidationAttributes(input, name, field) {
        if (field.required) {
            input.required = true;
        }
        if (field.max_length !== undefined) {
            input.maxLength = field.max_length;
        }
        if (field.min_length !== undefined) {
            input.minLength = field.min_length;
        }
        if (field.min_value !== undefined) {
            input.min = field.min_value;
        }
        if (field.max_value !== undefined) {
            input.max = field.max_value;
        } else if (field.max_digits && field.decimal_places !== undefined) {
            const integerDigits = field.max_digits - field.decimal_places;
            const maximum =
                10 ** integerDigits - 10 ** (-field.decimal_places);
            input.max = maximum.toFixed(field.decimal_places);
        }
        if (field.type === "integer") {
            input.step = "1";
        } else if (field.type === "decimal" || field.type === "float") {
            input.step = String(10 ** -(field.decimal_places ?? 2));
        }
        if (name === "cpf") {
            input.inputMode = "numeric";
            input.placeholder = "000.000.000-00";
        } else if (name === "telefone") {
            input.inputMode = "tel";
            input.placeholder = "(00) 00000-0000";
        } else if (name === "email") {
            input.placeholder = "nome@exemplo.com";
        }
    }

    function fieldIsRequired(name, field, resource) {
        if (field.required) {
            return true;
        }
        if (
            state.user.role === "gerente" &&
            resource.key === "prescriptions" &&
            name === "medico"
        ) {
            return true;
        }
        return (
            state.user.role === "gerente" &&
            resource.key === "exams" &&
            name === "solicitante"
        );
    }

    async function createField(name, field, record) {
        const wrapper = document.createElement("label");
        wrapper.className = "form-field";
        const caption = document.createElement("span");
        caption.textContent = field.label || name;
        wrapper.append(caption);

        if (field.type === "boolean") {
            wrapper.classList.add("checkbox-field");
            const input = document.createElement("input");
            input.type = "checkbox";
            input.name = name;
            input.checked = Boolean(record?.[name] ?? field.default);
            wrapper.append(input);
            return wrapper;
        }

        let input;
        const relation = relationFields[name];
        if (field.type === "choice" || relation) {
            input = document.createElement("select");
            input.name = name;
            input.multiple = Boolean(field.many);
            if (input.multiple) {
                input.size = 5;
                input.className = "form-multiselect";
            }
            const required = fieldIsRequired(name, field, state.resource);
            const optional = field.allow_null && !required && !input.multiple;
            if (optional) {
                const empty = document.createElement("option");
                empty.value = "";
                empty.textContent = "Selecione…";
                input.append(empty);
            }
            let choices = field.choices || [];
            if (relation) {
                const options = await getOptions();
                choices = (options[relation] || []).map((item) => ({
                    value: item.id,
                    display_name: item.nome_completo,
                }));
            }
            choices.forEach((choice) => {
                const option = document.createElement("option");
                option.value = choice.value;
                option.textContent = choice.display_name;
                const currentValue = record?.[name];
                option.selected = input.multiple
                    ? (currentValue || []).map(String).includes(String(choice.value))
                    : String(
                          currentValue ?? field.default ?? choices[0]?.value ?? "",
                      ) === String(choice.value);
                input.append(option);
            });
        } else if (longTextFields.has(name)) {
            input = document.createElement("textarea");
            input.name = name;
            input.rows = 3;
            input.value = record?.[name] ?? "";
        } else {
            input = document.createElement("input");
            input.type = inputType(name, field);
            input.name = name;
            input.value = valueForInput(field, record?.[name]);
        }
        if (fieldIsRequired(name, field, state.resource)) {
            input.required = true;
        }
        addValidationAttributes(input, name, field);
        wrapper.append(input);
        if (field.max_length !== undefined) {
            const hint = document.createElement("small");
            hint.textContent = `Até ${field.max_length} caracteres.`;
            wrapper.append(hint);
        }
        return wrapper;
    }

    async function openEditor(record = null) {
        const resource = state.resource;
        elements.recordFields.replaceChildren();
        showMessage(elements.recordMessage, "");
        elements.modalTitle.textContent = record ? `Editar ${resource.label}` : `Novo registro: ${resource.label}`;
        elements.modal.hidden = false;
        document.body.classList.add("modal-open");
        try {
            const metadata = await getMetadata(resource);
            state.currentFields = metadata;
            for (const [name, field] of Object.entries(metadata)) {
                if (field.read_only || name === "id" || name.endsWith("_nome")) {
                    continue;
                }
                elements.recordFields.append(await createField(name, field, record));
            }
            elements.recordForm.dataset.recordId = record?.id || "";
            elements.recordFields.querySelector("input, select, textarea")?.focus();
        } catch (error) {
            showMessage(elements.recordMessage, error.message, true);
        }
    }

    function closeEditor() {
        elements.modal.hidden = true;
        document.body.classList.remove("modal-open");
        elements.recordForm.reset();
    }

    function valueForSubmission(input) {
        if (input.type === "checkbox") {
            return input.checked;
        }
        if (input.tagName === "SELECT" && input.multiple) {
            return Array.from(input.selectedOptions, (option) => Number(option.value));
        }
        if (input.value === "") {
            const field = state.currentFields[input.name];
            if (field.allow_null) {
                return null;
            }
            if (field.default !== undefined) {
                return field.default;
            }
            if (field.allow_blank) {
                return "";
            }
            return undefined;
        }
        return input.value;
    }

    async function saveRecord(event) {
        event.preventDefault();
        if (!elements.recordForm.reportValidity()) {
            return;
        }
        const body = {};
        for (const input of elements.recordForm.querySelectorAll("[name]")) {
            const value = valueForSubmission(input);
            if (value !== undefined) {
                body[input.name] = value;
            }
        }
        const id = elements.recordForm.dataset.recordId;
        const url = `${state.resource.endpoint}${id ? `${id}/` : ""}`;
        const method = id ? "PATCH" : "POST";
        const submit = document.getElementById("save-record");
        submit.disabled = true;
        try {
            await apiRequest(url, { method, body: JSON.stringify(body) });
            closeEditor();
            showMessage(elements.message, "Registro salvo.");
            await loadResource(state.resource.key);
        } catch (error) {
            showMessage(elements.recordMessage, error.message, true);
        } finally {
            submit.disabled = false;
        }
    }

    async function deleteRecord(id) {
        if (!window.confirm("Deseja realmente excluir este registro?")) {
            return;
        }
        try {
            await apiRequest(`${state.resource.endpoint}${id}/`, { method: "DELETE" });
            showMessage(elements.message, "Registro excluído.");
            await loadResource(state.resource.key);
        } catch (error) {
            showMessage(elements.message, error.message, true);
        }
    }

    function logout() {
        clearTokens();
        state.metadata.clear();
        state.options = null;
        elements.loginForm.reset();
        showMessage(elements.loginMessage, "");
        showLogin();
    }

    elements.loginForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (!elements.loginForm.reportValidity()) {
            return;
        }
        const submit = elements.loginForm.querySelector("button[type=submit]");
        submit.disabled = true;
        showMessage(elements.loginMessage, "");
        const formData = new FormData(elements.loginForm);
        try {
            await authenticate(formData.get("username"), formData.get("password"));
        } catch (error) {
            showMessage(elements.loginMessage, error.message, true);
        } finally {
            submit.disabled = false;
        }
    });

    elements.resourceNav.addEventListener("click", (event) => {
        const button = event.target.closest("[data-resource]");
        if (button) {
            loadResource(button.dataset.resource);
        }
    });
    elements.overviewGrid.addEventListener("click", (event) => {
        const button = event.target.closest("[data-resource]");
        if (button) {
            loadResource(button.dataset.resource);
        }
    });
    elements.createButton.addEventListener("click", () => openEditor());
    elements.tableBody.addEventListener("click", (event) => {
        const edit = event.target.closest("[data-edit]");
        const remove = event.target.closest("[data-delete]");
        if (edit) {
            const record = state.rows.find((row) => String(row.id) === edit.dataset.edit);
            if (record) {
                openEditor(record);
            }
        } else if (remove) {
            deleteRecord(remove.dataset.delete);
        }
    });
    elements.tableSearch.addEventListener("input", renderRows);
    elements.previousPage.addEventListener("click", () => {
        if (state.previous) {
            loadResource(state.resource.key, state.previous);
        }
    });
    elements.nextPage.addEventListener("click", () => {
        if (state.next) {
            loadResource(state.resource.key, state.next);
        }
    });
    elements.recordForm.addEventListener("submit", saveRecord);
    document.getElementById("close-modal").addEventListener("click", closeEditor);
    document.getElementById("cancel-modal").addEventListener("click", closeEditor);
    document.getElementById("logout-button").addEventListener("click", logout);
    elements.modal.addEventListener("click", (event) => {
        if (event.target === elements.modal) {
            closeEditor();
        }
    });

    if (state.accessToken) {
        apiRequest("users/me/")
            .then(enterWorkspace)
            .catch((error) => {
                clearTokens();
                showLogin();
                showMessage(elements.loginMessage, error.message, true);
            });
    }
})();
