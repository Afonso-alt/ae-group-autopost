# Autopost Aê Group

Publica no Instagram **ae.group._**, pela API oficial da Meta, os posts e stories de `agenda.json`:
2 posts por dia (12h e 19h) e 1 story (9h), de 01/01 a 31/01/2027, no horário de Brasília.

Roda de graça no GitHub Actions, a cada 15 minutos. Nenhum servidor seu precisa ficar ligado.

## O que tem aqui
- `agenda.json`: cada item tem dia/hora (`quando`), tipo (`post` ou `story`), imagem e legenda. Edite à vontade.
- `media/`: as artes em JPEG (a API do Instagram só aceita JPEG).
- `publicar.py`: o publicador. Só usa a biblioteca padrão do Python.
- `estado.json`: o que já foi publicado (o próprio robô atualiza).
- `.github/workflows/publicar.yml`: agenda a execução a cada 15 minutos.
- `renovar_token.py`: renova o token de acesso (vale 60 dias).

## Configuração (uma vez só)

### 1. Conta do Instagram
A conta precisa ser **profissional do tipo Comercial** (stories pela API só funcionam assim). O perfil ae.group._ já mostra "Seu painel / Ferramentas para empresas".

### 2. App na Meta
1. Entre em https://developers.facebook.com, clique em **Meus apps → Criar app** e escolha o caso de uso do Instagram / tipo Empresa (a Meta muda os nomes de vez em quando).
2. Adicione o produto **Instagram** e abra a **API com login do Instagram** (Instagram API with Instagram Login).
3. Adicione a conta ae.group._ como **testador do Instagram** e aceite o convite no app do Instagram (Configurações → Apps e sites).
4. Em **Gerar tokens de acesso**, gere o token da conta com as permissões `instagram_business_basic` e `instagram_business_content_publish`.
5. Se o token for de curta duração (1 hora), troque por um de **longa duração (60 dias)**, como explica a documentação "Long-lived access tokens".
6. Anote o **ID da conta do Instagram** que aparece junto ao token.

Enquanto o app estiver em modo de desenvolvimento, ele funciona para contas que têm função no app (a sua). A revisão da Meta costuma ser exigida só para usar com contas de terceiros.

### 3. Testar no computador
```
export IG_ACCESS_TOKEN="seu_token"
export IG_USER_ID="id_da_conta"
python publicar.py --quem-sou-eu
```
Deve aparecer `ae.group._` e `BUSINESS`.

### 4. GitHub
1. Crie um repositório **público** e suba todo o conteúdo desta pasta (a Meta precisa baixar as imagens por um endereço público).
2. Em **Settings → Secrets and variables → Actions**, crie dois secrets: `IG_USER_ID` e `IG_ACCESS_TOKEN`.
3. Abra a aba **Actions**, habilite os workflows e rode **Publicar no Instagram → Run workflow** uma vez para testar.

### 5. Teste antes de ligar tudo
Para publicar só um item de teste: `python publicar.py --id 2027-01-02-post1`. Para ver o que sairia agora sem publicar: `python publicar.py --dry-run`.

## Regras do robô
- Publica o que já passou do horário e ainda não saiu, no máximo 4 itens por execução.
- Post atrasado mais de 12 horas é marcado como `perdido` (não sai fora de hora). Story atrasado mais de 20 horas vira `expirado`.
- Quem falha tenta de novo até 3 vezes; depois fica `falhou` e o erro aparece em `estado.json`.
- **Stories com enquete ou caixinha** (marcados `"interativo": true`) **não são publicados**: a API não aceita adesivos. Ficam como `manual`, para você postar pelo app e colocar o adesivo. Para publicar mesmo assim, crie a variável `PUBLICAR_STORIES_INTERATIVOS=true` no workflow.
- Limite da Meta: 100 publicações por dia. Aqui são 3.

## Manutenção
- **Token:** vale 60 dias. A cada ~50 dias rode `python renovar_token.py` e atualize o secret `IG_ACCESS_TOKEN`.
- **Novo conteúdo:** coloque o JPEG (até 8 MB) em `media/` e adicione um item em `agenda.json`.
- **Privacidade:** as imagens ficam visíveis no repositório público antes de irem ao ar. Se isso for um problema, hospede a pasta `media/` em outro endereço público (por exemplo, no site da HostGator) e defina `IMAGE_BASE_URL`.
- Nunca coloque o token no código nem envie por chat. Use só os secrets.
