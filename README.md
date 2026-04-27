# 🍳 PinBot Cozinha Inteligente — App Local

App desktop que busca produtos de cozinha na Magalu com seu link de
afiliado e posta automaticamente no Pinterest via Selenium (sem precisar
de API key ou conta developer).

---

## 🚀 Como instalar e rodar

### Windows (recomendado)
Dê duplo clique em **`INICIAR.bat`** — ele instala tudo e abre o app.

### Manual (qualquer sistema)
```bash
pip install -r requirements.txt
python app.py
```

> **Requisito:** Python 3.10+ instalado. Baixe em https://python.org

---

## ⚙️ Configuração na primeira vez

Preencha os campos na coluna esquerda do app:

| Campo | O que colocar |
|-------|---------------|
| **ID da loja afiliada** | Seu ID da Magazine Você (ex: `magazinecmaprodutos`) |
| **E-mail do Pinterest** | E-mail da sua conta Pinterest |
| **Senha do Pinterest** | Sua senha do Pinterest |
| **Nome do board** | Nome EXATO do board onde vai postar (ex: `Cozinha Inteligente`) |
| **Máx. pins por sessão** | Quantos pins postar de uma vez (recomendo 3) |

Clique em **💾 Salvar configurações** — fica salvo para as próximas vezes.

---

## 📋 Como usar

1. Clique em **🔍 Buscar Produtos** — o bot varre a Magalu
2. Clique em um produto da lista para ver o preview e editar o copy
3. Selecione os produtos que quer postar (Ctrl+clique para múltiplos)
4. Clique em **🚀 Postar Selecionados**
5. O Chrome vai abrir automaticamente, fazer login e postar os pins

---

## 💡 Dicas

- **Primeira execução:** o Chrome vai abrir visivelmente para você poder
  resolver captcha ou verificação 2FA se o Pinterest pedir
- **Itens em verde** na lista = pin postado com sucesso
- **Itens em vermelho** = falha no post
- O título e a descrição são **editáveis** antes de postar
- O histórico evita repostar o mesmo produto futuramente

---

## 🔒 Segurança

- Email e senha ficam salvos **localmente** no `config.json`
- Nunca compartilhe o `config.json`
- O bot acessa o Pinterest como se fosse você navegando normalmente
