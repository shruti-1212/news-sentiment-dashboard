"""
Deployment Script for News Sentiment Dashboard
Handles deployment of all components to AWS
"""
import boto3
import json
import zipfile
import os
import time
from datetime import datetime
from config import (
    S3_BUCKET_NAME, DYNAMODB_TABLE_NAME, CLOUDWATCH_LOG_GROUP,
    AWS_DEFAULT_REGION
)

def create_lambda_deployment_package():
    """Create deployment package for Lambda function"""
    print("Creating Lambda deployment package...")
    
    # Files to include in the package
    files_to_include = [
        'lambda_function.py',
        'config.py'
    ]
    
    # Create zip file
    zip_filename = 'lambda_deployment.zip'
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for file in files_to_include:
            if os.path.exists(file):
                zip_file.write(file)
            else:
                print(f"Warning: {file} not found, skipping...")
    
    print(f"Created deployment package: {zip_filename}")
    return zip_filename

def deploy_lambda_function():
    """Deploy Lambda function"""
    print("Deploying Lambda function...")
    
    lambda_client = boto3.client('lambda', region_name=AWS_DEFAULT_REGION)
    function_name = 'news-sentiment-analyzer'
    
    # Create deployment package
    zip_filename = create_lambda_deployment_package()
    
    try:
        # Read the zip file
        with open(zip_filename, 'rb') as zip_file:
            zip_content = zip_file.read()
        
        # Check if function exists
        try:
            lambda_client.get_function(FunctionName=function_name)
            print(f"Updating existing function: {function_name}")
            
            # Update function code
            response = lambda_client.update_function_code(
                FunctionName=function_name,
                ZipFile=zip_content
            )
            
        except lambda_client.exceptions.ResourceNotFoundException:
            print(f"Creating new function: {function_name}")
            
            # Create new function
            response = lambda_client.create_function(
                FunctionName=function_name,
                Runtime='python3.9',
                Role='arn:aws:iam::123456789012:role/lambda-execution-role',  # Update with actual role ARN
                Handler='lambda_function.lambda_handler',
                Code={'ZipFile': zip_content},
                Description='News sentiment analysis using AWS Comprehend',
                Timeout=300,
                MemorySize=512,
                Environment={
                    'Variables': {
                        'DYNAMODB_TABLE_NAME': DYNAMODB_TABLE_NAME
                    }
                }
            )
        
        print(f"Lambda function deployed successfully: {response['FunctionArn']}")
        return response['FunctionArn']
        
    except Exception as e:
        print(f"Error deploying Lambda function: {e}")
        raise
    finally:
        # Clean up zip file
        if os.path.exists(zip_filename):
            os.remove(zip_filename)

def deploy_static_website():
    """Deploy static website to S3"""
    print("Deploying static website to S3...")
    
    s3_client = boto3.client('s3', region_name=AWS_DEFAULT_REGION)
    
    try:
        # Upload dashboard.html
        s3_client.upload_file(
            'dashboard.html',
            S3_BUCKET_NAME,
            'index.html',
            ExtraArgs={
                'ContentType': 'text/html',
                'ACL': 'public-read'
            }
        )
        
        # Enable static website hosting
        s3_client.put_bucket_website(
            Bucket=S3_BUCKET_NAME,
            WebsiteConfiguration={
                'IndexDocument': {'Suffix': 'index.html'},
                'ErrorDocument': {'Key': 'error.html'}
            }
        )
        
        # Set bucket policy for public read access
        bucket_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Sid": "PublicReadGetObject",
                    "Effect": "Allow",
                    "Principal": "*",
                    "Action": "s3:GetObject",
                    "Resource": f"arn:aws:s3:::{S3_BUCKET_NAME}/*"
                }
            ]
        }
        
        s3_client.put_bucket_policy(
            Bucket=S3_BUCKET_NAME,
            Policy=json.dumps(bucket_policy)
        )
        
        website_url = f"http://{S3_BUCKET_NAME}.s3-website-{AWS_DEFAULT_REGION}.amazonaws.com"
        print(f"Static website deployed successfully: {website_url}")
        return website_url
        
    except Exception as e:
        print(f"Error deploying static website: {e}")
        raise

