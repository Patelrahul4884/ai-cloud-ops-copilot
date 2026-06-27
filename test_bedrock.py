import boto3
import json

client = boto3.client(
    "bedrock-runtime",
    region_name="us-east-1"
)

body = json.dumps({
    "messages": [
        {
            "role": "user",
            "content": [{"text": "Say hello"}]
        }
    ]
})

try:
    response = client.invoke_model(
        modelId="amazon.nova-2-lite-v1:0",
        body=body
    )
    print("SUCCESS:")
    print(response["body"].read().decode())
except Exception as e:
    print(f"FAILED: {e}")