"""Injected LangChain-compatible model boundary; no implicit model calls."""
import json
from typing import Protocol
from .judge import prompt, validate_decision

class ChatModel(Protocol):
    def invoke(self, messages: list): ...

class ModelInterface:
    def __init__(self, client: ChatModel, *, provider: str, model: str):
        if not provider or not model:
            raise ValueError('Explicit provider and model names required')
        self.client = client
        self.config = {'provider': provider, 'model': model, 'interface': 'invoke-v1',
                       'temperature':getattr(client,'temperature',None),
                       'max_output_tokens':getattr(client,'max_output_tokens',None),
                       'timeout':getattr(client,'timeout',None),'max_retries':getattr(client,'max_retries',None)}

    def invoke(self, instructions: str, data: str):
        response = self.client.invoke([('system', instructions), ('human', data)])
        content = response.content
        if isinstance(content, list):
            if any(not isinstance(block, dict) or block.get('type') not in ('text', 'thinking') for block in content):
                raise ValueError('Unsupported provider content blocks')
            content = ''.join(block['text'] for block in content if block['type'] == 'text')
        if not isinstance(content, str) or not content.strip():
            raise ValueError('Expected nonempty text response')
        return {'text': content, 'usage': getattr(response, 'usage_metadata', None),
                'cost': None, 'config': self.config.copy(),
                'response_metadata': {k:v for k,v in getattr(response,'response_metadata',{}).items() if k in ('model_name','finish_reason','model_provider')}}

    def judge(self, question, answer, registry):
        request = prompt(question, answer, registry)
        result = self.invoke(request['instructions'], request['data'])
        decision = json.loads(result['text'])
        validate_decision(decision, answer, question)
        return {'decision': decision, 'raw': result, 'prompt_version': request['version']}


def google_client(*, model: str, backend: str, project: str | None = None,
                  location: str | None = None):
    """Optional factory. Credentials come from environment/ADC, never this config.

    Install langchain-google-genai >=4 for the unified Gemini/Vertex integration.
    The caller owns version pinning and credentials before any real run.
    """
    if not model or backend not in ('gemini', 'vertex'):
        raise ValueError('Explicit model and gemini/vertex backend required')
    if backend == 'vertex' and not project:
        raise ValueError('Vertex project required')
    from pathlib import Path
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[2] / ".env", override=False)
    from langchain_google_genai import ChatGoogleGenerativeAI
    options = {'model': model, 'vertexai': backend == 'vertex',
               'temperature': 0, 'timeout': 60, 'max_retries': 0,
               'max_output_tokens': 8192, 'response_mime_type': 'application/json'}
    if backend == 'vertex':
        options['project'] = project
        if location:
            options['location'] = location
    return ChatGoogleGenerativeAI(**options)
