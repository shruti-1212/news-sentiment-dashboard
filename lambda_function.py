"""
AWS Lambda Function for News Sentiment Analysis
Processes news articles from S3 and analyzes sentiment using AWS Comprehend
"""
import json
import boto3
import logging
from datetime import datetime
from typing import Dict, Any, List
import os

# Set up logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
comprehend = boto3.client('comprehend')
dynamodb = boto3.resource('dynamodb')
s3 = boto3.client('s3')

# Get environment variables
DYNAMODB_TABLE_NAME = os.environ.get('DYNAMODB_TABLE_NAME', 'news-sentiment-analysis')
SENTIMENT_THRESHOLDS = {
    'positive': 0.1,
    'negative': -0.1,
    'neutral': 0.0
}

def lambda_handler(event, context):
    """
    Lambda handler function triggered by S3 events
    """
    try:
        logger.info(f"Received event: {json.dumps(event)}")
        
        # Process each record in the event
        for record in event.get('Records', []):
            if record['eventName'].startswith('ObjectCreated'):
                bucket = record['s3']['bucket']['name']
                key = record['s3']['object']['key']
                
                logger.info(f"Processing file: s3://{bucket}/{key}")
                
                # Process the S3 object
                process_news_file(bucket, key)
        
        return {
            'statusCode': 200,
            'body': json.dumps('News sentiment analysis completed successfully')
        }
        
    except Exception as e:
        logger.error(f"Error processing news file: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps(f'Error: {str(e)}')
        }

def process_news_file(bucket: str, key: str):
    """
    Process a news file from S3 and analyze sentiment
    """
    try:
        # Download and parse the JSON file
        response = s3.get_object(Bucket=bucket, Key=key)
        content = response['Body'].read().decode('utf-8')
        articles = json.loads(content)
        
        logger.info(f"Processing {len(articles)} articles from {key}")
        
        # Process each article
        processed_articles = []
        for article in articles:
            try:
                processed_article = analyze_article_sentiment(article)
                if processed_article:
                    processed_articles.append(processed_article)
            except Exception as e:
                logger.error(f"Error processing article {article.get('id', 'unknown')}: {e}")
                continue
        
        # Store results in DynamoDB
        if processed_articles:
            store_results_in_dynamodb(processed_articles)
            
            # Upload processed results back to S3
            upload_processed_results(bucket, key, processed_articles)
        
        logger.info(f"Successfully processed {len(processed_articles)} articles")
        
    except Exception as e:
        logger.error(f"Error processing file {key}: {e}")
        raise

def analyze_article_sentiment(article: Dict[str, Any]) -> Dict[str, Any]:
    """
    Analyze sentiment of a single article using AWS Comprehend
    """
    try:
        text = article.get('text_for_analysis', '')
        
        if not text or len(text.strip()) < 10:
            logger.warning(f"Article {article.get('id')} has insufficient text for analysis")
            return None
        
        # Truncate text if too long (Comprehend limit is 5000 characters)
        if len(text) > 5000:
            text = text[:5000]
        
        # Call AWS Comprehend for sentiment analysis
        response = comprehend.detect_sentiment(
            Text=text,
            LanguageCode='en'
        )
        
        sentiment_result = response['Sentiment']
        sentiment_scores = response['SentimentScore']
        
        # Determine sentiment category based on thresholds
        sentiment_category = categorize_sentiment(sentiment_scores)
        
        # Create processed article with sentiment data
        processed_article = {
            'id': article['id'],
            'title': article['title'],
            'description': article['description'],
            'url': article['url'],
            'urlToImage': article.get('urlToImage', ''),
            'publishedAt': article['publishedAt'],
            'source': article['source'],
            'topic': article['topic'],
            'collectedAt': article['collectedAt'],
            'processedAt': datetime.now().isoformat(),
            'sentiment': {
                'category': sentiment_category,
                'scores': {
                    'positive': round(sentiment_scores['Positive'], 4),
                    'negative': round(sentiment_scores['Negative'], 4),
                    'neutral': round(sentiment_scores['Neutral'], 4),
                    'mixed': round(sentiment_scores['Mixed'], 4)
                },
                'confidence': round(max(sentiment_scores.values()), 4)
            },
            'text_length': len(text),
            'text_preview': text[:200] + '...' if len(text) > 200 else text
        }
        
        return processed_article
        
    except Exception as e:
        logger.error(f"Error analyzing sentiment for article {article.get('id')}: {e}")
        return None

def categorize_sentiment(sentiment_scores: Dict[str, float]) -> str:
    """
    Categorize sentiment based on scores and thresholds
    """
    positive_score = sentiment_scores['Positive']
    negative_score = sentiment_scores['Negative']
    neutral_score = sentiment_scores['Neutral']
    mixed_score = sentiment_scores['Mixed']
    
    # If mixed sentiment is highest, use it
    if mixed_score > max(positive_score, negative_score, neutral_score):
        return 'mixed'
    
    # Otherwise, use the highest scoring sentiment
    if positive_score > negative_score and positive_score > neutral_score:
        return 'positive'
    elif negative_score > positive_score and negative_score > neutral_score:
        return 'negative'
    else:
        return 'neutral'

def store_results_in_dynamodb(articles: List[Dict[str, Any]]):
    """
    Store processed articles in DynamoDB
    """
    try:
        table = dynamodb.Table(DYNAMODB_TABLE_NAME)
        
        # Batch write articles
        with table.batch_writer() as batch:
            for article in articles:
                # Add TTL (Time To Live) - expire after 30 days
                ttl = int(datetime.now().timestamp()) + (30 * 24 * 60 * 60)
                article['ttl'] = ttl
                
                batch.put_item(Item=article)
        
        logger.info(f"Stored {len(articles)} articles in DynamoDB")
        
    except Exception as e:
        logger.error(f"Error storing articles in DynamoDB: {e}")
        raise

def upload_processed_results(bucket: str, original_key: str, articles: List[Dict[str, Any]]):
    """
    Upload processed results back to S3
    """
    try:
        # Create processed key
        processed_key = original_key.replace('raw-news/', 'processed-news/')
        
        # Convert to JSON
        json_data = json.dumps(articles, indent=2, ensure_ascii=False)
        
        # Upload to S3
        s3.put_object(
            Bucket=bucket,
            Key=processed_key,
            Body=json_data,
            ContentType='application/json',
            Metadata={
                'processed_at': datetime.now().isoformat(),
                'article_count': str(len(articles)),
                'original_file': original_key
            }
        )
        
        logger.info(f"Uploaded processed results to s3://{bucket}/{processed_key}")
        
    except Exception as e:
        logger.error(f"Error uploading processed results: {e}")
        raise
