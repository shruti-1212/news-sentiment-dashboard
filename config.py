"""
Configuration settings for the News Sentiment Dashboard
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# News API Configuration
NEWS_API_KEY = os.getenv('NEWS_API_KEY')
NEWS_API_BASE_URL = os.getenv('NEWS_API_BASE_URL', 'https://newsapi.org/v2')

# AWS Configuration
AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
AWS_DEFAULT_REGION = os.getenv('AWS_DEFAULT_REGION', 'us-east-1')

# S3 Configuration
S3_BUCKET_NAME = os.getenv('S3_BUCKET_NAME', 'news-sentiment-dashboard-bucket')
S3_RAW_DATA_PREFIX = os.getenv('S3_RAW_DATA_PREFIX', 'raw-news/')
S3_PROCESSED_DATA_PREFIX = os.getenv('S3_PROCESSED_DATA_PREFIX', 'processed-news/')

# DynamoDB Configuration
DYNAMODB_TABLE_NAME = os.getenv('DYNAMODB_TABLE_NAME', 'news-sentiment-analysis')

# CloudWatch Configuration
CLOUDWATCH_LOG_GROUP = os.getenv('CLOUDWATCH_LOG_GROUP', 'news-sentiment-pipeline')

# SNS Configuration
SNS_TOPIC_ARN = os.getenv('SNS_TOPIC_ARN')

# News topics to collect
NEWS_TOPICS = [
    'technology',
    'finance',
    'artificial intelligence',
    'cryptocurrency',
    'business',
    'science'
]

# Sentiment thresholds
SENTIMENT_THRESHOLDS = {
    'positive': 0.1,
    'negative': -0.1,
    'neutral': 0.0
}
