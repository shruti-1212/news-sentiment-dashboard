"""
AWS Infrastructure Setup Script
Creates necessary AWS resources for the News Sentiment Dashboard
"""
import boto3
import json
import time
from botocore.exceptions import ClientError
from config import (
    DYNAMODB_TABLE_NAME, S3_BUCKET_NAME, CLOUDWATCH_LOG_GROUP,
    SNS_TOPIC_ARN, AWS_DEFAULT_REGION
)

def create_dynamodb_table():
    """Create DynamoDB table for storing sentiment analysis results"""
    dynamodb = boto3.client('dynamodb', region_name=AWS_DEFAULT_REGION)
    
    table_schema = {
        'TableName': DYNAMODB_TABLE_NAME,
        'KeySchema': [
            {
                'AttributeName': 'id',
                'KeyType': 'HASH'  # Partition key
            }
        ],
        'AttributeDefinitions': [
            {
                'AttributeName': 'id',
                'AttributeType': 'S'
            },
            {
                'AttributeName': 'topic',
                'AttributeType': 'S'
            },
            {
                'AttributeName': 'processedAt',
                'AttributeType': 'S'
            }
        ],
        'GlobalSecondaryIndexes': [
            {
                'IndexName': 'TopicIndex',
                'KeySchema': [
                    {
                        'AttributeName': 'topic',
                        'KeyType': 'HASH'
                    },
                    {
                        'AttributeName': 'processedAt',
                        'KeyType': 'RANGE'
                    }
                ],
                'Projection': {
                    'ProjectionType': 'ALL'
                },
                'ProvisionedThroughput': {
                    'ReadCapacityUnits': 5,
                    'WriteCapacityUnits': 5
                }
            }
        ],
        'BillingMode': 'PAY_PER_REQUEST'
    }
    
    try:
        # Check if table exists
        response = dynamodb.describe_table(TableName=DYNAMODB_TABLE_NAME)
        print(f"Table {DYNAMODB_TABLE_NAME} already exists")
        return response['Table']['TableArn']
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            # Table doesn't exist, create it
            try:
                response = dynamodb.create_table(**table_schema)
                print(f"Creating table {DYNAMODB_TABLE_NAME}...")
                
                # Wait for table to be created
                waiter = dynamodb.get_waiter('table_exists')
                waiter.wait(TableName=DYNAMODB_TABLE_NAME)
                
                print(f"Table {DYNAMODB_TABLE_NAME} created successfully")
                return response['TableDescription']['TableArn']
                
            except ClientError as create_error:
                print(f"Error creating table: {create_error}")
                raise
        else:
            print(f"Error checking table: {e}")
            raise

def create_s3_bucket():
    """Create S3 bucket for storing news data"""
    s3 = boto3.client('s3', region_name=AWS_DEFAULT_REGION)
    
    try:
        # Check if bucket exists
        s3.head_bucket(Bucket=S3_BUCKET_NAME)
        print(f"Bucket {S3_BUCKET_NAME} already exists")
        return f"s3://{S3_BUCKET_NAME}"
        
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            # Bucket doesn't exist, create it
            try:
                if AWS_DEFAULT_REGION == 'us-east-1':
                    s3.create_bucket(Bucket=S3_BUCKET_NAME)
                else:
                    s3.create_bucket(
                        Bucket=S3_BUCKET_NAME,
                        CreateBucketConfiguration={'LocationConstraint': AWS_DEFAULT_REGION}
                    )
                
                print(f"Bucket {S3_BUCKET_NAME} created successfully")
                
                # Enable versioning
                s3.put_bucket_versioning(
                    Bucket=S3_BUCKET_NAME,
                    VersioningConfiguration={'Status': 'Enabled'}
                )
                
                # Set up CORS for static website hosting
                cors_configuration = {
                    'CORSRules': [
                        {
                            'AllowedHeaders': ['*'],
                            'AllowedMethods': ['GET', 'HEAD'],
                            'AllowedOrigins': ['*'],
                            'ExposeHeaders': ['ETag'],
                            'MaxAgeSeconds': 3000
                        }
                    ]
                }
                s3.put_bucket_cors(Bucket=S3_BUCKET_NAME, CORSConfiguration=cors_configuration)
                
                return f"s3://{S3_BUCKET_NAME}"
                
            except ClientError as create_error:
                print(f"Error creating bucket: {create_error}")
                raise
        else:
            print(f"Error checking bucket: {e}")
            raise

def create_cloudwatch_log_group():
    """Create CloudWatch log group for Lambda logs"""
    logs = boto3.client('logs', region_name=AWS_DEFAULT_REGION)
    
    try:
        logs.create_log_group(logGroupName=CLOUDWATCH_LOG_GROUP)
        print(f"Log group {CLOUDWATCH_LOG_GROUP} created successfully")
        
        # Set retention policy (14 days)
        logs.put_retention_policy(
            logGroupName=CLOUDWATCH_LOG_GROUP,
            retentionInDays=14
        )
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceAlreadyExistsException':
            print(f"Log group {CLOUDWATCH_LOG_GROUP} already exists")
        else:
            print(f"Error creating log group: {e}")
            raise

