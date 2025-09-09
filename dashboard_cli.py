"""
Dashboard CLI Tool
Command-line interface for querying news sentiment data
"""
import click
import boto3
import json
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Any
import matplotlib.pyplot as plt
import seaborn as sns
from config import DYNAMODB_TABLE_NAME, AWS_DEFAULT_REGION

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb', region_name=AWS_DEFAULT_REGION)
cloudwatch = boto3.client('cloudwatch', region_name=AWS_DEFAULT_REGION)

class NewsSentimentDashboard:
    def __init__(self):
        self.table = dynamodb.Table(DYNAMODB_TABLE_NAME)
    
    def get_latest_news(self, topic: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """Get latest news articles with sentiment analysis"""
        try:
            if topic:
                # Query by topic using GSI
                response = self.table.query(
                    IndexName='TopicIndex',
                    KeyConditionExpression='topic = :topic',
                    ExpressionAttributeValues={':topic': topic},
                    ScanIndexForward=False,  # Sort by processedAt descending
                    Limit=limit
                )
            else:
                # Scan all items (less efficient, but works for small datasets)
                response = self.table.scan(
                    Limit=limit
                )
            
            articles = response.get('Items', [])
            
            # Sort by processedAt if we scanned
            if not topic:
                articles.sort(key=lambda x: x.get('processedAt', ''), reverse=True)
                articles = articles[:limit]
            
            return articles
            
        except Exception as e:
            click.echo(f"Error fetching news: {e}")
            return []
    
    def get_sentiment_distribution(self, topic: str = None, days: int = 7) -> Dict[str, int]:
        """Get sentiment distribution for a topic or all topics"""
        try:
            # Calculate date filter
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            if topic:
                # Query by topic
                response = self.table.query(
                    IndexName='TopicIndex',
                    KeyConditionExpression='topic = :topic',
                    FilterExpression='processedAt >= :cutoff',
                    ExpressionAttributeValues={
                        ':topic': topic,
                        ':cutoff': cutoff_date
                    }
                )
            else:
                # Scan all items
                response = self.table.scan(
                    FilterExpression='processedAt >= :cutoff',
                    ExpressionAttributeValues={':cutoff': cutoff_date}
                )
            
            articles = response.get('Items', [])
            
            # Count sentiment categories
            sentiment_counts = {'positive': 0, 'negative': 0, 'neutral': 0, 'mixed': 0}
            
            for article in articles:
                sentiment = article.get('sentiment', {}).get('category', 'neutral')
                if sentiment in sentiment_counts:
                    sentiment_counts[sentiment] += 1
            
            return sentiment_counts
            
        except Exception as e:
            click.echo(f"Error getting sentiment distribution: {e}")
            return {}
    
    def get_topic_summary(self, days: int = 7) -> Dict[str, Dict[str, Any]]:
        """Get summary statistics for all topics"""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            # Scan all items
            response = self.table.scan(
                FilterExpression='processedAt >= :cutoff',
                ExpressionAttributeValues={':cutoff': cutoff_date}
            )
            
            articles = response.get('Items', [])
            
            # Group by topic
            topic_data = {}
            
            for article in articles:
                topic = article.get('topic', 'unknown')
                sentiment = article.get('sentiment', {}).get('category', 'neutral')
                
                if topic not in topic_data:
                    topic_data[topic] = {
                        'total_articles': 0,
                        'sentiment_counts': {'positive': 0, 'negative': 0, 'neutral': 0, 'mixed': 0},
                        'avg_confidence': 0,
                        'confidence_scores': []
                    }
                
                topic_data[topic]['total_articles'] += 1
                topic_data[topic]['sentiment_counts'][sentiment] += 1
                
                confidence = article.get('sentiment', {}).get('confidence', 0)
                topic_data[topic]['confidence_scores'].append(confidence)
            
            # Calculate averages
            for topic, data in topic_data.items():
                if data['confidence_scores']:
                    data['avg_confidence'] = sum(data['confidence_scores']) / len(data['confidence_scores'])
                del data['confidence_scores']  # Remove raw scores
            
            return topic_data
            
        except Exception as e:
            click.echo(f"Error getting topic summary: {e}")
            return {}
    
    def get_cloudwatch_metrics(self, hours: int = 24) -> Dict[str, Any]:
        """Get CloudWatch metrics for the pipeline"""
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours)
            
            # Get Lambda invocation metrics
            response = cloudwatch.get_metric_statistics(
                Namespace='AWS/Lambda',
                MetricName='Invocations',
                Dimensions=[
                    {
                        'Name': 'FunctionName',
                        'Value': 'news-sentiment-analyzer'
                    }
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=3600,  # 1 hour periods
                Statistics=['Sum']
            )
            
            invocations = sum(point['Sum'] for point in response['Datapoints'])
            
            # Get error metrics
            error_response = cloudwatch.get_metric_statistics(
                Namespace='AWS/Lambda',
                MetricName='Errors',
                Dimensions=[
                    {
                        'Name': 'FunctionName',
                        'Value': 'news-sentiment-analyzer'
                    }
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=3600,
                Statistics=['Sum']
            )
            
            errors = sum(point['Sum'] for point in error_response['Datapoints'])
            
            return {
                'invocations': int(invocations),
                'errors': int(errors),
                'success_rate': (invocations - errors) / invocations * 100 if invocations > 0 else 0
            }
            
        except Exception as e:
            click.echo(f"Error getting CloudWatch metrics: {e}")
            return {}

# CLI Commands
@click.group()
def cli():
    """News Sentiment Dashboard CLI"""
    pass

@cli.command()
@click.option('--topic', help='Filter by topic')
@click.option('--limit', default=10, help='Number of articles to show')
def latest(topic, limit):
    """Show latest news articles with sentiment analysis"""
    dashboard = NewsSentimentDashboard()
    articles = dashboard.get_latest_news(topic, limit)
    
    if not articles:
        click.echo("No articles found")
        return
    
    click.echo(f"\n📰 Latest News Articles ({len(articles)} articles)\n")
    
    for i, article in enumerate(articles, 1):
        sentiment = article.get('sentiment', {})
        sentiment_emoji = {
            'positive': '😊',
            'negative': '😞',
            'neutral': '😐',
            'mixed': '🤔'
        }.get(sentiment.get('category', 'neutral'), '😐')
        
        click.echo(f"{i}. {sentiment_emoji} {article.get('title', 'No title')}")
        click.echo(f"   Topic: {article.get('topic', 'Unknown')}")
        click.echo(f"   Sentiment: {sentiment.get('category', 'Unknown')} (confidence: {sentiment.get('confidence', 0):.2f})")
        click.echo(f"   Published: {article.get('publishedAt', 'Unknown')}")
        click.echo(f"   Source: {article.get('source', {}).get('name', 'Unknown')}")
        click.echo(f"   URL: {article.get('url', 'No URL')}")
        click.echo()

@cli.command()
@click.option('--topic', help='Filter by topic')
@click.option('--days', default=7, help='Number of days to analyze')
def sentiment(topic, days):
    """Show sentiment distribution"""
    dashboard = NewsSentimentDashboard()
    distribution = dashboard.get_sentiment_distribution(topic, days)
    
    if not distribution:
        click.echo("No data found")
        return
    
    total = sum(distribution.values())
    if total == 0:
        click.echo("No articles found in the specified period")
        return
    
    click.echo(f"\n📊 Sentiment Distribution (Last {days} days)")
    if topic:
        click.echo(f"Topic: {topic}")
    click.echo()
    
    sentiment_emojis = {
        'positive': '😊',
        'negative': '😞',
        'neutral': '😐',
        'mixed': '🤔'
    }
    
    for sentiment, count in distribution.items():
        percentage = (count / total) * 100
        emoji = sentiment_emojis.get(sentiment, '❓')
        bar = '█' * int(percentage / 2)  # Simple bar chart
        click.echo(f"{emoji} {sentiment.capitalize():8} {count:3d} ({percentage:5.1f}%) {bar}")

@cli.command()
@click.option('--days', default=7, help='Number of days to analyze')
def summary(days):
    """Show summary statistics for all topics"""
    dashboard = NewsSentimentDashboard()
    topic_data = dashboard.get_topic_summary(days)
    
    if not topic_data:
        click.echo("No data found")
        return
    
    click.echo(f"\n📈 Topic Summary (Last {days} days)\n")
    
    # Sort topics by total articles
    sorted_topics = sorted(topic_data.items(), key=lambda x: x[1]['total_articles'], reverse=True)
    
    for topic, data in sorted_topics:
        click.echo(f"🔍 {topic.upper()}")
        click.echo(f"   Total Articles: {data['total_articles']}")
        click.echo(f"   Avg Confidence: {data['avg_confidence']:.2f}")
        
        sentiment_counts = data['sentiment_counts']
        total = sum(sentiment_counts.values())
        
        if total > 0:
            click.echo("   Sentiment Breakdown:")
            for sentiment, count in sentiment_counts.items():
                if count > 0:
                    percentage = (count / total) * 100
                    emoji = {'positive': '😊', 'negative': '😞', 'neutral': '😐', 'mixed': '🤔'}.get(sentiment, '❓')
                    click.echo(f"     {emoji} {sentiment.capitalize()}: {count} ({percentage:.1f}%)")
        click.echo()

@cli.command()
@click.option('--hours', default=24, help='Number of hours to analyze')
def metrics(hours):
    """Show CloudWatch metrics for the pipeline"""
    dashboard = NewsSentimentDashboard()
    metrics = dashboard.get_cloudwatch_metrics(hours)
    
    if not metrics:
        click.echo("No metrics found")
        return
    
    click.echo(f"\n📊 Pipeline Metrics (Last {hours} hours)\n")
    click.echo(f"Lambda Invocations: {metrics['invocations']}")
    click.echo(f"Errors: {metrics['errors']}")
    click.echo(f"Success Rate: {metrics['success_rate']:.1f}%")
    
    if metrics['invocations'] > 0:
        if metrics['success_rate'] >= 95:
            click.echo("✅ Pipeline is healthy")
        elif metrics['success_rate'] >= 80:
            click.echo("⚠️  Pipeline has some issues")
        else:
            click.echo("❌ Pipeline needs attention")

@cli.command()
@click.option('--topic', help='Filter by topic')
@click.option('--days', default=7, help='Number of days to analyze')
@click.option('--output', default='sentiment_chart.png', help='Output file name')
def chart(topic, days, output):
    """Generate sentiment analysis charts"""
    dashboard = NewsSentimentDashboard()
    
    if topic:
        distribution = dashboard.get_sentiment_distribution(topic, days)
        title = f"Sentiment Distribution - {topic.title()} (Last {days} days)"
    else:
        topic_data = dashboard.get_topic_summary(days)
        if not topic_data:
            click.echo("No data found")
            return
        
        # Create combined distribution
        distribution = {'positive': 0, 'negative': 0, 'neutral': 0, 'mixed': 0}
        for data in topic_data.values():
            for sentiment, count in data['sentiment_counts'].items():
                distribution[sentiment] += count
        
        title = f"Overall Sentiment Distribution (Last {days} days)"
    
    # Create pie chart
    plt.figure(figsize=(10, 8))
    
    # Prepare data
    labels = list(distribution.keys())
    sizes = list(distribution.values())
    colors = ['#2ecc71', '#e74c3c', '#95a5a6', '#f39c12']  # green, red, gray, orange
    
    # Filter out zero values
    filtered_data = [(label, size, color) for label, size, color in zip(labels, sizes, colors) if size > 0]
    if not filtered_data:
        click.echo("No data to plot")
        return
    
    labels, sizes, colors = zip(*filtered_data)
    
    plt.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
    plt.title(title, fontsize=16, fontweight='bold')
    plt.axis('equal')
    
    plt.tight_layout()
    plt.savefig(output, dpi=300, bbox_inches='tight')
    plt.close()
    
    click.echo(f"Chart saved as {output}")

if __name__ == '__main__':
    cli()
