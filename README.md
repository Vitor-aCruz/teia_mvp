# TEIA — Diagnóstico Curricular com IA (MVP)

## Pré-requisitos

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (`winget install --id=astral-sh.uv -e`)
- [Node.js](https://nodejs.org) 22.13+ ou 24.3+
- App **Expo Go** no celular, na mesma rede Wi-Fi do computador
- Chave gratuita do Groq: <https://console.groq.com> → **API Keys**

## Backend

```powershell
cd backend
copy .env.example .env      # cole sua chave em CHAVE_API_GROQ
uv sync
uv run --env-file .env uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Para conferir, abra <http://localhost:8000/docs>. Se o Windows pedir, permita o Python no firewall.

## Mobile

Em outro terminal:

```powershell
cd mobile
npm ci
npx expo start
```

Escaneie o QR code: no Android, pelo Expo Go; no iPhone, pela câmera. O app encontra a API sozinho, desde que ela esteja rodando no mesmo computador.
