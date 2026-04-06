00# FitPlanner AI - Personalized Fitness & Nutrition Planner

## Project Overview

FitPlanner AI is a cloud-based health and fitness application that combines Machine Learning, Generative AI, and AWS cloud services to deliver personalized fitness tracking, nutrition planning, and intelligent coaching. The application helps users achieve their health goals through data-driven insights and AI-powered recommendations.

---

## Problem Statement

Build a health app that syncs with fitness trackers. Use ML to analyze activity and sleep. Use GenAI to generate meal plans. Integrate a nutritional feedback loop where the user uploads a photo of their meal, GenAI estimates the calories (GenAI-Vision), and the cloud system updates the daily data targets instantly.

---

## What It Does

### 1. User Profile & BMR Calculation
- Users create a profile with age, weight, height, gender, and fitness goal
- The app calculates their **Basal Metabolic Rate (BMR)** using the Mifflin-St Jeor equation
- Personalized daily calorie targets are set based on their goal (weight loss, maintenance, muscle gain)

### 2. Fitness Data Logging
- Users manually log daily fitness data including steps, sleep hours, weight, and calories consumed
- All data is stored persistently in AWS DynamoDB
- Historical logs are displayed for tracking progress over time

### 3. Fitness Tracker Sync (Simulated)
- Simulates syncing with a fitness tracker device
- Generates realistic fitness data (steps: 5,000-15,000, sleep: 6-9 hours)
- Automatically logs synced data to the user's profile

### 4. ML-Powered Analytics
- Analyzes all logged fitness data using a trained **Random Forest ML model**
- Provides insights on:
  - Average daily steps and activity level
  - Sleep quality assessment
  - Weight trend analysis (gain/loss over time)
  - Calorie adherence percentage
- Generates personalized AI insights based on patterns

### 5. AI Meal Plan Generator
- Uses **Google Gemini 2.5 Flash** to generate personalized daily meal plans
- Considers user's calorie target, fitness goal, and dietary preferences (balanced, vegetarian, vegan, high-protein)
- Returns structured meal plan with breakfast, lunch, dinner, and snacks
- Includes macronutrient breakdown (calories, protein, carbs, fat) for each meal

### 6. AI Virtual Fitness Coach
- Powered by **Google Gemini 2.5 Flash** generative AI
- Users can chat with the AI coach for fitness advice, motivation, and guidance
- Coach is personalized with user's profile data (name, age, goal, calorie target)
- Provides short, motivating, and actionable responses

### 7. Image-Based Calorie Estimation (Advanced Feature)
- Users upload a photo of their meal
- **Gemini Vision AI** analyzes the image and identifies the food
- Estimates calorie content with confidence level (high/medium/low)
- Automatically updates the user's daily calorie log
- Shows remaining calories for the day

---

## Technology Stack

### Frontend
| Technology | Purpose |
|-----------|---------|
| HTML5 | Structure and layout |
| CSS3 | Styling with gradient design |
| JavaScript (Vanilla) | Dynamic UI and API calls |

### Backend
| Technology | Purpose |
|-----------|---------|
| Python 3.11 | Core programming language |
| Flask | REST API framework |
| Flask-CORS | Cross-origin resource sharing |
| python-dotenv | Environment variable management |

### Machine Learning
| Technology | Purpose |
|-----------|---------|
| scikit-learn | Random Forest Regression model |
| NumPy | Numerical computations |
| Pandas | Data manipulation |
| Pickle | Model serialization (.pkl) |

### Generative AI
| Technology | Purpose |
|-----------|---------|
| Google Gemini 2.5 Flash | Meal plan generation |
| Google Gemini 2.5 Flash | Virtual fitness coach |
| Google Gemini Vision | Food image calorie estimation |

### Cloud Infrastructure (AWS)
| Service | Purpose |
|---------|---------|
| Amazon ECS Fargate | Serverless container hosting |
| Amazon ECR | Docker image registry |
| Amazon DynamoDB | NoSQL database for user data |
| Amazon S3 | Object storage for images |
| AWS IAM | Security roles and policies |
| Amazon CloudWatch | Application logging and monitoring |

### DevOps
| Technology | Purpose |
|-----------|---------|
| Docker | Application containerization |
| AWS CLI | Cloud resource management |
| Python Scripts | Automated deployment |

---

## Project Structure

