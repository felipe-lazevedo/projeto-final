# Guia de uso do sistema do posto de saúde

Este guia descreve o portal web, a API REST e o painel administrativo. Os exemplos usam dados fictícios: não use informações reais de pacientes em ambiente de desenvolvimento.

## 1. O que está disponível

O projeto oferece:

- um portal operacional em `/portal/`, conectado à API;
- uma página inicial pública em `/`, com acesso direto ao aplicativo local;
- uma API REST sob `/api/`, protegida por JWT;
- o painel administrativo do Django em `/admin/`, restrito a gerentes e usado principalmente para contas;
- banco SQLite para desenvolvimento local.

O portal apresenta recursos e operações conforme o papel autenticado. O Django Admin continua separado e é destinado à administração de contas e configurações.

## 2. Preparar e iniciar localmente

Execute os comandos na pasta `projFinal`, onde está `manage.py`.

### Usando diretamente o lançador `py` no Windows

```powershell
py -m pip install -r requirements.txt
py manage.py migrate
py manage.py createsuperuser
py manage.py runserver
```

Não misture interpretadores: se iniciar com `py manage.py`, instale as dependências com `py -m pip`. Para usar um ambiente virtual, ative-o e execute `python -m pip` e `python manage.py` dentro dele.

Por padrão, o servidor local fica em `http://127.0.0.1:8000/`. A raiz `/` mostra a página inicial; use **Acessar sistema** ou abra `/portal/` para entrar no aplicativo. A API navegável fica em `/api/` e o Django Admin em `/admin/`.

`createsuperuser` cria a primeira conta de gerente e permite entrar no Django Admin. O comando `migrate` deve ser executado antes do primeiro uso, pois cria as tabelas do banco.

## 3. Papéis e o que cada um pode fazer

| Papel | Permissões da API |
|---|---|
| Gerente (`gerente`) | Acesso integral no portal; administra profissionais, pacientes, agenda, registros clínicos e financeiro. Contas são criadas pelo Admin. |
| Médico (`medico`) | Consulta a própria agenda e gerencia pacientes associados; cria receitas médicas e solicita exames para esses pacientes. |
| Enfermeiro (`enfermeiro`) | Leitura dos pacientes, registros clínicos e consultas dentro de sua atribuição; não altera esses registros. |
| Atendente (`atendente`) | Gerencia a agenda; não acessa prontuários nem dados financeiros. |
| Secretário (`secretario`) | Gerencia consultas e transações financeiras; não acessa prontuários. |

Usuários médicos, enfermeiros e atendentes precisam ser vinculados ao cadastro profissional correspondente. Um médico passa a estar associado a um paciente quando o cadastra ou quando uma consulta é marcada para ele. Gerentes podem associar enfermeiros a pacientes no formulário de paciente do portal. Secretários e atendentes não podem listar prontuários; a agenda oferece opções mínimas para associar médico e paciente sem expor outros dados clínicos.

## 4. Acessar a API

### Autenticar

O endpoint de autenticação não exige token:

```http
POST /api/auth/token/
Content-Type: application/json

{"username": "usuario", "password": "senha"}
```

A resposta contém `access` e `refresh`. Use o token de acesso nas rotas protegidas:

```http
Authorization: Bearer <access>
```

O token `access` expira em 15 minutos e o `refresh` em 1 dia. Para obter outro token de acesso:

```http
POST /api/auth/token/refresh/
Content-Type: application/json

{"refresh": "<refresh>"}
```

Para consultar a conta autenticada e seu papel, use `GET /api/users/me/`.
Depois de entrar no Admin, a sessão do navegador também autentica a raiz navegável `/api/`. A raiz mostra os recursos disponíveis; cada recurso continua aplicando as permissões do papel.

### Exemplo no PowerShell

```powershell
$api = "http://127.0.0.1:8000/api"
$credenciais = @{
    username = "gerente"
    password = "substitua-pela-senha"
} | ConvertTo-Json

$tokens = Invoke-RestMethod `
    -Method Post `
    -Uri "$api/auth/token/" `
    -ContentType "application/json" `
    -Body $credenciais

$headers = @{ Authorization = "Bearer $($tokens.access)" }
Invoke-RestMethod -Uri "$api/users/me/" -Headers $headers
```

Não salve senhas ou tokens em arquivos compartilhados, repositórios ou capturas de tela.

## 5. Rotas e operações

As rotas de coleção aceitam `GET` para listar e `POST` para criar. Rotas de detalhe usam o ID, por exemplo `/api/patients/12/`, e aceitam `GET`, `PUT`/`PATCH` e `DELETE`, conforme as permissões do papel.