def create_sns_topic():
    """Create SNS topic for alerts (optional)"""
    if not SNS_TOPIC_ARN:
        print("SNS topic ARN not configured, skipping SNS setup")
        return None
    
    sns = boto3.client('sns', region_name=AWS_DEFAULT_REGION)
    
    try:
        # Extract topic name from ARN
        topic_name = SNS_TOPIC_ARN.split(':')[-1]
        
        response = sns.create_topic(Name=topic_name)
        print(f"SNS topic {topic_name} created successfully")
        return response['TopicArn']
        
    except ClientError as e:
        print(f"Error creating SNS topic: {e}")
        raise

def create_lambda_function():
    """Create Lambda function for sentiment analysis"""
    lambda_client = boto3.client('lambda', region_name=AWS_DEFAULT_REGION)
    
    # Read the Lambda function code
    with open('lambda_function.py', 'r') as f:
        lambda_code = f.read()
    
    # Create deployment package (simplified - in production, use proper packaging)
    function_name = 'news-sentiment-analyzer'
    
    try:
        # Check if function exists
        lambda_client.get_function(FunctionName=function_name)
        print(f"Lambda function {function_name} already exists")
        return function_name
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            # Create the function
            try:
                # Create a simple zip file with the Lambda code
                import zipfile
                import io
                
                zip_buffer = io.BytesIO()
                with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                    zip_file.writestr('lambda_function.py', lambda_code)
                
                zip_buffer.seek(0)
                
                response = lambda_client.create_function(
                    FunctionName=function_name,
                    Runtime='python3.9',
                    Role='arn:aws:iam::123456789012:role/lambda-execution-role',  # You'll need to create this role
                    Handler='lambda_function.lambda_handler',
                    Code={'ZipFile': zip_buffer.getvalue()},
                    Description='News sentiment analysis using AWS Comprehend',
                    Timeout=300,
                    MemorySize=512,
                    Environment={
                        'Variables': {
                            'DYNAMODB_TABLE_NAME': DYNAMODB_TABLE_NAME
                        }
                    }
                )
                
                print(f"Lambda function {function_name} created successfully")
                return function_name
                
            except ClientError as create_error:
                print(f"Error creating Lambda function: {create_error}")
                print("Note: You'll need to create an IAM role for Lambda execution")
                raise
        else:
            print(f"Error checking Lambda function: {e}")
            raise

def setup_s3_trigger():
    """Set up S3 trigger for Lambda function"""
    lambda_client = boto3.client('lambda', region_name=AWS_DEFAULT_REGION)
    s3 = boto3.client('s3', region_name=AWS_DEFAULT_REGION)
    
    function_name = 'news-sentiment-analyzer'
    
    try:
        # Add S3 trigger to Lambda function
        response = lambda_client.add_permission(
            FunctionName=function_name,
            StatementId='s3-trigger-permission',
            Action='lambda:InvokeFunction',
            Principal='s3.amazonaws.com',
            SourceArn=f'arn:aws:s3:::{S3_BUCKET_NAME}'
        )
        
        # Configure S3 bucket notification
        notification_config = {
            'LambdaConfigurations': [
                {
                    'Id': 'news-sentiment-trigger',
                    'LambdaFunctionArn': f'arn:aws:lambda:{AWS_DEFAULT_REGION}:123456789012:function:{function_name}',
                    'Events': ['s3:ObjectCreated:*'],
                    'Filter': {
                        'Key': {
                            'FilterRules': [
                                {
                                    'Name': 'prefix',
                                    'Value': 'raw-news/'
                                }
                            ]
                        }
                    }
                }
            ]
        }
        
        s3.put_bucket_notification_configuration(
            Bucket=S3_BUCKET_NAME,
            NotificationConfiguration=notification_config
        )
        
        print("S3 trigger configured successfully")
        
    except ClientError as e:
        print(f"Error setting up S3 trigger: {e}")

def main():
    """Main function to set up all AWS resources"""
    print("Setting up AWS infrastructure for News Sentiment Dashboard...")
    
    try:
        # Create resources
        print("\n1. Creating DynamoDB table...")
        create_dynamodb_table()
        
        print("\n2. Creating S3 bucket...")
        create_s3_bucket()
        
        print("\n3. Creating CloudWatch log group...")
        create_cloudwatch_log_group()
        
        print("\n4. Creating SNS topic...")
        create_sns_topic()
        
        print("\n5. Creating Lambda function...")
        create_lambda_function()
        
        print("\n6. Setting up S3 trigger...")
        setup_s3_trigger()
        
        print("\n✅ AWS infrastructure setup completed successfully!")
        print(f"\nResources created:")
        print(f"- DynamoDB Table: {DYNAMODB_TABLE_NAME}")
        print(f"- S3 Bucket: {S3_BUCKET_NAME}")
        print(f"- CloudWatch Log Group: {CLOUDWATCH_LOG_GROUP}")
        print(f"- Lambda Function: news-sentiment-analyzer")
        
    except Exception as e:
        print(f"\n❌ Error setting up infrastructure: {e}")
        raise

if __name__ == "__main__":
    main()
