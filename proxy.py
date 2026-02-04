#!/usr/bin/env python3
"""
Ollama to Custom API Proxy

Converts Anthropic API format to OpenAI format for use with Fireworks, Together AI,
or any OpenAI-compatible API endpoint. Supports reasoning models like Kimi K2.5.

Features:
- Text completion (streaming & non-streaming)
- Tool calling (full Anthropic tool_use format)
- Reasoning content support (for Kimi, DeepSeek, etc.)
- System prompts
- Multi-turn conversations
"""

from flask import Flask, request, Response
import requests
import json
import uuid
import sys
import os
import yaml

app = Flask(__name__)

# Load configuration
CONFIG_PATH = os.environ.get('CONFIG_PATH', 'config.yaml')
DEBUG = os.environ.get('DEBUG', '0') == '1'

def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH) as f:
            return yaml.safe_load(f)
    # Fallback to environment variables
    return {
        'provider': os.environ.get('PROVIDER', 'fireworks'),
        'api_key': os.environ.get('API_KEY', ''),
        'model': os.environ.get('MODEL', ''),
        'base_url': os.environ.get('BASE_URL', ''),
    }

config = load_config()

# Provider configurations
PROVIDERS = {
    'fireworks': {
        'base_url': 'https://api.fireworks.ai/inference/v1',
    },
    'together': {
        'base_url': 'https://api.together.xyz/v1',
    },
    'openrouter': {
        'base_url': 'https://openrouter.ai/api/v1',
    },
    'groq': {
        'base_url': 'https://api.groq.com/openai/v1',
    },
    'deepinfra': {
        'base_url': 'https://api.deepinfra.com/v1/openai',
    },
}

provider = config.get('provider', 'fireworks')
provider_config = PROVIDERS.get(provider, {})

API_KEY = config.get('api_key', '')
MODEL = config.get('model', '')
BASE_URL = config.get('base_url') or provider_config.get('base_url', '')
COMPLETIONS_URL = f"{BASE_URL}/chat/completions"

# Parameters to drop (not supported by OpenAI-compatible APIs)
PARAMS_TO_DROP = [
    'context_management', 'metadata', 'user', 'stream_options',
    'service_tier', 'parallel_tool_calls', 'store', 'reasoning_effort',
    'anthropic_version', 'thinking', 'output_config'
]

def log(msg):
    if DEBUG:
        print(f"[DEBUG] {msg}", file=sys.stderr)

def convert_anthropic_tools_to_openai(tools):
    """Convert Anthropic tool format to OpenAI function format"""
    if not tools:
        return None
    openai_tools = []
    for tool in tools:
        openai_tool = {
            "type": "function",
            "function": {
                "name": tool.get("name", ""),
                "description": tool.get("description", ""),
                "parameters": tool.get("input_schema", {})
            }
        }
        openai_tools.append(openai_tool)
    return openai_tools

def convert_anthropic_to_openai(data):
    """Convert Anthropic API request format to OpenAI format"""
    messages = []

    # Handle system message
    if 'system' in data:
        system_content = data['system']
        if isinstance(system_content, list):
            system_text = ' '.join([s.get('text', '') for s in system_content if isinstance(s, dict)])
        else:
            system_text = system_content
        messages.append({"role": "system", "content": system_text})

    # Convert messages
    for msg in data.get('messages', []):
        role = msg.get('role', 'user')
        content = msg.get('content', '')

        if isinstance(content, list):
            text_parts = []
            tool_results = []
            tool_uses = []

            for part in content:
                if isinstance(part, dict):
                    part_type = part.get('type', '')
                    if part_type == 'text':
                        text_parts.append(part.get('text', ''))
                    elif part_type == 'tool_use':
                        tool_id = part.get('id', f"call_{uuid.uuid4().hex[:8]}")
                        log(f"Tool use in history: id={tool_id}, name={part.get('name')}")
                        tool_uses.append({
                            "id": tool_id,
                            "type": "function",
                            "function": {
                                "name": part.get('name', ''),
                                "arguments": json.dumps(part.get('input', {}))
                            }
                        })
                    elif part_type == 'tool_result':
                        result_content = part.get('content', '')
                        # Handle various content formats
                        if isinstance(result_content, list):
                            texts = [p.get('text', str(p)) for p in result_content if isinstance(p, dict)]
                            result_content = '\n'.join(texts) if texts else json.dumps(result_content)
                        elif not isinstance(result_content, str):
                            result_content = json.dumps(result_content)

                        log(f"Tool result: id={part.get('tool_use_id')}, len={len(result_content)}")

                        tool_results.append({
                            "tool_call_id": part.get('tool_use_id', ''),
                            "role": "tool",
                            "content": result_content
                        })
                else:
                    text_parts.append(str(part))

            # Handle assistant with tool_use
            if role == 'assistant' and tool_uses:
                assistant_msg = {"role": "assistant", "content": '\n'.join(text_parts) if text_parts else None}
                assistant_msg["tool_calls"] = tool_uses
                messages.append(assistant_msg)
                continue

            # Handle tool results
            if tool_results:
                for tr in tool_results:
                    messages.append(tr)
                continue

            content = '\n'.join(text_parts) if text_parts else ''

        if content:
            messages.append({"role": role, "content": content})

    openai_data = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": data.get('max_tokens', 4096),
        "temperature": data.get('temperature', 0.7),
        "top_p": data.get('top_p', 1.0),
    }

    # Convert tools
    if 'tools' in data and data['tools']:
        openai_tools = convert_anthropic_tools_to_openai(data['tools'])
        if openai_tools:
            openai_data['tools'] = openai_tools
            openai_data['tool_choice'] = 'auto'

            # Add hint to system message for better tool usage
            if openai_data['messages'] and openai_data['messages'][0].get('role') == 'system':
                openai_data['messages'][0]['content'] += "\n\nIMPORTANT: When the user asks to read a file, edit a file, or run a command, you MUST use the appropriate tool. Do not just describe what you would do - actually call the tool."

    if data.get('stream'):
        openai_data['stream'] = True

    return openai_data

