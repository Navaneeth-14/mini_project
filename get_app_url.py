#!/usr/bin/env python3
import boto3
import time

AWS_REGION = 'ap-south-1'
CLUSTER_NAME = 'fitness-planner-cluster'
SERVICE_NAME = 'fitness-planner-service'

ecs_client = boto3.client('ecs', region_name=AWS_REGION)
ec2_client = boto3.client('ec2', region_name=AWS_REGION)

print("Fetching your app URL...")
time.sleep(5)  # Wait a bit for task to start

tasks = ecs_client.list_tasks(cluster=CLUSTER_NAME, serviceName=SERVICE_NAME)

if not tasks['taskArns']:
    print("⚠ No tasks running yet. Wait 1-2 minutes and try again.")
    exit(0)

task_details = ecs_client.describe_tasks(cluster=CLUSTER_NAME, tasks=tasks['taskArns'])

for task in task_details['tasks']:
    status = task['lastStatus']
    print(f"Task status: {status}")
    
    if status != 'RUNNING':
        print("⏳ Task is starting... Wait 1-2 minutes and run this script again.")
        continue
    
    for attachment in task['attachments']:
        for detail in attachment['details']:
            if detail['name'] == 'networkInterfaceId':
                eni_id = detail['value']
                eni = ec2_client.describe_network_interfaces(NetworkInterfaceIds=[eni_id])
                public_ip = eni['NetworkInterfaces'][0].get('Association', {}).get('PublicIp')
                
                if public_ip:
                    print(f"\n✓ Your app is live at: http://{public_ip}:5000")
                    print(f"\nTest it now with all features:")
                    print("- Create user profile")
                    print("- Log fitness data")
                    print("- Generate AI meal plan")
                    print("- Chat with AI coach")
                    print("- Upload food image for calorie estimation")
                else:
                    print("⚠ Public IP not assigned yet. Wait a moment and try again.")
