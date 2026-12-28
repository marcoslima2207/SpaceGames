# 🚀🎮 Space Games

Sistema web desenvolvido em Django para gerenciamento e catálogo de jogos digitais.

## 📖 Sobre o Projeto

O Space Games é uma plataforma que permite visualizar, cadastrar e gerenciar jogos, categorias e informações relacionadas ao universo gamer. O projeto foi desenvolvido utilizando Django seguindo o padrão MVT (Model-View-Template).

## 🚀 Funcionalidades

- Cadastro de jogos
- Listagem de jogos
- Sistema de categorias
- Pesquisa de jogos
- Área administrativa do Django
- Sistema de favoritos
- Página de detalhes dos jogos
- Interface responsiva

## 🛠️ Tecnologias Utilizadas

- Python 3
- Django
- SQLite3
- HTML5
- CSS3
- JavaScript
- Bootstrap
- Angular 20 (frontend standalone)

## 📂 Estrutura do Projeto

```text
SpaceGames/
│
├── frontend/
│   └── Angular + TypeScript
│       ├── Home
│       ├── Jogos
│       ├── Detalhes do jogo
│       ├── Login
│       ├── Perfil
│       └── Carrinho
│
└── space_games/
  └── Django + Django REST Framework
    ├── API
    ├── Usuários
    ├── Jogos
    ├── Categorias
    ├── Pedidos
    ├── media/
    ├── db.sqlite3
    ├── manage.py
    └── requirements.txt
```

O Angular concentra a experiência visual e consome os endpoints REST do Django. O Django permanece responsável por autenticação, regras de negócio, persistência, arquivos de jogos e painel administrativo.

## ⚙️ Instalação

### 1. Clonar o repositório

```bash
git clone https://github.com/seu-usuario/space-games.git
```

### 2. Acessar a pasta do projeto

```bash
cd space-games
```

### 3. Criar ambiente virtual

```bash
python -m venv venv
```

### 4. Ativar ambiente virtual

Windows:

```bash
venv\Scripts\activate
```

Linux/Mac:

```bash
source venv/bin/activate
```

### 5. Instalar dependências

```bash
pip install -r requirements.txt
```

### 6. Executar migrações

```bash
python manage.py migrate
```

### 7. Iniciar servidor

```bash
python manage.py runserver
```

Acesse:

```text
http://127.0.0.1:8000/
```

## 🎨 Frontend Angular

O catálogo Angular fica na pasta irmã `../Front-end` e consome a API REST do Django. Para executar a interface:

Terminal 1 (API Django):

```bash
python manage.py runserver
```

Terminal 2 (Angular):

```bash
cd ../Front-end
npm install
npm start
```

Acesse `http://localhost:4200/`. O Angular controla a home, pesquisa, login, cadastro, detalhes dos jogos, favoritos, carrinho e biblioteca. O proxy local encaminha `/api` e `/media` para o Django em `127.0.0.1:8000`.

Para gerar os arquivos de produção:

```bash
npm run build
```

## 👨‍💻 Autor

Marcos Eduardo de Oliveira Lima

## 📌 Melhorias Futuras

O projeto SpaceGames pode receber diversas melhorias e novos recursos futuramente, tornando a plataforma mais completa, segura e interativa.

- 🔐 **Sistema de login e autenticação de usuários**
- 🖼️ **Upload e gerenciamento de imagens dos jogos**
- 🔌 **API REST utilizando Django REST Framework**
- 🎮 **Sistema de gerenciamento de jogos**
- 🛒 **Carrinho de compras**
- 📥 **Download e instalação de jogos**
- ⚙️ **Painel administrativo avançado**
- ⭐ **Sistema de avaliações e favoritos**
- 🔎 **Melhoria no sistema de busca e filtros**
- 📱 **Otimização da interface para dispositivos móveis**
- 👤 **Perfil e histórico dos usuários**

## 📄 Licença

Projeto desenvolvido para fins acadêmicos e de aprendizado.

##
<p align="center">
  <img src="https://media.tenor.com/KfL3l_4SuVEAAAAj/mario-super-mario-world.gif" width="200">
</p>
### Downloads de jogos

No admin, anexe o instalador ao jogo ou informe o link compartilhado de um arquivo do Google Drive com download permitido. Para produção, o campo de instalador deve apontar para armazenamento persistente. Os arquivos são enviados pela API do SpaceGames somente a contas que têm o jogo na biblioteca. O navegador recebe um link temporário do SpaceGames e usa o gerenciador de downloads.

Se os arquivos públicos do Drive exigirem a API para download, ative a Drive API e configure a chave de servidor em GOOGLE_DRIVE_API_KEY no Render. Nenhuma chave vai para o frontend. Os arquivos precisam permitir download. Links de páginas, pastas e arquivos que exigem login no Drive não são instaladores disponíveis para esse fluxo.
# Conta compartilhada e catálogo Retro