def convert_openai_to_anthropic(openai_resp):
    """Convert OpenAI API response to Anthropic format"""
    resp_data = openai_resp.json() if hasattr(openai_resp, 'json') else openai_resp

    content_blocks = []
    stop_reason = "end_turn"

    if 'choices' in resp_data and len(resp_data['choices']) > 0:
        choice = resp_data['choices'][0]
        message = choice.get('message', {})

        # Handle text content (check both 'content' and 'reasoning_content')
        text = message.get('content') or message.get('reasoning_content') or ''
        if text:
            content_blocks.append({"type": "text", "text": text})

        # Handle tool calls
        if message.get('tool_calls'):
            stop_reason = "tool_use"
            for tc in message['tool_calls']:
                func = tc.get('function', {})
                try:
                    args = json.loads(func.get('arguments', '{}'))
                except:
                    args = {}
                content_blocks.append({
                    "type": "tool_use",
                    "id": tc.get('id', f"toolu_{uuid.uuid4().hex[:24]}"),
                    "name": func.get('name', ''),
                    "input": args
                })

        finish_reason = choice.get('finish_reason', '')
        if finish_reason == 'stop':
            stop_reason = "end_turn"
        elif finish_reason == 'length':
            stop_reason = "max_tokens"
        elif finish_reason == 'tool_calls':
            stop_reason = "tool_use"

    if not content_blocks:
        content_blocks = [{"type": "text", "text": ""}]

    model_name = MODEL.split('/')[-1] if '/' in MODEL else MODEL

    return {
        "id": f"msg_{uuid.uuid4().hex[:24]}",
        "type": "message",
        "role": "assistant",
        "content": content_blocks,
        "model": model_name,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {
            "input_tokens": resp_data.get('usage', {}).get('prompt_tokens', 0),
            "output_tokens": resp_data.get('usage', {}).get('completion_tokens', 0)
        }
    }

@app.route('/', methods=['HEAD', 'GET'])
def root():
    return '', 200

