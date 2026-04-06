#!/usr/bin/env python3
"""
Deploy Dockerized Fitness Planner to AWS
Uses ECR + App Runner for simple deployment
"""

import boto3
import subprocess
import json
import time

# Configuration
AWS_REGION = 'ap-south-1'
ECR_REPO_NAME = 'fitness-planner'
APP_RUNNER_SERVICE_NAME = 'fitness-planner-service'
ACCOUNT_ID = boto3.client('sts').get_caller_identity()['Account']

ecr_client = boto3.client('ecr', region_name=AWS_REGION)
apprunner_client = boto3.client('apprunner', region_name=AWS_REGION)
iam_client = boto3.client('iam')

print("=" * 60)
print("DOCKER AWS DEPLOYMENT STARTED")
print("=" * 60)

# Step 1: Create ECR Repository
print("\n[1/5] Creating ECR Repository...")
try:
    response = ecr_client.create_repository(
        repositoryName=ECR_REPO_NAME,
        imageScanningConfiguration={'scanOnPush': True}
    )
    repo_uri = response['repository']['repositoryUri']
    print(f"✓ Created ECR repository: {repo_uri}")
except ecr_client.exceptions.RepositoryAlreadyExistsException:
    response = ecr_client.describe_repositories(repositoryNames=[ECR_REPO_NAME])
    repo_uri = response['repositories'][0]['repositoryUri']
    print(f"✓ ECR repository already exists: {repo_uri}")

# Step 2: Get ECR login and push image
print("\n[2/5] Pushing Docker image to ECR...")
print("Getting ECR login credentials...")

# Get ECR login password
login_response = ecr_client.get_authorization_token()
auth_data = login_response['authorizationData'][0]
token = auth_data['authorizationToken']

# Docker login to ECR
ecr_url = f"{ACCOUNT_ID}.dkr.ecr.{AWS_REGION}.amazonaws.com"
print(f"Logging into ECR: {ecr_url}")

login_cmd = f'aws ecr get-login-password --region {AWS_REGION} | docker login --username AWS --password-stdin {ecr_url}'
subprocess.run(login_cmd, shell=True, check=True)

# Tag and push image
image_tag = f"{repo_uri}:latest"
print(f"Tagging image: {image_tag}")
subprocess.run(f"docker tag fitness-planner:latest {image_tag}", shell=True, check=True)

print("Pushing image to ECR (this may take a few minutes)...")
subprocess.run(f"docker push {image_tag}", shell=True, check=True)
print("✓ Image pushed successfully")

# Step 3: Create IAM role for App Runner
print("\n[3/5] Creating IAM roles for App Runner...")

# Instance role (for app to access DynamoDB/S3)
instance_role_name = 'fitness-planner-apprunner-instance-role'
try:
    instance_role = iam_client.create_role(
        RoleName=instance_role_name,
        AssumeRolePolicyDocument=json.dumps({
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Principal": {"Service": "tasks.apprunner.amazonaws.com"},
                "Action": "sts:AssumeRole"
            }]
        })
    )
    instance_role_arn = instance_role['Role']['Arn']
    print(f"✓ Created instance role: {instance_role_arn}")
    
    # Attach policies for DynamoDB and S3
    iam_client.attach_role_policy(
        RoleName=instance_role_name,
        PolicyArn='arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess'
    )
    iam_client.attach_role_policy(
        RoleName=instance_role_name,
        PolicyArn='arn:aws:iam::aws:policy/AmazonS3FullAccess'
    )
    print("✓ Attached DynamoDB and S3 policies")
    time.sleep(10)  # Wait for role to propagate
except iam_client.exceptions.EntityAlreadyExistsException:
    instance_role_arn = f"arn:aws:iam::{ACCOUNT_ID}:role/{instance_role_name}"
    print(f"✓ Instance role already exists: {instance_role_arn}")