| Rota | Uso | Acesso |
|---|---|---|
| `/api/doctors/`, `/api/nurses/`, `/api/attendants/` | CRUD de profissionais e dados de trabalho, incluindo salário | Gerente |
| `/api/patients/` | CRUD de pacientes e informações clínicas | Médico associado/gerente; enfermeiro atribuído somente leitura |
| `/api/companions/` | CRUD de acompanhantes vinculados a um paciente | Médico associado/gerente; enfermeiro atribuído somente leitura |
| `/api/appointments/` | CRUD de consultas e agenda | Secretário, atendente ou gerente; médico/enfermeiro somente leitura dentro do próprio escopo |
| `/api/prescriptions/`, `/api/exams/` | CRUD de receitas médicas e exames | Médico associado ou gerente; enfermeiro atribuído somente leitura |
| `/api/financial-transactions/` | CRUD de receitas e despesas financeiras | Secretário/gerente |
| `/api/users/` | Listagem e consulta de contas (sem criação ou edição) | Gerente |
| `/api/users/me/` | Consultar a própria conta | Qualquer usuário autenticado |

As listagens são paginadas em até 50 itens por página. Use `?page=2` para consultar a próxima página.

`/api/prescriptions/` representa **receitas médicas (prescrições)**; lançamentos de receita ou despesa financeira continuam em `/api/financial-transactions/`. Acompanhantes precisam informar o paciente associado. Exames registram pedido, agendamento, estado e resultado.

### Criar um médico e a conta de acesso

Um gerente pode criar o cadastro profissional pela API:

```powershell
$medicoBody = @{
    nome_completo = "Dra. Ana Exemplo"
    crm = "12345"
    uf_crm = "DF"
    especialidade = "Clínica geral"
} | ConvertTo-Json

$medico = Invoke-RestMethod `
    -Method Post `
    -Uri "$api/doctors/" `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $medicoBody
```

Depois, registre a conta em `/admin/` → **Usuários** → **Adicionar usuário**. Informe nome de usuário, senha e selecione explicitamente o **Papel do sistema**; nenhum papel vem pré-selecionado. Para médico, enfermeiro e atendente, selecione o cadastro profissional correspondente em `pessoa`; para secretário, deixe `pessoa` vazio. Os papéis aceitos são `medico`, `enfermeiro`, `atendente`, `secretario` e `gerente`. Grupos e permissões individuais do Django também podem ser associados no formulário; as restrições de acesso por papel permanecem ativas. Senhas comuns, numéricas ou semelhantes ao usuário podem ser rejeitadas.

O papel gerente concede acesso ao painel administrativo; papéis médico e secretário não. O sistema ajusta esse acesso automaticamente ao salvar a conta. Não há criação, edição ou exclusão de usuários na API.

### Criar paciente

Médicos e gerentes podem cadastrar pacientes:

```powershell
$pacienteBody = @{
    nome_completo = "João da Silva (fictício)"
    data_nascimento = "1985-04-20"
    telefone = "61 90000-0000"
    diagnostico = "Exemplo fictício"
    situacao_internacao = "ambulatorial"
    alergias = ""
} | ConvertTo-Json

$paciente = Invoke-RestMethod `
    -Method Post `
    -Uri "$api/patients/" `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $pacienteBody
```

Valores aceitos para `situacao_internacao`: `ambulatorial`, `internado` e `alta`. No portal, gerentes também podem selecionar enfermeiros responsáveis. Os dados pessoais e clínicos não são visíveis para secretários e atendentes pela API. Cadastros de pacientes, médicos, enfermeiros, atendentes e acompanhantes criam a pessoa dentro do contexto adequado; não há cadastro manual de pessoa genérica.

### Agendar consulta

Secretários e gerentes podem marcar consultas. O horário deve ser ISO 8601, de preferência com fuso explícito. Duração aceita: 5 a 240 minutos; o padrão é 30.

```powershell
$consultaBody = @{
    medico = $medico.id
    paciente = $paciente.id
    inicio = "2027-01-15T09:00:00-03:00"
    duracao_minutos = 30
    status = "agendada"
    motivo = "Retorno"
} | ConvertTo-Json

Invoke-RestMethod `
    -Method Post `
    -Uri "$api/appointments/" `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $consultaBody
```

Estados aceitos: `agendada`, `confirmada`, `realizada`, `cancelada` e `faltou`. Não é permitido sobrepor consultas ativas do mesmo médico ou paciente. Consultas canceladas não bloqueiam o horário.

### Registrar receita médica ou exame

Médicos podem emitir registros para pacientes associados; gerentes informam também o médico responsável.

```powershell
$receitaBody = @{
    paciente = $paciente.id
    medicamentos = "Medicamento de exemplo; seguir orientação médica."
    orientacoes = "Instruções fictícias."
} | ConvertTo-Json

