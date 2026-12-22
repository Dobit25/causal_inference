"""One authorized synthetic provider attempt, with a durable no-retry lock."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from fourgraph.semantic_stress_pair_v2 import planned_requests
from fourgraph.semantic_stress_tooling import digest, tier1

MAN = ROOT / 'data/manifests'
READY = MAN / 'p1_v4_semantic_stress_pair_v2_readiness.json'
PREFIX = 'p1_v4_semantic_stress_provider_preflight_'

def sha(body):
    return hashlib.sha256(body).hexdigest()

def save(suffix, value):
    with (MAN / (PREFIX + suffix + '.json')).open('x', encoding='utf-8', newline='\n') as out:
        out.write(json.dumps(value, sort_keys=True, indent=2) + '\n')

def key():
    if os.environ.get('OPENAI_API_KEY'):
        return os.environ['OPENAI_API_KEY']
    path = ROOT / '.env'
    if path.is_file():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('OPENAI_API_KEY='):
                return line.split('=', 1)[1].strip().strip('"').strip("'")
    raise RuntimeError('Missing API credential')

def plan():
    readiness = READY.read_bytes()
    audit = json.loads(readiness)
    if audit['status'] != 'PASS_DEV_PAIR_READINESS':
        raise ValueError('DEV readiness gate not passed')
    for path, expected in audit['dependencies_sha256'].items():
        if sha((ROOT / path).read_bytes()) != expected:
            raise ValueError('DEV dependency hash drift: '+path)
    schema_path = ROOT / 'schemas/p1_v4_semantic_stress_dev_response.schema.json'
    sentence = 'In the fictional test apparatus, the copper dial directly drives the amber lamp.'
    task = {'input_id':'SYNTHETIC_PREFLIGHT_ONLY','text':sentence,'text_sha256':digest(sentence),
            'requested_pair':{'pair_id':'pair_001','A':'copper dial','B':'amber lamp'},
            'sentences':[{'sentence_id':'S001','text':sentence,'start':0,'end':len(sentence)}]}
    request = planned_requests([task],json.loads(schema_path.read_bytes()))[0]
    return task, request, {
        'status':'ONE_SYNTHETIC_ATTEMPT_ONLY','explicit_user_authorization':True,
        'logical_id':request['logical_id'],'attempt_ceiling':1,'automatic_retries':0,
        'request_hash':request['request_hash'],'readiness_sha256':sha(readiness),
        'schema_sha256':sha(schema_path.read_bytes()),'runner_sha256':sha(Path(__file__).read_bytes()),
        'max_output_tokens':8192,'truncation':'disabled','store':False,'service_tier':'default',
        'evaluation_inputs_allowed':0,'evaluation_gold_allowed':0,'study_calls_allowed':0}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute-one', action='store_true')
    args = parser.parse_args()
    task, record, auth = plan()
    if not args.execute_one:
        print(json.dumps(auth, indent=2))
        return
    import openai
    import jiter
    if (Path(sys.executable).resolve() != Path(r'D:\Coding\Anaconda\envs\cau\python.exe').resolve()
        or sys.version.split()[0] != '3.10.21' or openai.__version__ != '3.6.0'
        or jiter.__version__ != '0.16.0'):
        raise RuntimeError('canonical cau runtime drift')
    client = openai.OpenAI(api_key=key(), base_url='https://api.openai.com/v1', max_retries=0, timeout=60)
    save('authorization',auth)
    # Reserve before dispatch; if interrupted, no second request is permitted.
    save('attempt',{'status':'RESERVED_BEFORE_DISPATCH','request_hash':record['request_hash']})
    started = time.perf_counter()
    result = {'status':'FAIL_PROVIDER_PREFLIGHT','request_hash':record['request_hash'],'attempts':1,
              'study_calls':0,'evaluation_inputs_read':0,'evaluation_gold_read':0}
    req = record['request']
    try:
        response = client.responses.create(
            model=req['model'], input=req['prompt'], reasoning={'effort':req['reasoning_effort']},
            max_output_tokens=auth['max_output_tokens'], truncation=auth['truncation'],
            service_tier=auth['service_tier'], store=False,
            text={'format':{'type':'json_schema','name':'p1_v4_semantic_stress_response',
                            'strict':True,'schema':req['schema']}})
        result.update(request_id=response._request_id, model=response.model, response_status=response.status)
        if response.usage:
            usage = response.usage
            result.update(input_tokens=usage.input_tokens,output_tokens=usage.output_tokens,total_tokens=usage.total_tokens,
                          reasoning_tokens=getattr(usage.output_tokens_details,'reasoning_tokens',None))
        raw = response.output_text or ''
        result['response_sha256'] = sha(raw.encode())
        result['tier1'] = tier1(json.loads(raw), task)
        result['context_check'] = 'completed_with_truncation_disabled' if response.status == 'completed' else 'not_verified'
        if (response.status == 'completed' and response.model == req['model'] and response._request_id
            and result['tier1']['pass'] and all(type(result.get(k)) is int for k in ('input_tokens','output_tokens','total_tokens'))
            and result['input_tokens']+result['output_tokens']==result['total_tokens']):
            result['status'] = 'PASS_PROVIDER_PREFLIGHT'
    except Exception as exc:
        body = getattr(exc,'body',None)
        result.update(error_type=type(exc).__name__, http_status=getattr(exc,'status_code',None),
                      error_code=getattr(exc,'code',None))
        if getattr(exc,'request_id',None):
            result['request_id'] = exc.request_id
        if isinstance(body,dict) and isinstance(body.get('param'),str):
            result['error_param'] = body['param']
    result['latency_ms'] = round((time.perf_counter()-started)*1000)
    save('audit',result)
    print(json.dumps(result,indent=2))
    if result['status'] != 'PASS_PROVIDER_PREFLIGHT':
        raise SystemExit(1)

if __name__ == '__main__':
    main()
