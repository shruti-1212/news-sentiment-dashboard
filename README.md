# News Sentiment Dashboard

A serverless application that collects daily news articles, processes them with AWS Comprehend for sentiment analysis, and displays results on a web dashboard.

## 🏗️ Architecture

```
News API → S3 (Raw Data) → Lambda + Comprehend → DynamoDB → Dashboard
                ↓
            CloudWatch Monitoring
```

## ✨ Features

- **Data Ingestion**: Automated news collection from NewsAPI
- **Sentiment Analysis**: AWS Comprehend integration for real-time sentiment scoring
- **Data Storage**: S3 for raw data, DynamoDB for processed results
- **Web Dashboard**: Interactive HTML/CSS/JS dashboard with real-time charts
- **CLI Tool**: Command-line interface for data querying and analysis
- **Monitoring**: CloudWatch metrics and alarms
- **Serverless**: Fully serverless architecture using AWS services

## 🚀 Quick Start

### Prerequisites

1. **AWS Account** with appropriate permissions
2. **Python 3.9+**
3. **NewsAPI Key** (free at [newsapi.org](https://newsapi.org))
4. **AWS CLI** configured with your credentials

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd news_sentiment_dashboard
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```bash
   cp env.example .env
   # Edit .env with your API keys and AWS configuration
   ```

4. **Set up AWS infrastructure**
   ```bash
   python aws_setup.py
   ```

5. **Deploy the application**
   ```bash
   python deploy.py
   ```

## 📁 Project Structure

```
news_sentiment_dashboard/
├── news_collector.py          # News API data collection
├── lambda_function.py         # AWS Lambda for sentiment analysis
├── dashboard_cli.py           # Command-line interface
├── dashboard.html             # Web dashboard
├── aws_setup.py              # AWS infrastructure setup
├── deploy.py                 # Deployment script
├── config.py                 # Configuration settings
├── requirements.txt          # Python dependencies
├── env.example              # Environment variables template
└── README.md                # This file
```

## 🔧 Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# News API Configuration
NEWS_API_KEY=your_news_api_key_here
NEWS_API_BASE_URL=https://newsapi.org/v2

# AWS Configuration
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_DEFAULT_REGION=us-east-1

# S3 Configuration
S3_BUCKET_NAME=news-sentiment-dashboard-bucket
S3_RAW_DATA_PREFIX=raw-news/
S3_PROCESSED_DATA_PREFIX=processed-news/

# DynamoDB Configuration
DYNAMODB_TABLE_NAME=news-sentiment-analysis

# CloudWatch Configuration
CLOUDWATCH_LOG_GROUP=news-sentiment-pipeline

# SNS Configuration (optional)
SNS_TOPIC_ARN=arn:aws:sns:us-east-1:123456789012:news-sentiment-alerts
```

## 📊 Usage

### 1. Collect News Data

```bash
python news_collector.py
```

This will:
- Fetch news articles from NewsAPI for configured topics
- Process and clean the data
- Upload raw JSON files to S3
- Trigger Lambda function for sentiment analysis

### 2. View Dashboard

After deployment, visit your S3 website URL to view the interactive dashboard.

Features:
- Real-time sentiment distribution charts
- Topic-based filtering
- Latest news articles with sentiment scores
- Responsive design with modern UI

### 3. Use CLI Tool

```bash
# Show latest news articles
python dashboard_cli.py latest --topic technology --limit 10

# View sentiment distribution
python dashboard_cli.py sentiment --topic finance --days 7

# Get summary statistics
python dashboard_cli.py summary --days 7

# Generate charts
python dashboard_cli.py chart --topic technology --days 7 --output chart.png

# View CloudWatch metrics
python dashboard_cli.py metrics --hours 24
```

## 🏛️ AWS Services Used

### Core Services
- **S3**: Raw data storage and static website hosting
- **Lambda**: Serverless sentiment analysis processing
- **DynamoDB**: Processed data storage with GSI for queries
- **Comprehend**: Natural language processing for sentiment analysis

### Supporting Services
- **CloudWatch**: Monitoring, logging, and alarms
- **IAM**: Role-based access control
- **SNS**: Optional alert notifications

## 📈 Data Flow

1. **Collection**: `news_collector.py` fetches articles from NewsAPI
2. **Storage**: Raw JSON data uploaded to S3 with organized structure
3. **Processing**: S3 event triggers Lambda function
4. **Analysis**: Lambda uses Comprehend to analyze sentiment
5. **Storage**: Results stored in DynamoDB with metadata
6. **Visualization**: Dashboard queries DynamoDB for real-time display

## 🔍 Monitoring

### CloudWatch Metrics
- Lambda invocations and errors
- DynamoDB read/write capacity
- S3 storage metrics

### Alarms
- Lambda function errors
- High execution duration
- DynamoDB throttling

### Logs
- Lambda execution logs
- Application-specific logging
- Error tracking and debugging

## 🛠️ Development

### Local Development

1. **Set up virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Test news collection**
   ```bash
   python news_collector.py
   ```

3. **Test CLI tool**
   ```bash
   python dashboard_cli.py --help
   ```

### Testing

```bash
# Run news collector
python news_collector.py

# Test CLI commands
python dashboard_cli.py latest
python dashboard_cli.py sentiment
python dashboard_cli.py summary
```

## 🚨 Troubleshooting

### Common Issues

1. **NewsAPI Rate Limits**
   - Free tier: 1000 requests/day
   - Upgrade to paid plan for higher limits

2. **AWS Permissions**
   - Ensure IAM role has necessary permissions
   - Check S3 bucket policies

3. **Lambda Timeout**
   - Increase timeout in Lambda configuration
   - Optimize code for better performance

4. **DynamoDB Throttling**
   - Monitor read/write capacity
   - Consider auto-scaling

### Debugging

1. **Check CloudWatch Logs**
   ```bash
   aws logs describe-log-groups --log-group-name-prefix news-sentiment
   ```

2. **Test Lambda Function**
   ```bash
   aws lambda invoke --function-name news-sentiment-analyzer response.json
   ```

3. **Verify S3 Objects**
   ```bash
   aws s3 ls s3://your-bucket-name/raw-news/
   ```

## 📝 API Reference

### News Collector

```python
from news_collector import NewsCollector

collector = NewsCollector()
results = collector.collect_all_news(days_back=1)
```

### Dashboard CLI

```python
from dashboard_cli import NewsSentimentDashboard

dashboard = NewsSentimentDashboard()
articles = dashboard.get_latest_news(topic='technology', limit=10)
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- [NewsAPI](https://newsapi.org) for news data
- [AWS Comprehend](https://aws.amazon.com/comprehend/) for sentiment analysis
- [Bootstrap](https://getbootstrap.com/) for UI components
- [Chart.js](https://www.chartjs.org/) for data visualization

## 📞 Support

For questions or issues:
1. Check the troubleshooting section
2. Review CloudWatch logs
3. Open an issue on GitHub

---

**Happy analyzing! 📊✨**