```
fitness-planner/
├── app.py                      # Main Flask application (REST API)
├── gemini_service.py           # Google Gemini AI integration
├── ml_predictor.py             # ML model prediction interface
├── train_model.py              # ML model training script
├── calorie_predictor.pkl       # Trained Random Forest model
├── model_info.pkl              # Model metadata and metrics
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Docker container configuration
├── .dockerignore               # Docker build exclusions
├── .env                        # Environment variables (API keys)
├── static/
│   ├── index.html              # Frontend HTML
│   ├── style.css               # Frontend CSS
│   └── app.js                  # Frontend JavaScript
├── deploy_ecs_fargate.py       # AWS ECS deployment script
├── deploy_docker_aws.py        # Docker AWS deployment script
├── update_app.py               # App update/redeploy script
├── get_app_url.py              # Get deployed app URL
├── architecture_diagram.md     # System architecture
└── ML_MODEL_DOCUMENTATION.md  # ML model documentation
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/user/create` | Create user profile with BMR calculation |
| GET | `/api/user/<user_id>` | Get user profile |
| POST | `/api/fitness/log` | Log fitness data |
| GET | `/api/fitness/logs/<user_id>` | Get all fitness logs |
| POST | `/api/fitness/sync-tracker` | Simulate fitness tracker sync |
| GET | `/api/analytics/<user_id>` | Get ML analytics and insights |
| POST | `/api/meal/generate` | Generate AI meal plan |
| POST | `/api/coach/chat` | Chat with AI fitness coach |
| POST | `/api/meal/estimate-calories` | Estimate calories from food image |

---

## ML Model Details

### Algorithm: Random Forest Regressor
- **Purpose**: Predict personalized daily calorie requirements
- **Training Samples**: 5,000 user profiles
- **Features**: Age, weight, height, gender, activity level, fitness goal

### Performance Metrics
| Metric | Value |
|--------|-------|
| R² Score | 0.9870 (98.7% accuracy) |
| Mean Absolute Error | 58.48 kcal |
| Root Mean Squared Error | 76.01 kcal |

### Feature Importance
| Feature | Importance |
|---------|------------|
| Activity Level | 40.38% |
| Weight | 24.69% |
| Goal | 24.21% |
| Height | 5.17% |
| Gender | 3.06% |
| Age | 2.49% |

---

## AWS Architecture

```
User Browser
     │
     │ HTTPS
     ▼
Amazon ECS Fargate (Docker Container)
     │
     ├──► Amazon DynamoDB (User data, logs, meal plans)
     ├──► Amazon S3 (Image storage)
     ├──► Google Gemini API (AI features)
     └──► Amazon CloudWatch (Logs)

Supporting Services:
- Amazon ECR (Docker image storage)
- AWS IAM (Security roles)
- Region: ap-south-1 (Mumbai)
```

---

## Deployment Modes

### Local Development
```bash
# Run with Docker locally
docker run -p 5000:5000 -e GEMINI_API_KEY=<key> fitness-planner:latest

# Or run directly with Python
python app.py
```

### AWS Production
```bash
# Build and deploy to AWS ECS
python update_app.py
```

### Environment Variables
| Variable | Description |
|----------|-------------|
| `GEMINI_API_KEY` | Google Gemini API key |
| `USE_AWS` | Enable AWS mode (true/false) |
| `AWS_REGION` | AWS region (ap-south-1) |
| `S3_BUCKET` | S3 bucket name for images |
| `PORT` | Application port (default: 5000) |

---

## Problem Statement Coverage

| Requirement | Implementation | Status |
|-------------|---------------|--------|
| Cloud Compute | Amazon ECS Fargate | ✓ |
| Data Storage | Amazon DynamoDB + S3 | ✓ |
| Fitness Tracker Sync | Simulated tracker sync API | ✓ |
| ML Analytics | Random Forest model (R²=0.987) | ✓ |
| GenAI Meal Plans | Gemini 2.5 Flash text generation | ✓ |
| Virtual Fitness Coach | Gemini 2.5 Flash chat | ✓ |
| Image Calorie Estimation | Gemini Vision API | ✓ |
| Cloud Data Updates | DynamoDB real-time updates | ✓ |

---

## Key Features Summary

- **Personalized**: Every recommendation is tailored to the user's profile
- **AI-Powered**: Three distinct Gemini AI integrations (text, chat, vision)
- **Cloud-Native**: Fully deployed on AWS with persistent data storage
- **ML-Driven**: Real trained model for calorie prediction with 98.7% accuracy
- **Scalable**: Docker containerization enables easy scaling
- **Dual Mode**: Works both locally and on AWS seamlessly

---

## Team & Academic Context

- **Course**: Cloud Computing / AI Integration
- **Region**: ap-south-1 (Mumbai, India)
- **Deployment**: AWS ECS Fargate with Docker
- **AI Model**: Google Gemini 2.5 Flash
- **ML Framework**: scikit-learn Random Forest

---

*FitPlanner AI - Where Technology Meets Fitness*
