"""Responses adapter for an injected client. No credential loading or live CLI."""
import json
from .semantic_stress_pair_v2 import digest
from .semantic_stress_dispatch import Blocked


class ProviderAdapter:
    def __init__(self, client, bodies):
        if getattr(client, 'max_retries', None) != 0:
            raise Blocked('provider client must disable automatic retries')
        self.client = client
        self.bodies = bodies

    def __call__(self, row):
        body = self.bodies.get(row['logical_id'])
        if body is None or digest(body) != row['provider_body_hash']:
            raise Blocked('missing or changed provider body')
        response = self.client.responses.create(**body)
        raw = response.output_text or ''
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = None
        usage = response.usage
        measured = None if usage is None else {
            'input_tokens': usage.input_tokens, 'output_tokens': usage.output_tokens,
            'total_tokens': usage.total_tokens,
            'reasoning_tokens': getattr(getattr(usage,'output_tokens_details',None),'reasoning_tokens',None),
        }
        return {'request_id':getattr(response,'_request_id',None),
                'status':response.status if response.model == body['model'] else 'model_mismatch',
                'model':response.model,'raw_text':raw,'response':parsed,'usage':measured}
