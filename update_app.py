#!/usr/bin/env python3
"""
Quick update script for Fitness Planner
Rebuilds, pushes, and redeploys to ECS
"""

import subprocess
import sys

AWS_REGION = 'ap-south-1'
ACCOUNT_ID = '704811216421'
IMAGE_URI = f"{ACCOUNT_ID}.dkr.ecr.{AWS_REGION}.amazonaws.com/fitness-planner:latest"
CLUSTER_NAME = 'fitness-planner-cluster'
SERVICE_NAME = 'fitness-planner-service'

def run_command(cmd, description):
    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"{'='*60}")
    print(f"Running: {cmd}\n")
    
    result = subprocess.run(cmd, shell=True)
    
    if result.returncode != 0:
        print(f"\n✗ Error: {description} failed!")
        sys.exit(1)
    
    print(f"✓ {description} completed successfully")

print("=" * 60)
print("UPDATING FITNESS PLANNER ON AWS")
print("=" * 60)

# Step 1: Build Docker image
run_command(
    "docker build -t fitness-planner:latest .",
    "Step 1/4: Building Docker image"
)

# Step 2: Tag image for ECR
run_command(
    f"docker tag fitness-planner:latest {IMAGE_URI}",
    "Step 2/4: Tagging image for ECR"
)

# Step 3: Push to ECR
run_command(
    f"docker push {IMAGE_URI}",
    "Step 3/4: Pushing image to ECR"
)

# Step 4: Update ECS service
run_command(
    f"aws ecs update-service --cluster {CLUSTER_NAME} --service {SERVICE_NAME} --force-new-deployment --region {AWS_REGION}",
    "Step 4/4: Updating ECS service"
)

print("\n" + "=" * 60)
print("UPDATE COMPLETE!")
print("=" * 60)
print("\nYour app will be updated in 2-3 minutes.")
print("\nCheck deployment status:")
print(f"aws ecs describe-services --cluster {CLUSTER_NAME} --services {SERVICE_NAME} --region {AWS_REGION} --query 'services[0].deployments[0].{{Status:status,Running:runningCount,Desired:desiredCount}}'")
print("\nGet app URL:")
print("python get_app_url.py")
