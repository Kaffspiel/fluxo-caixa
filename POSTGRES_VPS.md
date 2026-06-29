# Configurar PostgreSQL na VPS para o Fluxo de Caixa

---

## 1. Criar o banco pelo EasyPanel

1. Acesse o painel do **EasyPanel**
2. Navegue até **Databases** → **Create Database**
3. Configure:
   - **Tipo:** PostgreSQL
   - **Nome:** `fluxo_caixa`
   - **Usuário:** `postgres` (ou crie um específico)
   - **Senha:** defina uma senha segura (ex: `Fluxo@2026!`)
4. Clique em **Create**
5. Anote os dados de conexão:
   - Host (IP da VPS)
   - Porta (geralmente `5432`)
   - Database: `fluxo_caixa`
   - Usuário e senha

---

## 2. Atualizar configuração local

Edite o arquivo `backend/.env` no seu projeto:

```env
DATABASE_URL=postgresql+asyncpg://postgres:SUA-SENHA@IP-DA-VPS:5432/fluxo_caixa
DATABASE_URL_SYNC=postgresql://postgres:SUA-SENHA@IP-DA-VPS:5432/fluxo_caixa
EVOLUTION_API_URL=http://localhost:8080
EVOLUTION_API_KEY=
WHATSAPP_INSTANCE=fluxo-caixa
WHATSAPP_ADMIN_NUMBERS=SEU-NUMERO-WHATSAPP
SECRET_KEY=gerar-uma-chave-aleatoria-aqui
DEBUG=False
```

Substitua:
- `SUA-SENHA` — senha definida no EasyPanel
- `IP-DA-VPS` — IP da sua VPS
- `SEU-NUMERO-WHATSAPP` — número com código do país, ex: `5511999999999`

---

## 3. Liberar acesso externo (se necessário)

Se for conectar de fora da VPS, no EasyPanel:

1. Vá em **Databases** → selecione `fluxo_caixa`
2. Em **Access Control**, adicione o IP da sua máquina local
3. Ou libere `0.0.0.0/0` com autenticação por senha

---

## 4. Testar conexão

```bash
cd ~/repositorios/fluxo-caixa/backend
pip install asyncpg psycopg2-binary

# Testar
python -c "
import asyncio
import asyncpg
import sys

async def test():
    conn = await asyncpg.connect(
        user='postgres',
        password='SUA-SENHA',
        host='IP-DA-VPS',
        port=5432,
        database='fluxo_caixa'
    )
    print('Conexão OK!')
    await conn.close()

asyncio.run(test())
"
```

---

## 5. Rodar o backend com PostgreSQL

```bash
cd ~/repositorios/fluxo-caixa/backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

O servidor criará automaticamente as tabelas ao iniciar.

---

## 6. (Opcional) Docker local só com backend

Se quiser rodar o backend em container apontando pro banco da VPS:

```bash
docker run -d \
  --name fluxo-caixa \
  -p 8000:8000 \
  -e DATABASE_URL="postgresql+asyncpg://postgres:SUA-SENHA@IP-DA-VPS:5432/fluxo_caixa" \
  -e DATABASE_URL_SYNC="postgresql://postgres:SUA-SENHA@IP-DA-VPS:5432/fluxo_caixa" \
  fluxo-caixa-backend
```

---

## Resumo

| Etapa | Ação |
|-------|------|
| 1 | Criar banco PostgreSQL no EasyPanel |
| 2 | Anotar dados de conexão |
| 3 | Atualizar `.env` local |
| 4 | Liberar acesso no firewall da VPS |
| 5 | Rodar `uvicorn` e testar |
