# Banco PostgreSQL no Supabase

O Django continua responsável pelo cadastro, login, validação de senhas e JWT.
O Supabase armazena os dados em PostgreSQL. As contas ficam em
`spacegames.auth_user`, com hashes de senha do Django; não aparecem em
Supabase Authentication, que é outro sistema de autenticação.

## Conexão

1. No projeto Supabase, abra **Connect > Session pooler** e copie a URI da
   porta **5432**. Use esse modo para o backend persistente do Render com IPv4.
2. Guarde a URI como `DATABASE_URL` no ambiente do backend e defina
   `DATABASE_SCHEMA=spacegames`. Preserve a `DJANGO_SECRET_KEY` atual.
   Caracteres especiais na senha precisam de percent-encoding na URI.
3. O deploy executa `prepare_database`, `migrate` e `seed_catalog` nessa ordem.
   O schema e as tabelas são criados automaticamente; o catálogo de 25 jogos
   só é carregado quando não existem jogos nem categorias.
4. No Table Editor, selecione o schema **spacegames** para ver as tabelas.

Não adicione `spacegames` aos schemas expostos pela Data API. O comando
`prepare_database` remove o acesso ao schema de PUBLIC, anon e authenticated.
O navegador acessa os dados somente pela API Django, que verifica o JWT e
a propriedade da biblioteca, carrinho e favoritos. A conexão PostgreSQL usa TLS.
Não são necessárias chaves Supabase no frontend.

## Tabelas criadas pelas migrações Django

| Tabela | Dados |
| --- | --- |
| auth_user | Usuário, e-mail, hash da senha e permissões |
| games_jogo | Catálogo, preços, capas e referências para downloads |
| games_categoria | Categorias |
| games_biblioteca | Jogos adquiridos por usuário |
| games_favorito | Favoritos por usuário |
| games_carrinho | Itens do carrinho por usuário |
| games_avaliacao | Notas e comentários |
| games_perfil | Perfil administrativo |
| games_cliente, games_venda, games_itemvenda | Clientes e vendas |

As migrações também criam as tabelas internas de permissões, sessões e
administração. Imagens e arquivos dos jogos continuam no armazenamento de
arquivos; o banco guarda suas referências.

## Migrar os dados do banco atual

Trocar apenas a conexão não transfere contas existentes. Faça a migração
antes de apontar o site para o Supabase, com as gravações do site suspensas
durante a cópia final. Guarde um backup do banco de origem.

No ambiente com a conexão ORIGINAL, exporte para um arquivo privado:

```bash
python manage.py dumpdata --natural-foreign --exclude contenttypes --exclude auth.permission --exclude sessions --output spacegames-backup.json
```

Em um ambiente separado, configure a conexão do Supabase e execute:

```bash
python manage.py prepare_database
python manage.py migrate --noinput
python manage.py loaddata spacegames-backup.json
python manage.py check --database default
```

Importe em um schema novo e vazio, antes de executar `seed_catalog`. Não rode
`start.sh` nesse ambiente até terminar a importação. O `loaddata` restaura os
IDs e reajusta as sequências; o backup inclui hashes de senha, relacionamentos
e referências para arquivos. Não cria os arquivos de mídia: mantenha os
arquivos já presentes no backend e copie eventuais uploads externos ao repo.

Confira contagens de usuários, jogos e bibliotecas e faça um login de teste.
Depois, atualize `DATABASE_URL` e `DATABASE_SCHEMA` do serviço Render, faça o
deploy e retome as gravações. Mantenha o banco anterior para recuperação,
sem permitir novas gravações nele depois da troca. Após novas gravações no
Supabase, voltar ao banco anterior requer sincronizar os dados novos.

O backup contém dados pessoais e hashes de senha. Nunca publique no GitHub.
O projeto ignora `*backup*.json` e a pasta `private-backups/`.

Referências: [conexões PostgreSQL](https://supabase.com/docs/guides/database/connecting-to-postgres)
e [schemas privados e Data API](https://supabase.com/docs/guides/api/securing-your-api).
