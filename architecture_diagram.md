# Fitness Planner - AWS Architecture

```
                              ┌─────────────────────┐
                              │   Web Browser       │
                              │   (User Interface)  │
                              └──────────┬──────────┘
                                         │ HTTPS
                                         ▼
        ┌────────────────────────────────────────────────────────────┐
        │                    AWS CLOUD (ap-south-1)                  │
        │                                                            │
        │  ┌──────────────────────────────────────────────────┐    │
        │  │         Amazon ECS Fargate Cluster               │    │
        │  │  ┌────────────────────────────────────────────┐  │    │
        │  │  │   Docker Container (Flask App)             │  │    │
        │  │  │   • REST API Endpoints                     │  │    │
        │  │  │   • BMR Calculation                        │  │    │
        │  │  │   • ML Analytics Engine                    │  │    │
        │  │  │   • Tracker Sync Simulation                │  │    │
        │  │  └────────────────────────────────────────────┘  │    │
        │  │         Image: Amazon ECR                        │    │
        │  └──────────────────┬───────────────────────────────┘    │
        │                     │                                     │
        │         ┌───────────┼───────────┐                        │
        │         │           │           │                        │
        │         ▼           ▼           ▼                        │
        │  ┌──────────┐ ┌──────────┐ ┌─────────────────┐         │
        │  │ DynamoDB │ │    S3    │ │  IAM Roles &    │         │
        │  │          │ │          │ │  CloudWatch     │         │
        │  │ • users  │ │ • images │ │  • Execution    │         │
        │  │ • logs   │ │          │ │  • Task Role    │         │
        │  │ • plans  │ │          │ │  • Logging      │         │
        │  └──────────┘ └──────────┘ └─────────────────┘         │
        │                     │                                     │
        └─────────────────────┼─────────────────────────────────────┘
                              │ API Call
                              ▼
                    ┌──────────────────────┐
                    │  Google Gemini API   │
                    │  (External Service)  │
                    │  • gemini-2.5-flash  │
                    │  • Text Generation   │
                    │  • Vision Analysis   │
                    └──────────────────────┘

KEY FEATURES:
✓ Cloud Compute:    ECS Fargate (Serverless Containers)
✓ Data Storage:     DynamoDB (NoSQL) + S3 (Object Storage)
✓ GenAI:            Gemini API (Meal Plans + Fitness Coach)
✓ Advanced Feature: Image-based Calorie Estimation (Vision AI)
✓ ML Analytics:     Activity, Sleep, Weight Trend Analysis
```
