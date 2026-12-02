# Versão Git para Glyphs

Scripts para controle de versão dentro do Glyphs — sem linha de comando, sem termos técnicos. Feito para equipes de tipografia que querem salvar e compartilhar versões sem precisar aprender Git.

---

## O que faz

Três itens aparecem no menu **Script → Versao Git**:

| Item | O que faz |
|------|-----------|
| 💾 Salvar minha versão | Salva o arquivo e registra o que você fez. Se for a primeira vez, cria o histórico automaticamente. Se a fonte estiver conectada ao GitHub, envia para a equipe também. |
| 🔄 Buscar versão da equipe | Baixa as versões mais recentes feitas pelos outros membros. |
| 📋 Ver histórico | Mostra todas as versões salvas com data, autor e descrição. |

---

## Como instalar

1. Baixe o arquivo **VersaoGit.glyphsPlugin** deste repositório
2. Dê **dois cliques** no arquivo — o Glyphs vai perguntar se quer instalar → clique em **Install** (ou **Replace** se já tinha uma versão)
3. **Feche e reabra o Glyphs**
4. Na reabertura, uma mensagem confirma que tudo foi instalado

Pronto. O menu **Script → Versao Git** vai aparecer.

> **Importante:** o passo de fechar e reabrir o Glyphs é necessário. Sem ele, o plugin não ativa.

---

## Como usar

### Primeira vez numa fonte

Abra o arquivo `.glyphs` e use **💾 Salvar minha versão**. O script vai:

1. Criar o histórico de versões automaticamente
2. Pedir uma descrição do que você fez
3. Perguntar se quer compartilhar com a equipe

Se quiser compartilhar, ele pede um **código de acesso do GitHub** (só na primeira vez):

1. Acesse [github.com](https://github.com) e entre na sua conta
2. Clique na sua foto → **Settings**
3. Vá em **Developer settings → Personal access tokens → Tokens (classic)**
4. Clique em **Generate new token (classic)**
5. Marque a opção **repo** e clique em Generate
6. Copie o código e cole no Glyphs

O código fica guardado com segurança no seu Mac — não precisa repetir.

### Dia a dia

- **Antes de começar:** 🔄 Buscar versão da equipe
- **Ao terminar:** 💾 Salvar minha versão (descreva o que fez)
- **Para ver o que rolou:** 📋 Ver histórico

---

## Compatibilidade

- Glyphs 3 e Glyphs 4
- macOS com Git instalado (padrão em Macs com Xcode Command Line Tools)
- Python 3 (já incluso no Glyphs)

---

## Licença

MIT — use, modifique e distribua à vontade.