O Django usa a mesma tabela de usuários e os mesmos registros de biblioteca, favoritos, carrinho e XP para as duas áreas. Os jogos existentes permanecem no catálogo PC. Jogos Retro são associados a um console e só entram no catálogo público quando publicados com licença informada.

O Angular disponibiliza o portal em `/`, os catálogos em `/pc` e `/retro`, e o perfil em `/profile`. A URL antiga `/perfil` e os links existentes de jogos continuam válidos. No GitHub Pages, o workflow mantém o fallback do Angular para acesso direto às rotas.

Execute `python manage.py migrate` antes de publicar o frontend. As migrações acrescentam os metadados do perfil, o histórico de downloads, as plataformas e a central de emuladores. Downloads anteriores à atualização não têm como ser reconstruídos a partir do banco. O histórico novo conta as transferências iniciadas pelo servidor, incluindo novas tentativas, e não confirma o término no navegador.

Para recuperação de senha em produção, configure o SMTP no ambiente do Django usando os campos `EMAIL_*`, `DEFAULT_FROM_EMAIL` e, se o site mudar de endereço, `FRONTEND_LOGIN_URL`. O ambiente local usa o backend de console por padrão.

## Catálogo Retro e Google Drive

1. Ative a Google Drive API e configure `GOOGLE_DRIVE_API_KEY` e, se necessário, `RETRO_DRIVE_FOLDER_ID` no ambiente Django. Para listar metadados que exigem autenticação, use `RETRO_DRIVE_ACCESS_TOKEN` com um token OAuth de leitura no escopo `drive.metadata.readonly`. O token não é enviado ao Angular nem usado para transferir o conteúdo de arquivos privados.
2. Rode `python manage.py sync_retro_library` para fazer a varredura com paginação e verificar erros. Acrescente `--apply` para salvar arquivos, rascunhos, versões e vínculos de artes. `--public-preview` lê o índice público do Drive sem credenciais. Nessa modalidade, campos que o índice não fornece, como tamanho e permissão de download, permanecem desconhecidos. Um inventário previamente coletado pode ser reaproveitado com `--inventory caminho.json --apply`.
3. Em **Administração → Importações retro**, consulte estatísticas e solicitações. Para processar as solicitações do painel, execute `python manage.py sync_retro_library --run-queued` em um processo administrativo com as credenciais da etapa 1. A execução atualiza os contadores de pastas e arquivos, registra os erros e termina mesmo quando parte da árvore estiver indisponível.
4. Em **Versões retro**, confirme a integridade de conjuntos multipartes e informe a licença e a URL da fonte. A aprovação exige arquivos públicos com download permitido e metadados suficientes para conferir alterações. Revise as artes separadamente em **Artes retro**. Depois complete a descrição, instruções e demais metadados em **Jogos** e marque **Publicado retro**.

O importador vincula capas por título e plataforma e mantém versões da mesma obra juntas. O inventário inclui arquivos auxiliares de `system` e BIOS, que ficam no painel administrativo. Arquivos ausentes são marcados após uma listagem completa pela API. Se a origem ou a integridade de uma versão muda, sua aprovação é invalidada. A integração mantém os arquivos no Google Drive e o conteúdo só é solicitado durante um download aprovado.

Os downloads Retro ficam desativados por padrão com `RETRO_DOWNLOADS_ENABLED=false`. Uma versão aprovada e marcada explicitamente em **Download liberado** pode ser baixada publicamente; ativar a configuração global também libera as demais versões aprovadas. Em ambos os casos, cada versão precisa ter licença e fonte verificável e todos os arquivos devem continuar presentes, públicos e baixáveis no Drive. O catálogo não habilita downloads automaticamente com base apenas na visibilidade da pasta. A opção `RETRO_LOCAL_PREVIEW` fica restrita às configurações locais de desenvolvimento e só exibe os rascunhos em loopback.

A vitrine pública de consulta usa `fixtures/retro-showcase.json` e é habilitada por padrão no Render com `RETRO_SHOWCASE_ENABLED`. O arquivo contém títulos, plataformas, categorias, regiões e referências a miniaturas públicas do Drive. Os identificadores de ROMs e as URLs de download ficam no inventário local. Defina `RETRO_SHOWCASE_ENABLED=false` para voltar a exibir os jogos aprovados do banco quando a revisão terminar.

Execute `python manage.py test` para validar a API, a conta compartilhada, a recuperação de senha e o importador. No frontend, `npm run build -- --base-href /SpaceGames/` gera o pacote do GitHub Pages.
