<div align="center">

  <img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=0:13132F,45:5535A5,100:16A89B&height=220&section=header&text=SpaceGames&fontSize=62&fontColor=FFFFFF&fontAlignY=36&desc=PC%20%7C%20Retro%20%7C%20Gaming%20Universe&descSize=19&descAlignY=58" alt="SpaceGames — PC, Retro e universo gamer"/>

  <img src="Back-end/static/img/rocket.gif" width="86" alt="Foguete SpaceGames"/>

  # 🎮 SpaceGames

  **Do PC aos clássicos dos consoles. Uma conta, dois universos.**

  Plataforma full stack para descobrir jogos, explorar o universo retrô e gerenciar sua coleção digital.

  [![Portal SpaceGames](https://img.shields.io/badge/PORTAL-Explore%20o%20universo-6D45C8?style=for-the-badge)](https://marcoslima2207.github.io/SpaceGames/)
  [![SpaceGames PC](https://img.shields.io/badge/PC-Explorar%20jogos-7954D5?style=for-the-badge&logo=windows&logoColor=white)](https://marcoslima2207.github.io/SpaceGames/pc)
  [![SpaceGames Retro](https://img.shields.io/badge/RETRO-Explorar%20consoles-087F75?style=for-the-badge&logo=retroarch&logoColor=white)](https://marcoslima2207.github.io/SpaceGames/retro)

  [![Angular](https://img.shields.io/badge/Angular-20-DD0031?style=flat-square&logo=angular&logoColor=white)](Front-end/package.json)
  [![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?style=flat-square&logo=typescript&logoColor=white)](Front-end/package.json)
  [![Django](https://img.shields.io/badge/Django-5.x-092E20?style=flat-square&logo=django&logoColor=white)](Back-end/requirements.txt)
  [![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?style=flat-square&logo=postgresql&logoColor=white)](Back-end/SUPABASE.md)
  [![Pages](https://github.com/marcoslima2207/SpaceGames/actions/workflows/deploy-pages.yml/badge.svg)](https://github.com/marcoslima2207/SpaceGames/actions/workflows/deploy-pages.yml)

  [Sobre](#-sobre-o-projeto) • [Funcionalidades](#-funcionalidades) • [Tecnologias](#-tecnologias) • [Arquitetura](#-arquitetura) • [Instalação](#-executar-localmente) • [API](#-api-rest)

</div>

---

## 🌌 Sobre o projeto

O **SpaceGames** é uma plataforma web de catálogo e distribuição de jogos digitais com uma experiência gamificada. O projeto reúne dois espaços independentes de navegação, conectados pelo mesmo sistema de autenticação, perfil e biblioteca.

<table>
<tr>
<td width="50%" valign="top">

### 🖥️ SpaceGames PC

Jogos modernos, independentes e clássicos para computador.

- Catálogo com pesquisa, categorias e destaques.
- Páginas de detalhes, capas e galerias de gameplay quando disponíveis.
- Favoritos, avaliações, carrinho e biblioteca.
- Aquisição de jogos gratuitos e gerenciamento de downloads.

[**Acessar SpaceGames PC →**](https://marcoslima2207.github.io/SpaceGames/pc)

</td>
<td width="50%" valign="top">

### 🕹️ SpaceGames Retro

Um espaço dedicado à história dos videogames e à descoberta de jogos clássicos.

- Catálogo retrô organizado por consoles e plataformas.
- Central de emuladores com links e guias.
- Informações sobre formatos, regiões, idiomas e versões.
- Favoritos e histórico de downloads integrados à conta.

[**Acessar SpaceGames Retro →**](https://marcoslima2207.github.io/SpaceGames/retro)

</td>
</tr>
</table>

> [!NOTE]
> O catálogo Retro pode funcionar como vitrine de consulta. A disponibilização de arquivos depende de licença, revisão e configuração do servidor. Os downloads retrô ficam desabilitados por padrão.

## ✨ Funcionalidades

| Recurso | Descrição |
| :--- | :--- |
| 🔐 **Autenticação** | Cadastro, login, JWT, recuperação e alteração de senha. |
| 👤 **Perfil unificado** | Avatar, banner, biografia, configurações e áreas PC/Retro na mesma conta. |
| ⭐ **Coleção pessoal** | Favoritos, biblioteca de jogos adquiridos e histórico de downloads. |
| 🎮 **Catálogo de jogos** | Pesquisa, categorias, detalhes, capas, avaliações e capturas de gameplay disponíveis. |
| 🛒 **Carrinho** | Fluxo de aquisição de jogos, incluindo checkout demonstrativo. |
| 🏆 **Gamificação** | Missões e sistema de XP associado à conta. |
| 🕹️ **Central Retro** | Catálogo por plataforma, consoles, emuladores e metadados de versões. |
| 📥 **Downloads** | Controle pela API e links temporários de download para jogos autorizados. |
| 🛠️ **Administração** | Gerenciamento de jogos, usuários, categorias, vendas e importações no Django Admin. |
| 🌐 **Integração em nuvem** | PostgreSQL/Supabase, integração com Google Drive e publicação do frontend pelo GitHub Pages. |

## 🧰 Tecnologias

<div align="center">

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/Django%20REST-9D2424?style=for-the-badge)
![JWT](https://img.shields.io/badge/JWT-121212?style=for-the-badge&logo=jsonwebtokens&logoColor=white)

![Angular](https://img.shields.io/badge/Angular-DD0031?style=for-the-badge&logo=angular&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3FCF8E?style=for-the-badge&logo=supabase&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)
![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-222222?style=for-the-badge&logo=github&logoColor=white)
![Render](https://img.shields.io/badge/Render-111111?style=for-the-badge&logo=render&logoColor=white)
![Google Drive](https://img.shields.io/badge/Google%20Drive-4285F4?style=for-the-badge&logo=googledrive&logoColor=white)

</div>

## 🏗️ Arquitetura

O frontend Angular consome a API REST do Django. A autenticação e as regras de autorização são processadas no backend, assim como a persistência e o acesso a arquivos.

```mermaid
flowchart LR
    U["🎮 Usuário"] --> F["Angular 20<br/>GitHub Pages"]
    F <-->|HTTPS / JSON / JWT| B["Django + DRF<br/>Render"]
    B <--> DB[("PostgreSQL<br/>Supabase")]
    B <--> D["Google Drive<br/>Arquivos autorizados"]
    A["Django Admin"] --> B
```

Em desenvolvimento, o banco padrão é SQLite e o proxy Angular encaminha `/api` e `/media` ao Django local. Em produção, a conexão PostgreSQL é configurada por variáveis de ambiente.

### 📂 Estrutura do repositório

```text
SpaceGames/
├── .github/workflows/        # Publicação automática no GitHub Pages
├── Front-end/                # Interface Angular + TypeScript
│   ├── src/
│   │   ├── app/              # Rotas, componentes, serviços e áreas PC/Retro
│   │   └── assets/           # Capas, imagens e galerias de gameplay
│   ├── scripts/              # Preparação da publicação SPA
│   └── package.json
├── Back-end/                 # Django + Django REST Framework
│   ├── games/                # Modelos, API, testes, migrações e importações
│   ├── space_games/          # Configurações, URLs e integração com banco
│   ├── static/               # Arquivos estáticos
│   ├── templates/            # Templates do Django
│   ├── manage.py
│   ├── requirements.txt
│   └── SUPABASE.md
├── start-dev.ps1             # Inicialização local no Windows
└── README.md
```

## 🚀 Executar localmente

**Pré-requisitos:** Git, Python 3.10+ (compatível com as dependências instaladas), Node.js 20.19+ da linha 20 e npm.

### 1. Clonar o projeto

```bash
git clone https://github.com/marcoslima2207/SpaceGames.git
cd SpaceGames
```

### 2. Configurar o backend

```bash
cd Back-end
python -m venv venv
```

Ative o ambiente virtual conforme o sistema operacional:

```powershell
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
```

```bash
# Linux / macOS
source venv/bin/activate
```

Instale as dependências e inicialize o banco:

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_catalog
python manage.py runserver 127.0.0.1:8000
```

O comando `seed_catalog` carrega o catálogo inicial somente se o banco estiver vazio.

Para criar um administrador, execute `python manage.py createsuperuser`.

### 3. Configurar o frontend

Em outro terminal, a partir da raiz do repositório:

```bash
cd Front-end
npm ci
npm start
```

### ⚡ Inicialização rápida no Windows

Após instalar as dependências e migrar o banco, o script da raiz inicia os dois serviços. Certifique-se de que o Python do ambiente configurado está acessível no PowerShell.

```powershell
.\start-dev.ps1
```

| Serviço | Endereço local |
| :--- | :--- |
| Portal Angular | http://localhost:4200/ |
| SpaceGames PC | http://localhost:4200/pc |
| SpaceGames Retro | http://localhost:4200/retro |
| API REST | http://127.0.0.1:8000/api/ |
| Django Admin | http://127.0.0.1:8000/admin/ |

## 🔌 API REST

Principais endpoints do backend:

| Método | Endpoint | Finalidade |
| :--- | :--- | :--- |
| GET | `/api/pc/games/` | Catálogo PC |
| GET | `/api/retro/games/` | Catálogo Retro |
| GET | `/api/retro/games/<slug>/` | Detalhes de um jogo Retro |
| GET | `/api/retro/platforms/` | Plataformas e consoles |
| GET | `/api/retro/categories/` | Categorias Retro |
| GET | `/api/retro/emulators/` | Central de emuladores |
| POST | `/api/auth/register/` | Cadastro |
| POST | `/api/token/` | Obtenção de token JWT |
| POST | `/api/token/refresh/` | Renovação de token |
| GET | `/api/auth/me/` | Dados da conta autenticada |
| GET | `/api/favorites/` | Favoritos |
| GET | `/api/downloads/` | Histórico de downloads |

Os endpoints privados exigem autenticação. Consulte [as rotas da API](Back-end/games/api_urls.py) para o conjunto completo de operações.

## ☁️ Deploy e configurações

- **Frontend:** GitHub Pages, com build e publicação automática pelo [GitHub Actions](.github/workflows/deploy-pages.yml).
- **Backend:** API configurada no frontend para o Render.
- **Banco:** PostgreSQL/Supabase com suporte a schema privado; SQLite para desenvolvimento local.
- **Arquivos:** integração com Google Drive para arquivos públicos autorizados, sem expor credenciais no navegador.

O build de produção do Angular utiliza o caminho base do repositório:

```bash
cd Front-end
npm run build -- --base-href /SpaceGames/
```

O workflow prepara também o fallback das rotas da SPA. Antes de publicar alterações no backend, execute as migrações.

### 🔒 Configuração segura

Utilize [Back-end/.env.example](Back-end/.env.example) como referência para definir as variáveis de ambiente do servidor, como `DJANGO_SECRET_KEY`, `DATABASE_URL`, `DATABASE_SCHEMA`, `CORS_ALLOWED_ORIGINS` e, quando necessário, as configurações de SMTP e Google Drive.

O Django não carrega esse arquivo automaticamente. Nunca publique senhas, tokens ou chaves de API no repositório ou no frontend.

### 📚 Documentação técnica

- [Backend Django, autenticação e catálogo Retro](Back-end/README.md)
- [Configuração do PostgreSQL e Supabase](Back-end/SUPABASE.md)
- [Dependências do frontend](Front-end/package.json)
- [Fluxo de publicação](.github/workflows/deploy-pages.yml)

## 🧪 Testes e validação

```bash
# Backend (com o ambiente virtual ativo)
cd Back-end
python manage.py test
```

Em outro terminal, a partir da raiz:

```bash
cd Front-end
npm ci
npm run build
```

Os testes do backend incluem fluxos da API, conta compartilhada, recuperação de senha e importação Retro.

## 🛡️ Direitos autorais e conteúdo

O SpaceGames é um projeto de desenvolvimento e aprendizado. Marcas, nomes e obras de terceiros pertencem aos respectivos titulares. A disponibilização de jogos, ROMs, imagens e outros arquivos deve respeitar suas licenças e permissões de distribuição.

O checkout é demonstrativo e não representa uma integração confirmada com um provedor de pagamentos. A consulta ao catálogo Retro não implica autorização para baixar os jogos apresentados.

## 👨‍💻 Desenvolvedor

<div align="center">

  <img src="https://avatars.githubusercontent.com/u/214723147?v=4" width="95" alt="Avatar de Marcos Eduardo"/>

  **Marcos Eduardo de Oliveira Lima**

  Estudante de Análise e Desenvolvimento de Sistemas • Back-end • Cloud • Infraestrutura

  [![GitHub](https://img.shields.io/badge/GitHub-marcoslima2207-181717?style=for-the-badge&logo=github)](https://github.com/marcoslima2207)

  Gostou do projeto? Deixe uma ⭐ no repositório!

  <img width="100%" src="https://capsule-render.vercel.app/api?type=waving&color=0:13132F,45:5535A5,100:16A89B&height=100&section=footer" alt=""/>

</div>
#Gostaram?
<img align="center" width="120" src="[https://media.tenor.com/SRDuFks8igEAAAAi/kirby.gif](https://media.tenor.com/KfL3l_4SuVEAAAAj/mario-super-mario-world.gif)">
