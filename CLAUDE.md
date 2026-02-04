# Agent Setup Instructions

Bu projeyi kurmak için aşağıdaki adımları takip et.

## 1. Kurulum

```bash
./install.sh
```

## 2. Config Oluştur

Kullanıcıdan şu bilgileri iste:

1. **Provider**: Hangi API provider kullanılacak?
   - `fireworks` (Fireworks AI)
   - `together` (Together AI)
   - `openrouter` (OpenRouter)
   - `groq` (Groq)
   - `deepinfra` (DeepInfra)
   - `custom` (Özel endpoint)

2. **API Key**: Provider'ın API anahtarı

3. **Model**: Kullanılacak model
   - Fireworks: `accounts/fireworks/models/kimi-k2p5` veya custom deployment path
   - Together: `meta-llama/Llama-3.3-70B-Instruct-Turbo`
   - OpenRouter: `anthropic/claude-3-opus`
   - Groq: `llama-3.3-70b-versatile`

4. **Base URL** (sadece `custom` provider için): API endpoint URL

Bilgileri aldıktan sonra `config.yaml` dosyasını oluştur:

```yaml
provider: <provider>
api_key: <api_key>
model: <model>
# base_url: <url>  # sadece custom provider için
```

## 3. Proxy'yi Başlat

```bash
./start.sh --daemon
```

## 4. Test Et

```bash
curl http://localhost:4000/health
```

## 5. Claude Code'u Bağla

Kullanıcıya şunu söyle:

```bash
OLLAMA_HOST=http://localhost:4000 ollama launch claude
```

## Sorun Giderme

- Port 4000 kullanımdaysa: `./stop.sh` ile durdur
- Config hatası varsa: `config.yaml` dosyasını kontrol et
- Debug için: `DEBUG=1 ./start.sh`
