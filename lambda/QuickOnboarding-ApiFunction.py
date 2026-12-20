import json, os, uuid, boto3
from botocore.config import Config

s3 = boto3.client(
    's3',
    region_name='ap-south-1',
    endpoint_url='https://s3.ap-south-1.amazonaws.com',
    config=Config(signature_version='s3v4')
)
table = boto3.resource('dynamodb').Table(os.environ['TABLE'])
sfn = boto3.client('stepfunctions')
def reply(code, obj):
    return {'statusCode': code, 'headers': {'Content-Type':'application/json','Access-Control-Allow-Origin':'*'}, 'body': json.dumps(obj)}
def handler(event, context):
    try:
        method = event.get('requestContext', {}).get('http', {}).get('method', 'POST')
        path = event.get('rawPath', '/')
        body = json.loads(event.get('body') or '{}')
        if method == 'POST' and path.endswith('/applications'):
            name = str(body.get('customerName', '')).strip()
            if not name: return reply(400, {'error': 'customerName required'})
            app = str(uuid.uuid4())
            key = 'applications/' + app + '/identity.png'
            table.put_item(Item={'applicationId':app,'customerName':name,'onboardingStatus':'AWAITING_UPLOAD'})
            url = s3.generate_presigned_url('put_object', Params={'Bucket':os.environ['BUCKET'],'Key':key,'ContentType':'image/png'}, ExpiresIn=600)
            return reply(201, {'applicationId':app,'documentKey':key,'uploadUrl':url,'uploadContentType':'image/png'})
        if method == 'POST' and path.endswith('/start'):
            app = str(body['applicationId'])
            record = table.get_item(Key={'applicationId':app}).get('Item')
            if not record: return reply(404, {'error':'Unknown application'})
            key = 'applications/' + app + '/identity.png'
            s3.head_object(Bucket=os.environ['BUCKET'], Key=key)
            inp = {'applicationId':app,'customerName':record['customerName'],'customerReference':str(body.get('customerReference','CUST001')),'documentKey':key}
            execution = sfn.start_execution(stateMachineArn=os.environ['WORKFLOW'],input=json.dumps(inp))
            return reply(202, {'executionArn':execution['executionArn'],'applicationId':app})
        if method == 'GET' and '/applications/' in path:
            app = path.rsplit('/',1)[-1]
            item = table.get_item(Key={'applicationId':app}).get('Item')
            return reply(200 if item else 404, item or {'error':'Not found'})
        return reply(404, {'error':'Unknown route'})
    except Exception as exc:
        print('Request failed:',type(exc).__name__,str(exc))
        return reply(400, {'error':type(exc).__name__,'detail':str(exc)[:200]})
