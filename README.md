# Ollama to Custom API Proxy

Claude Code'u Ollama aracılığıyla Fireworks, Together AI, veya herhangi bir OpenAI-compatible API'ye bağlamak için proxy.

## Neden?

- Ollama'nın cloud modelleri (kimi-k2.5:cloud gibi) sadece Ollama'nın kendi sunucularına bağlanır
- Bu proxy, Claude Code'un Anthropic API formatını OpenAI formatına çevirir
- Kendi Fireworks/Together AI deployment'ınızı kullanabilirsiniz

## Kurulum

### 1. Hızlı Kurulum

```bash
git clone https://github.com/user/ollama-to-customapi.git
cd ollama-to-customapi
./install.sh
```

### 2. Manuel Kurulum

```bash
# Python 3.12 gerekli (3.14 uvloop uyumsuzluğu var)
brew install python@3.12

# Virtual environment oluştur
python3.12 -m venv .venv
source .venv/bin/activate

# Bağımlılıkları kur
pip install -r requirements.txt

# Config dosyasını düzenle
cp config.example.yaml config.yaml
# config.yaml dosyasını kendi API key ve model bilgilerinle düzenle
```

## Konfigürasyon

`config.yaml` dosyasını düzenle:

```yaml
# Fireworks AI
provider: fireworks
api_key: fw_YOUR_API_KEY
model: accounts/YOUR_ACCOUNT/deployments/YOUR_DEPLOYMENT
# veya public model: accounts/fireworks/models/kimi-k2p5

# Alternatif: Together AI
# provider: together
# api_key: YOUR_TOGETHER_KEY
# model: meta-llama/Llama-3-70b-chat-hf
```

## Kullanım

### 1. Proxy'yi Başlat

```bash
# Foreground
./start.sh

# Background (daemon mode)
./start.sh --daemon

# Logları izle
tail -f logs/proxy.log
```

### 2. Claude Code'u Bağla

```bash
export OLLAMA_HOST=http://localhost:4000
ollama launch claude --model kimi-k2.5:cloud
```

Veya tek satırda:

```bash
OLLAMA_HOST=http://localhost:4000 ollama launch claude --model kimi-k2.5:cloud
```

### 3. Proxy'yi Durdur

```bash
./stop.sh
```

## Desteklenen Özellikler

- [x] Text completion (streaming & non-streaming)
- [x] Tool calling (Edit, Read, Bash, etc.)
- [x] System prompts
- [x] Multi-turn conversations
- [x] Tool results handling

## Provider Desteği

| Provider | Durum | Notlar |
|----------|-------|--------|
| Fireworks AI | ✅ Tam destek | En iyi performans |
| Together AI | ✅ Tam destek | - |
| OpenRouter | ✅ Tam destek | - |
| Groq | ⚠️ Kısmi | Tool calling sınırlı |
| Local (Ollama) | ❌ | Zaten Ollama kullanılıyor |

## Sorun Giderme

### "context_management" hatası

Bu hata, desteklenmeyen parametrelerin API'ye gönderildiğini gösterir. Proxy otomatik olarak bunları filtreler, ama hala görüyorsanız:

```bash
# Proxy'yi yeniden başlat
./stop.sh && ./start.sh
```

### Port 4000 kullanımda

```bash
# Hangi process kullanıyor?
lsof -i :4000

# Farklı port kullan
PORT=4001 ./start.sh
export OLLAMA_HOST=http://localhost:4001
```

### Tool detayları görünmüyor

Streaming response formatı sorunlu olabilir. Non-streaming dene:

```bash
# config.yaml'da
force_non_streaming: true
```

## Geliştirme

```bash
# Debug mode
DEBUG=1 ./start.sh

# Test
python -m pytest tests/
```

## Lisans

MIT
