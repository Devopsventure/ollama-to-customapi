# Ollama to Custom API Proxy

Claude Code'u Ollama aracılığıyla **Fireworks AI**, **Together AI**, **OpenRouter**, veya herhangi bir OpenAI-compatible API'ye bağlamak için proxy.

## Neden Gerekli?

- `ollama launch claude` komutu Claude Code'u Ollama üzerinden başlatır
- Ollama'nın cloud modelleri sadece Ollama'nın kendi sunucularına bağlanır
- Bu proxy ile **kendi API deployment'ınızı** (örn. Fireworks'teki Kimi K2.5) kullanabilirsiniz
- Anthropic API formatını OpenAI formatına çevirir
- **Reasoning modelleri** destekler (Kimi K2.5, DeepSeek, vs.)

## Desteklenen Özellikler

| Özellik | Durum |
|---------|-------|
| Text streaming | ✅ |
| Tool calling (Read, Edit, Bash, etc.) | ✅ |
| Tool result handling | ✅ |
| Reasoning content (`reasoning_content`) | ✅ |
| System prompts | ✅ |
| Multi-turn conversations | ✅ |

## Kurulum

### Hızlı Kurulum

```bash
git clone <repo-url>
cd ollama-to-customapi
./install.sh
```

### Manuel Kurulum

```bash
# Python 3.12 önerilir (3.14'te uvloop sorunu var)
brew install python@3.12

# Virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# Bağımlılıklar
pip install -r requirements.txt

# Config
cp config.example.yaml config.yaml
# config.yaml dosyasını düzenle
```

## Konfigürasyon

`config.yaml` dosyasını düzenle:

```yaml
# Provider seçenekleri: fireworks, together, openrouter, groq, deepinfra
provider: fireworks

# API anahtarınız
api_key: fw_YOUR_API_KEY

# Model (tam path)
# Fireworks public: accounts/fireworks/models/kimi-k2p5
# Fireworks deployment: accounts/YOUR_ACCOUNT/deployments/YOUR_DEPLOYMENT
model: accounts/fireworks/models/kimi-k2p5

# Özel base URL (sadece provider: custom için)
# base_url: https://your-endpoint.com/v1
```

### Provider Örnekleri

**Fireworks AI:**
```yaml
provider: fireworks
api_key: fw_xxx
model: accounts/fireworks/models/kimi-k2p5
```

**Together AI:**
```yaml
provider: together
api_key: xxx
model: meta-llama/Llama-3.3-70B-Instruct-Turbo
```

**OpenRouter:**
```yaml
provider: openrouter
api_key: sk-or-xxx
model: anthropic/claude-3-opus
```

## Kullanım

### 1. Proxy'yi Başlat

```bash
# Foreground
./start.sh

# Background (daemon)
./start.sh --daemon

# Debug mode
DEBUG=1 ./start.sh

# Farklı port
PORT=4001 ./start.sh
```

### 2. Claude Code'u Bağla

```bash
export OLLAMA_HOST=http://localhost:4000
ollama launch claude --model kimi-k2.5:cloud
```

Veya tek satırda:
```bash
OLLAMA_HOST=http://localhost:4000 ollama launch claude
```

### 3. Durdurmak için

```bash
./stop.sh
```

## Sorun Giderme

### Streaming çalışmıyor / Text görünmüyor

Reasoning modelleri (Kimi K2.5, DeepSeek) `content` yerine `reasoning_content` kullanır. Bu proxy her ikisini de destekler - güncel olduğundan emin olun.

### Tool'lar çağrılmıyor

Model tool kullanmayı tercih etmeyebilir. Debug mode ile kontrol edin:
```bash
DEBUG=1 ./start.sh
```

### "context_management" hatası

Desteklenmeyen parametreler otomatik filtrelenir. Proxy'yi yeniden başlatın.

### Port kullanımda

```bash
./stop.sh
# veya
lsof -i :4000
kill <PID>
```

## API Endpoints

| Endpoint | Açıklama |
|----------|----------|
| `POST /v1/messages` | Anthropic Messages API (Claude Code bunu kullanır) |
| `POST /v1/chat/completions` | OpenAI Chat API (pass-through) |
| `GET /v1/models` | Model listesi |
| `GET /health` | Sağlık kontrolü |

## Geliştirme

```bash
# Debug mode
DEBUG=1 python proxy.py

# Test
curl http://localhost:4000/health

# Tool test
curl -X POST http://localhost:4000/v1/messages \
  -H "Content-Type: application/json" \
  -d '{"model":"test","messages":[{"role":"user","content":"Hello"}],"max_tokens":50}'
```

## Lisans

MIT
