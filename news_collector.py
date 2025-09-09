"""
News Collector Script
Fetches news articles from NewsAPI and stores them in S3
"""
import json
import boto3
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Any
import logging
from config import (
    NEWS_API_KEY, NEWS_API_BASE_URL, S3_BUCKET_NAME, 
    S3_RAW_DATA_PREFIX, NEWS_TOPICS, AWS_DEFAULT_REGION
)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NewsCollector:
    def __init__(self):
        self.s3_client = boto3.client('s3', region_name=AWS_DEFAULT_REGION)
        self.session = requests.Session()
        self.session.headers.update({
            'X-API-Key': NEWS_API_KEY,
            'User-Agent': 'NewsSentimentDashboard/1.0'
        })
    
    def fetch_news_by_topic(self, topic: str, days_back: int = 1) -> List[Dict[str, Any]]:
        """Fetch news articles for a specific topic"""
        try:
            # Calculate date range
            to_date = datetime.now()
            from_date = to_date - timedelta(days=days_back)
            
            # Format dates for NewsAPI
            from_date_str = from_date.strftime('%Y-%m-%d')
            to_date_str = to_date.strftime('%Y-%m-%d')
            
            # Build query parameters
            params = {
                'q': topic,
                'from': from_date_str,
                'to': to_date_str,
                'sortBy': 'publishedAt',
                'language': 'en',
                'pageSize': 100
            }
            
            logger.info(f"Fetching news for topic: {topic} from {from_date_str} to {to_date_str}")
            
            response = self.session.get(f"{NEWS_API_BASE_URL}/everything", params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if data['status'] != 'ok':
                raise Exception(f"NewsAPI error: {data.get('message', 'Unknown error')}")
            
            articles = data.get('articles', [])
            logger.info(f"Retrieved {len(articles)} articles for topic: {topic}")
            
            return articles
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching news for topic {topic}: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error fetching news for topic {topic}: {e}")
            return []
    
    def process_article(self, article: Dict[str, Any], topic: str) -> Dict[str, Any]:
        """Process and clean article data"""
        processed_article = {
            'id': f"{article.get('publishedAt', '')}_{hash(article.get('url', ''))}",
            'title': article.get('title', ''),
            'description': article.get('description', ''),
            'content': article.get('content', ''),
            'url': article.get('url', ''),
            'urlToImage': article.get('urlToImage', ''),
            'publishedAt': article.get('publishedAt', ''),
            'source': {
                'id': article.get('source', {}).get('id', ''),
                'name': article.get('source', {}).get('name', '')
            },
            'topic': topic,
            'collectedAt': datetime.now().isoformat(),
            'text_for_analysis': self._prepare_text_for_analysis(article)
        }
        return processed_article
    
    def _prepare_text_for_analysis(self, article: Dict[str, Any]) -> str:
        """Prepare text content for sentiment analysis"""
        text_parts = []
        
        if article.get('title'):
            text_parts.append(article['title'])
        if article.get('description'):
            text_parts.append(article['description'])
        if article.get('content'):
            # Remove HTML tags and truncate if too long
            content = article['content'].replace('<[^<]+?>', ' ').strip()
            if len(content) > 5000:  # Comprehend limit
                content = content[:5000]
            text_parts.append(content)
        
        return ' '.join(text_parts)
    
    def upload_to_s3(self, data: List[Dict[str, Any]], topic: str) -> str:
        """Upload processed news data to S3"""
        try:
            # Create filename with timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{topic}_{timestamp}.json"
            s3_key = f"{S3_RAW_DATA_PREFIX}{filename}"
            
            # Convert to JSON
            json_data = json.dumps(data, indent=2, ensure_ascii=False)
            
            # Upload to S3
            self.s3_client.put_object(
                Bucket=S3_BUCKET_NAME,
                Key=s3_key,
                Body=json_data,
                ContentType='application/json',
                Metadata={
                    'topic': topic,
                    'article_count': str(len(data)),
                    'collected_at': datetime.now().isoformat()
                }
            )
            
            logger.info(f"Uploaded {len(data)} articles to S3: s3://{S3_BUCKET_NAME}/{s3_key}")
            return s3_key
            
        except Exception as e:
            logger.error(f"Error uploading to S3: {e}")
            raise
    
    def collect_all_news(self, days_back: int = 1) -> Dict[str, str]:
        """Collect news for all configured topics"""
        results = {}
        
        for topic in NEWS_TOPICS:
            try:
                logger.info(f"Collecting news for topic: {topic}")
                
                # Fetch articles
                articles = self.fetch_news_by_topic(topic, days_back)
                
                if not articles:
                    logger.warning(f"No articles found for topic: {topic}")
                    continue
                
                # Process articles
                processed_articles = [
                    self.process_article(article, topic) 
                    for article in articles
                ]
                
                # Upload to S3
                s3_key = self.upload_to_s3(processed_articles, topic)
                results[topic] = s3_key
                
            except Exception as e:
                logger.error(f"Error collecting news for topic {topic}: {e}")
                results[topic] = f"Error: {str(e)}"
        
        return results

def main():
    """Main function to run the news collector"""
    if not NEWS_API_KEY:
        logger.error("NEWS_API_KEY not found in environment variables")
        return
    
    collector = NewsCollector()
    
    try:
        logger.info("Starting news collection...")
        results = collector.collect_all_news(days_back=1)
        
        logger.info("News collection completed!")
        for topic, result in results.items():
            if result.startswith("Error:"):
                logger.error(f"{topic}: {result}")
            else:
                logger.info(f"{topic}: {result}")
                
    except Exception as e:
        logger.error(f"News collection failed: {e}")
        raise

if __name__ == "__main__":
    main()
