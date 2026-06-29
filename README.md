# Fluxo de Caixa - Edu & Fernanda

Sistema web + WhatsApp para gestão financeira automatizada.

## Tecnologias

- **Backend**: Python + FastAPI + SQLAlchemy (async)
- **Frontend**: Bootstrap 5 + Chart.js (SPA)
- **Banco**: PostgreSQL
- **WhatsApp**: Evolution API

## Comandos WhatsApp

| Comando | Descrição |
|---------|-----------|
| `#saldo` | Saldo do mês atual |
| `#receita 1500.00 Salário` | Adicionar receita |
| `#despesa 50.00 Uber cat:Transporte` | Adicionar despesa com categoria |
| `#resumo` | Resumo detalhado do mês |
| `#categorias` | Listar todas as categorias |
| `#ajuda` | Listar comandos disponíveis |

## Como usar

```bash
# Subir tudo
docker compose up -d

# Acessar
http://localhost:8000

# Importar planilha
# Vá em "Importar" no menu ou POST /reports/import-xlsx
```

## Configuração

1. Copie `.env.example` para `.env` e configure:
   - `EVOLUTION_API_KEY`: chave da API Evolution
   - `WHATSAPP_ADMIN_NUMBERS`: números de WhatsApp autorizados
2. Suba os containers: `docker compose up -d`
3. Conecte sua instância Evolution ao WhatsApp com o QR Code
4. Importe sua planilha na interface web
