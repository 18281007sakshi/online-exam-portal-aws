import boto3, os, json
from botocore.exceptions import ClientError

S3_BUCKET = os.getenv("S3_BUCKET", "online-exam-portal-bucket")
s3 = boto3.client("s3", region_name=os.getenv("AWS_REGION", "us-east-1"))

def upload_json_to_s3(obj: dict, key: str) -> str:
    body = json.dumps(obj).encode("utf-8")
    try:
        s3.put_object(Bucket=S3_BUCKET, Key=key, Body=body, ContentType="application/json")
    except ClientError as e:
        # bubble up for the caller to handle
        raise
    return f"s3://{S3_BUCKET}/{key}"