Invoke-RestMethod `
    -Method Post `
    -Uri "$api/prescriptions/" `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $receitaBody

$exameBody = @{
    paciente = $paciente.id
    nome = "Hemograma"
} | ConvertTo-Json

Invoke-RestMethod `
    -Method Post `
    -Uri "$api/exams/" `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $exameBody
```

### Registrar transação financeira

Secretários e gerentes podem registrar receitas e despesas:

```powershell
$transacaoBody = @{
    paciente = $paciente.id
    tipo = "receita"
    valor = "25.00"
    descricao = "Descrição fictícia"
    ocorrido_em = "2027-01-15T09:00:00-03:00"
} | ConvertTo-Json

Invoke-RestMethod `
    -Method Post `
    -Uri "$api/financial-transactions/" `
    -Headers $headers `
    -ContentType "application/json" `
    -Body $transacaoBody
```

`tipo` aceita `receita` (entrada financeira) ou `despesa`; `paciente` é opcional e `valor` deve ser maior que zero. O usuário que registrou é preenchido automaticamente.

## 6. Uso do portal web

Na página inicial `http://127.0.0.1:8000/`, clique em **Acessar sistema** ou abra `http://127.0.0.1:8000/portal/` e autentique-se com a conta do sistema. O menu, as listagens e as ações disponíveis dependem do papel. Use **Sair** para remover os tokens da sessão do navegador. A sessão usa JWT e é renovada automaticamente enquanto o token de atualização continuar válido.

O portal oferece leitura e operações CRUD permitidas para pacientes, agenda, acompanhantes, receitas médicas, exames, transações financeiras e, para gerentes, profissionais. Gerentes podem atribuir enfermeiros responsáveis no formulário de paciente. Secretários e atendentes recebem opções mínimas para agendar, sem acesso ao prontuário. Enfermeiros têm acesso somente de leitura ao seu escopo.

Os formulários são construídos a partir dos metadados dos serializers da API. Campos numéricos, e-mail, telefone, CPF, datas e escolhas usam controles HTML apropriados e limites do serializer, como tamanho máximo, valores mínimo/máximo, precisão decimal e obrigatoriedade. O servidor valida novamente cada valor: a validação do navegador não substitui as regras da API.

## 7. Administração de contas

Abra `http://127.0.0.1:8000/admin/` e autentique-se com uma conta gerente. Acesse **Usuários** para criar ou editar contas e atribuir papel, grupos e permissões. Somente contas ativas com papel gerente podem entrar no Django Admin. Para médico, enfermeiro e atendente, vincule o cadastro profissional correspondente em `pessoa`; para secretário, deixe `pessoa` vazio. As restrições por papel da API continuam valendo mesmo quando permissões individuais do Django são configuradas.

O Admin também permite administrar os dados do sistema. A criação de pessoa genérica ou de profissional sem tipo específico foi removida: use o cadastro do contexto adequado. Campos CPF/telefone exibem exemplos e os campos de data e horário usam controles nativos do navegador.

## 8. Respostas e problemas comuns

- `401 Unauthorized`: token ausente, inválido ou expirado; autentique-se ou atualize-o.
- Falha ao entrar no `/admin/`: a tela exibe um aviso genérico em uma janela pop-up e permanece no login; a conta precisa estar ativa e ter papel gerente. A API responde com `401` em JSON para credenciais inválidas.
- `403 Forbidden`: a conta não tem o papel necessário para essa operação.
- `404 Not Found`: ID inexistente ou recurso fora do escopo de acesso do médico.
- `400 Bad Request`: dados inválidos, horário conflitante ou senha rejeitada; consulte a resposta JSON para identificar o campo.
- `409 Conflict`: tentativa de excluir paciente ou médico com consultas, transações ou vínculos que precisam ser preservados.
- Senha não funciona após instalação: confirme que `pip` e `manage.py` usam o mesmo Python (`py -m pip` com `py manage.py`, ou ambos dentro do ambiente virtual).

## 9. Cuidados antes de produção

O SQLite e a chave padrão servem apenas para desenvolvimento. Antes de armazenar dados reais, configure uma `DJANGO_SECRET_KEY` privada, `DJANGO_DEBUG=false`, hosts permitidos, HTTPS e um banco de dados com backups e controle de acesso adequados. Avalie os requisitos legais e de privacidade aplicáveis a dados de saúde. Não use dados reais nos exemplos deste guia.