@app.route('/v1/messages', methods=['POST'])
def anthropic_messages():
    """Handle Anthropic Messages API requests"""
    data = request.get_json()

    log(f"Request: stream={data.get('stream')}, tools={len(data.get('tools', []))}")

    # Drop unsupported params
    for param in PARAMS_TO_DROP:
        data.pop(param, None)

    openai_data = convert_anthropic_to_openai(data)

    headers = {
        'Authorization': f'Bearer {API_KEY}',
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }

    is_stream = data.get('stream', False)

    if is_stream:
        openai_data['stream'] = True

        def generate():
            msg_id = f"msg_{uuid.uuid4().hex[:24]}"
            model_name = MODEL.split('/')[-1] if '/' in MODEL else MODEL

            # message_start
            yield f"event: message_start\ndata: {json.dumps({'type': 'message_start', 'message': {'id': msg_id, 'type': 'message', 'role': 'assistant', 'content': [], 'model': model_name, 'stop_reason': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}})}\n\n"

            # Track state
            text_started = False
            tool_calls = {}
            tool_indices = {}
            current_index = 0
            has_tool_calls = False
            total_tokens = 0

            try:
                with requests.post(COMPLETIONS_URL, json=openai_data, headers=headers, stream=True, timeout=300) as r:
                    for line in r.iter_lines():
                        if not line:
                            continue
                        line_str = line.decode('utf-8')
                        if not line_str.startswith('data: '):
                            continue

                        chunk_data = line_str[6:]
                        if chunk_data == '[DONE]':
                            # Close any open text block
                            if text_started:
                                yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': 0})}\n\n"

                            # Close any open tool blocks
                            for tc_id, idx in tool_indices.items():
                                yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': idx})}\n\n"

                            stop_reason = "tool_use" if has_tool_calls else "end_turn"
                            yield f"event: message_delta\ndata: {json.dumps({'type': 'message_delta', 'delta': {'stop_reason': stop_reason}, 'usage': {'output_tokens': total_tokens}})}\n\n"
                            yield f"event: message_stop\ndata: {json.dumps({'type': 'message_stop'})}\n\n"
                            break

                        try:
                            chunk = json.loads(chunk_data)
                            if 'choices' not in chunk or not chunk['choices']:
                                continue

                            choice = chunk['choices'][0]
                            delta = choice.get('delta', {})

                            # Handle text content (check both 'content' and 'reasoning_content' for reasoning models)
                            text_content = delta.get('content') or delta.get('reasoning_content') or ''
                            if text_content:
                                if not text_started:
                                    yield f"event: content_block_start\ndata: {json.dumps({'type': 'content_block_start', 'index': 0, 'content_block': {'type': 'text', 'text': ''}})}\n\n"
                                    text_started = True
                                    current_index = 1

                                yield f"event: content_block_delta\ndata: {json.dumps({'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': text_content}})}\n\n"
                                total_tokens += 1

                            # Handle tool calls
                            if delta.get('tool_calls'):
                                has_tool_calls = True
                                for tc in delta['tool_calls']:
                                    tc_id = tc.get('id', '').strip()
                                    tc_idx = tc.get('index', 0)
                                    func = tc.get('function', {})

                                    if tc_id and tc_id not in tool_calls:
                                        tool_calls[tc_id] = {'name': func.get('name', ''), 'arguments': ''}
                                        tool_indices[tc_id] = current_index

                                        yield f"event: content_block_start\ndata: {json.dumps({'type': 'content_block_start', 'index': current_index, 'content_block': {'type': 'tool_use', 'id': tc_id, 'name': func.get('name', ''), 'input': {}}})}\n\n"
                                        current_index += 1

                                    if func.get('arguments'):
                                        target_id = tc_id
                                        if not target_id:
                                            for tid, tidx in tool_indices.items():
                                                if tidx == tc_idx + (1 if text_started else 0):
                                                    target_id = tid
                                                    break

                                        if target_id and target_id in tool_calls:
                                            tool_calls[target_id]['arguments'] += func['arguments']
                                            idx = tool_indices[target_id]
                                            yield f"event: content_block_delta\ndata: {json.dumps({'type': 'content_block_delta', 'index': idx, 'delta': {'type': 'input_json_delta', 'partial_json': func['arguments']}})}\n\n"
                                            total_tokens += 1

                        except Exception as e:
                            log(f"Stream parse error: {e}")

            except Exception as e:
                log(f"Request error: {e}")
                yield f"event: error\ndata: {json.dumps({'type': 'error', 'error': {'type': 'api_error', 'message': str(e)}})}\n\n"

        return Response(generate(), content_type='text/event-stream')
    else:
        resp = requests.post(COMPLETIONS_URL, json=openai_data, headers=headers, timeout=300)
        anthropic_resp = convert_openai_to_anthropic(resp)
        log(f"Response: {[c.get('type') for c in anthropic_resp.get('content', [])]}")
        return json.dumps(anthropic_resp), 200, {'Content-Type': 'application/json'}

@app.route('/v1/chat/completions', methods=['POST'])
def chat_completions():
    """Pass-through for OpenAI-compatible requests"""
    data = request.get_json()

    for param in PARAMS_TO_DROP:
        data.pop(param, None)

    data['model'] = MODEL

    headers = {
        'Authorization': f'Bearer {API_KEY}',
        'Content-Type': 'application/json'
    }

    if data.get('stream', False):
        def generate():
            with requests.post(COMPLETIONS_URL, json=data, headers=headers, stream=True, timeout=300) as r:
                for chunk in r.iter_content(chunk_size=None):
                    if chunk:
                        yield chunk
        return Response(generate(), content_type='text/event-stream')
    else:
        resp = requests.post(COMPLETIONS_URL, json=data, headers=headers, timeout=300)
        return Response(resp.content, status=resp.status_code, content_type='application/json')

@app.route('/v1/models', methods=['GET'])
def list_models():
    """List available models"""
    model_name = MODEL.split('/')[-1] if '/' in MODEL else MODEL
    return json.dumps({
        "data": [
            {"id": model_name, "object": "model", "owned_by": provider},
            {"id": f"{model_name}:cloud", "object": "model", "owned_by": provider}
        ],
        "object": "list"
    })

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return json.dumps({
        "status": "healthy",
        "provider": provider,
        "model": MODEL,
        "base_url": BASE_URL
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 4000))

    if not API_KEY:
        print("ERROR: No API key configured. Set api_key in config.yaml or API_KEY env var.")
        sys.exit(1)

    if not MODEL:
        print("ERROR: No model configured. Set model in config.yaml or MODEL env var.")
        sys.exit(1)

    print(f"Starting Ollama-to-CustomAPI Proxy")
    print(f"  Provider: {provider}")
    print(f"  Model: {MODEL}")
    print(f"  Base URL: {BASE_URL}")
    print(f"  Port: {port}")
    print(f"  Debug: {DEBUG}")
    print()
    print(f"Connect with: OLLAMA_HOST=http://localhost:{port} ollama launch claude")
    print()

    app.run(host='0.0.0.0', port=port, threaded=True)