def setup_monitoring():
    """Set up CloudWatch monitoring and alarms"""
    print("Setting up monitoring...")
    
    cloudwatch = boto3.client('cloudwatch', region_name=AWS_DEFAULT_REGION)
    
    try:
        # Create alarm for Lambda errors
        cloudwatch.put_metric_alarm(
            AlarmName='news-sentiment-lambda-errors',
            ComparisonOperator='GreaterThanThreshold',
            EvaluationPeriods=1,
            MetricName='Errors',
            Namespace='AWS/Lambda',
            Period=300,
            Statistic='Sum',
            Threshold=0.0,
            ActionsEnabled=True,
            AlarmDescription='Alarm when Lambda function has errors',
            Dimensions=[
                {
                    'Name': 'FunctionName',
                    'Value': 'news-sentiment-analyzer'
                }
            ]
        )
        
        # Create alarm for Lambda duration
        cloudwatch.put_metric_alarm(
            AlarmName='news-sentiment-lambda-duration',
            ComparisonOperator='GreaterThanThreshold',
            EvaluationPeriods=2,
            MetricName='Duration',
            Namespace='AWS/Lambda',
            Period=300,
            Statistic='Average',
            Threshold=250000,  # 250 seconds
            ActionsEnabled=True,
            AlarmDescription='Alarm when Lambda function takes too long',
            Dimensions=[
                {
                    'Name': 'FunctionName',
                    'Value': 'news-sentiment-analyzer'
                }
            ]
        )
        
        print("CloudWatch alarms created successfully")
        
    except Exception as e:
        print(f"Error setting up monitoring: {e}")
        raise

def create_iam_role():
    """Create IAM role for Lambda function"""
    print("Creating IAM role for Lambda function...")
    
    iam = boto3.client('iam', region_name=AWS_DEFAULT_REGION)
    role_name = 'news-sentiment-lambda-role'
    
    # Trust policy for Lambda
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {
                    "Service": "lambda.amazonaws.com"
                },
                "Action": "sts:AssumeRole"
            }
        ]
    }
    
    # Permissions policy
    permissions_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": [
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents"
                ],
                "Resource": "arn:aws:logs:*:*:*"
            },
            {
                "Effect": "Allow",
                "Action": [
                    "comprehend:DetectSentiment",
                    "comprehend:DetectDominantLanguage"
                ],
                "Resource": "*"
            },
            {
                "Effect": "Allow",
                "Action": [
                    "dynamodb:PutItem",
                    "dynamodb:GetItem",
                    "dynamodb:Query",
                    "dynamodb:Scan"
                ],
                "Resource": f"arn:aws:dynamodb:{AWS_DEFAULT_REGION}:*:table/{DYNAMODB_TABLE_NAME}"
            },
            {
                "Effect": "Allow",
                "Action": [
                    "s3:GetObject",
                    "s3:PutObject"
                ],
                "Resource": f"arn:aws:s3:::{S3_BUCKET_NAME}/*"
            }
        ]
    }
    
    try:
        # Create role
        iam.create_role(
            RoleName=role_name,
            AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description='Role for News Sentiment Lambda function'
        )
        
        # Attach permissions policy
        iam.put_role_policy(
            RoleName=role_name,
            PolicyName='NewsSentimentLambdaPolicy',
            PolicyDocument=json.dumps(permissions_policy)
        )
        
        # Attach basic execution role
        iam.attach_role_policy(
            RoleName=role_name,
            PolicyArn='arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole'
        )
        
        role_arn = f"arn:aws:iam::{boto3.client('sts').get_caller_identity()['Account']}:role/{role_name}"
        print(f"IAM role created successfully: {role_arn}")
        return role_arn
        
    except iam.exceptions.EntityAlreadyExistsException:
        print(f"IAM role {role_name} already exists")
        return f"arn:aws:iam::{boto3.client('sts').get_caller_identity()['Account']}:role/{role_name}"
    except Exception as e:
        print(f"Error creating IAM role: {e}")
        raise

def main():
    """Main deployment function"""
    print("🚀 Starting News Sentiment Dashboard deployment...")
    print(f"Region: {AWS_DEFAULT_REGION}")
    print(f"S3 Bucket: {S3_BUCKET_NAME}")
    print(f"DynamoDB Table: {DYNAMODB_TABLE_NAME}")
    print()
    
    try:
        # Step 1: Create IAM role
        print("1. Creating IAM role...")
        role_arn = create_iam_role()
        print()
        
        # Step 2: Deploy Lambda function
        print("2. Deploying Lambda function...")
        lambda_arn = deploy_lambda_function()
        print()
        
        # Step 3: Deploy static website
        print("3. Deploying static website...")
        website_url = deploy_static_website()
        print()
        
        # Step 4: Set up monitoring
        print("4. Setting up monitoring...")
        setup_monitoring()
        print()
        
        print("✅ Deployment completed successfully!")
        print()
        print("📋 Deployment Summary:")
        print(f"   Lambda Function: {lambda_arn}")
        print(f"   Website URL: {website_url}")
        print(f"   S3 Bucket: {S3_BUCKET_NAME}")
        print(f"   DynamoDB Table: {DYNAMODB_TABLE_NAME}")
        print()
        print("🔧 Next Steps:")
        print("   1. Set up your News API key in the .env file")
        print("   2. Run 'python news_collector.py' to start collecting news")
        print("   3. Visit the website URL to view the dashboard")
        print("   4. Use 'python dashboard_cli.py --help' for CLI commands")
        
    except Exception as e:
        print(f"❌ Deployment failed: {e}")
        raise

if __name__ == "__main__":
    main()
