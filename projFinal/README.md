# API do posto de saúde

Backend e site local para acompanhamento de pacientes em um posto de saúde. A página inicial em `/` apresenta o sistema; o aplicativo operacional fica em `/portal/` e usa a API REST sob `/api/`, com autenticação JWT e ações limitadas pelo papel do usuário. O painel `/admin/` é exclusivo para gerentes e usado para administrar contas.

Para instruções de uso, exemplos PowerShell, permissões e limites da interface web, consulte o [Guia de uso](./GUIA_DE_USO.md).

## Executar localmente

Na pasta `projFinal`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

No Windows, se for executar com `py manage.py`, instale as dependências nesse mesmo interpretador usando `py -m pip install -r requirements.txt`. Se ativar o ambiente virtual acima, use `python manage.py` em vez de `py manage.py`, para não alternar entre interpretadores.

O superusuário é criado com o papel de gerente. Para implantação, defina `DJANGO_SECRET_KEY` com uma chave secreta própria, `DJANGO_DEBUG=false` e `DJANGO_ALLOWED_HOSTS` com os hosts permitidos. O valor de desenvolvimento da chave não é apropriado para produção. O SQLite configurado é indicado apenas para desenvolvimento; use um banco gerenciado e backups protegidos em produção.

## Autenticação e papéis

- `POST /api/auth/token/` recebe `username` e `password`; retorna `access` e `refresh`.
- `POST /api/auth/token/refresh/` recebe `refresh` e retorna um novo `access`.
- Envie `Authorization: Bearer <access>` nas rotas protegidas.
- O portal web autentica com JWT, exibe os recursos do papel logado e gera formulários usando os limites e tipos declarados pelos serializers.
- Gerentes têm acesso integral. Somente gerentes podem criar contas, pela aba **Usuários** do `/admin/`, e administrar profissionais.
- Médicos consultam apenas sua agenda e pacientes associados a eles. Também podem ler receitas de seus pacientes e encaminhamentos solicitados por eles ou vinculados a seus pacientes. Ao criarem um paciente ou ao agendarem uma consulta, ficam associados a esse paciente.
- Enfermeiros leem pacientes e registros clínicos atribuídos a eles.
- Atendentes e secretários gerenciam a agenda; somente secretários também gerenciam transações financeiras. Nenhum deles acessa prontuários.

## Rotas principais

- `/api/doctors/`: CRUD de médicos (gerente).
- `/api/nurses/` e `/api/attendants/`: CRUD de profissionais (gerente).
- `/api/patients/` e `/api/companions/`: CRUD clínico (médico responsável ou gerente); enfermeiro atribuído tem leitura. Gerentes também podem associar enfermeiros responsáveis aos pacientes.
- `/api/appointments/`: CRUD da agenda (atendente, secretário ou gerente); médicos e enfermeiros têm leitura limitada ao próprio escopo.
- `/api/prescriptions/` e `/api/exams/`: médicos e gerentes gerenciam os registros permitidos; médicos leem receitas de seus pacientes e encaminhamentos solicitados por eles ou vinculados a seus pacientes; enfermeiros atribuídos têm leitura.
- `/api/financial-transactions/`: CRUD financeiro (secretário/gerente).
- `/api/users/`: somente leitura para gerentes; `/api/users/me/` mostra a conta autenticada.

O cadastro de contas é feito no Django Admin, não pela API. Acesse `/admin/` com uma conta gerente.

Para operar o sistema no navegador, acesse `/portal/` e entre com a conta do sistema. A página inicial `/` tem um link direto para o aplicativo. O menu, as listagens e as ações CRUD são filtrados pelo papel autenticado. Formulários usam os metadados da API para limitar tipos e tamanhos no navegador; o servidor também valida todas as entradas.

Os registros de pacientes, acompanhantes e profissionais usam herança multi-tabela de `Pessoa`; não é possível cadastrar uma pessoa genérica no Admin. Consultas guardam médico, paciente, horário, duração, estado e observações. Receitas médicas são prescrições e não substituem lançamentos de receita financeira. Exclusões de registros com vínculos protegidos são bloqueadas para preservar o histórico.

## Testes

```powershell
python manage.py test api
```
