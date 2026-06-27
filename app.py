import boto3

client = boto3.client(
    "bedrock-runtime",
    region_name="us-east-1"
)

prompt = """
Analyze this AWS incident.

EC2 CPU Utilization = 95%

Provide:
1. Root cause
2. Impact
3. Recommended action
"""

response = client.converse(
    modelId="amazon.nova-lite-v1:0",
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "text": prompt
                }
            ]
        }
    ]
)

print(
    response["output"]["message"]["content"][0]["text"]
)