# Access role (for App Runner to pull from ECR)
access_role_name = 'fitness-planner-apprunner-access-role'
try:
    access_role = iam_client.create_role(
        RoleName=access_role_name,
        AssumeRolePolicyDocument=json.dumps({
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Principal": {"Service": "build.apprunner.amazonaws.com"},
                "Action": "sts:AssumeRole"
            }]
        })
    )
    access_role_arn = access_role['Role']['Arn']
    print(f"✓ Created access role: {access_role_arn}")
    
    iam_client.attach_role_policy(
        RoleName=access_role_name,
        PolicyArn='arn:aws:iam::aws:policy/service-role/AWSAppRunnerServicePolicyForECRAccess'
    )
    print("✓ Attached ECR access policy")
    time.sleep(10)
except iam_client.exceptions.EntityAlreadyExistsException:
    access_role_arn = f"arn:aws:iam::{ACCOUNT_ID}:role/{access_role_name}"
    print(f"✓ Access role already exists: {access_role_arn}")

# Step 4: Get Gemini API key from .env
print("\n[4/5] Reading environment variables...")
gemini_key = ""
try:
    with open('.env', 'r') as f:
        for line in f:
            if line.startswith('GEMINI_API_KEY='):
                gemini_key = line.split('=', 1)[1].strip()
                print(f"✓ Found GEMINI_API_KEY: {gemini_key[:10]}...")
                break
except FileNotFoundError:
    print("⚠ .env file not found, you'll need to set GEMINI_API_KEY manually")

# Step 5: Create App Runner service
print("\n[5/5] Creating App Runner service...")

try:
    service_response = apprunner_client.create_service(
        ServiceName=APP_RUNNER_SERVICE_NAME,
        SourceConfiguration={
            'ImageRepository': {
                'ImageIdentifier': image_tag,
                'ImageRepositoryType': 'ECR',
                'ImageConfiguration': {
                    'Port': '5000',
                    'RuntimeEnvironmentVariables': {
                        'USE_AWS': 'true',
                        'AWS_REGION': AWS_REGION,
                        'GEMINI_API_KEY': gemini_key,
                        'S3_BUCKET': f'fitness-planner-meal-images-{ACCOUNT_ID}'
                    }
                }
            },
            'AuthenticationConfiguration': {
                'AccessRoleArn': access_role_arn
            },
            'AutoDeploymentsEnabled': False
        },
        InstanceConfiguration={
            'Cpu': '1 vCPU',
            'Memory': '2 GB',
            'InstanceRoleArn': instance_role_arn
        },
        HealthCheckConfiguration={
            'Protocol': 'HTTP',
            'Path': '/',
            'Interval': 10,
            'Timeout': 5,
            'HealthyThreshold': 1,
            'UnhealthyThreshold': 5
        }
    )
    
    service_arn = service_response['Service']['ServiceArn']
    service_url = service_response['Service']['ServiceUrl']
    
    print(f"✓ App Runner service created!")
    print(f"Service ARN: {service_arn}")
    print(f"Service URL: https://{service_url}")
    
    print("\n⏳ Waiting for service to be ready (this takes 3-5 minutes)...")
    print("You can check status in AWS Console: App Runner > Services")
    
except Exception as e:
    print(f"✗ Error creating service: {e}")
    print("\nIf service already exists, update it with:")
    print(f"aws apprunner update-service --service-arn <arn> --source-configuration ...")

print("\n" + "=" * 60)
print("DEPLOYMENT COMPLETE")
print("=" * 60)
print(f"\nECR Repository: {repo_uri}")
print(f"Image Tag: {image_tag}")
print("\nNext steps:")
print("1. Wait for App Runner service to be 'Running' status")
print("2. Access your app at the Service URL shown above")
print("3. Test all features with AWS DynamoDB and S3")
print("\nTo update the app later:")
print("1. Rebuild: docker build -t fitness-planner:latest .")
print(f"2. Tag: docker tag fitness-planner:latest {image_tag}")
print(f"3. Push: docker push {image_tag}")
print("4. In AWS Console: App Runner > Deploy")
