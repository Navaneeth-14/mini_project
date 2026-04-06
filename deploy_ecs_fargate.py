#!/usr/bin/env python3
"""
Deploy Dockerized Fitness Planner to AWS ECS Fargate
Uses ECR + ECS + ALB for production deployment
"""

import boto3
import json
import time

# Configuration
AWS_REGION = 'ap-south-1'
CLUSTER_NAME = 'fitness-planner-cluster'
SERVICE_NAME = 'fitness-planner-service'
TASK_FAMILY = 'fitness-planner-task'
ACCOUNT_ID = boto3.client('sts').get_caller_identity()['Account']
IMAGE_URI = f"{ACCOUNT_ID}.dkr.ecr.{AWS_REGION}.amazonaws.com/fitness-planner:latest"

ecs_client = boto3.client('ecs', region_name=AWS_REGION)
ec2_client = boto3.client('ec2', region_name=AWS_REGION)
elbv2_client = boto3.client('elbv2', region_name=AWS_REGION)
iam_client = boto3.client('iam')

print("=" * 60)
print("ECS FARGATE DEPLOYMENT STARTED")
print("=" * 60)

# Get Gemini API key
gemini_key = ""
try:
    with open('.env', 'r') as f:
        for line in f:
            if line.startswith('GEMINI_API_KEY='):
                gemini_key = line.split('=', 1)[1].strip()
                break
except FileNotFoundError:
    pass

# Step 1: Create ECS Cluster
print("\n[1/7] Creating ECS Cluster...")
try:
    cluster_response = ecs_client.create_cluster(
        clusterName=CLUSTER_NAME,
        capacityProviders=['FARGATE'],
        defaultCapacityProviderStrategy=[
            {'capacityProvider': 'FARGATE', 'weight': 1}
        ]
    )
    print(f"✓ Created cluster: {CLUSTER_NAME}")
except Exception as e:
    if 'ClusterAlreadyExists' in str(e) or 'already exists' in str(e):
        print(f"✓ Cluster already exists: {CLUSTER_NAME}")
    else:
        raise

# Step 2: Create IAM execution role
print("\n[2/7] Creating IAM execution role...")
execution_role_name = 'fitness-planner-ecs-execution-role'
try:
    execution_role = iam_client.create_role(
        RoleName=execution_role_name,
        AssumeRolePolicyDocument=json.dumps({
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Principal": {"Service": "ecs-tasks.amazonaws.com"},
                "Action": "sts:AssumeRole"
            }]
        })
    )
    execution_role_arn = execution_role['Role']['Arn']
    print(f"✓ Created execution role: {execution_role_arn}")
    
    iam_client.attach_role_policy(
        RoleName=execution_role_name,
        PolicyArn='arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy'
    )
    time.sleep(5)
except iam_client.exceptions.EntityAlreadyExistsException:
    execution_role_arn = f"arn:aws:iam::{ACCOUNT_ID}:role/{execution_role_name}"
    print(f"✓ Execution role already exists: {execution_role_arn}")

# Step 3: Create IAM task role (for app to access DynamoDB/S3)
print("\n[3/7] Creating IAM task role...")
task_role_name = 'fitness-planner-ecs-task-role'
try:
    task_role = iam_client.create_role(
        RoleName=task_role_name,
        AssumeRolePolicyDocument=json.dumps({
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Principal": {"Service": "ecs-tasks.amazonaws.com"},
                "Action": "sts:AssumeRole"
            }]
        })
    )
    task_role_arn = task_role['Role']['Arn']
    print(f"✓ Created task role: {task_role_arn}")
    
    iam_client.attach_role_policy(
        RoleName=task_role_name,
        PolicyArn='arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess'
    )
    iam_client.attach_role_policy(
        RoleName=task_role_name,
        PolicyArn='arn:aws:iam::aws:policy/AmazonS3FullAccess'
    )
    print("✓ Attached DynamoDB and S3 policies")
    time.sleep(5)
except iam_client.exceptions.EntityAlreadyExistsException:
    task_role_arn = f"arn:aws:iam::{ACCOUNT_ID}:role/{task_role_name}"
    print(f"✓ Task role already exists: {task_role_arn}")

# Step 4: Register task definition
print("\n[4/7] Registering ECS task definition...")
task_def = ecs_client.register_task_definition(
    family=TASK_FAMILY,
    networkMode='awsvpc',
    requiresCompatibilities=['FARGATE'],
    cpu='512',  # 0.5 vCPU
    memory='1024',  # 1 GB
    executionRoleArn=execution_role_arn,
    taskRoleArn=task_role_arn,
    containerDefinitions=[
        {
            'name': 'fitness-planner',
            'image': IMAGE_URI,
            'portMappings': [
                {
                    'containerPort': 5000,
                    'protocol': 'tcp'
                }
            ],
            'environment': [
                {'name': 'USE_AWS', 'value': 'true'},
                {'name': 'AWS_REGION', 'value': AWS_REGION},
                {'name': 'GEMINI_API_KEY', 'value': gemini_key},
                {'name': 'S3_BUCKET', 'value': f'fitness-planner-meal-images-{ACCOUNT_ID}'},
                {'name': 'PORT', 'value': '5000'}
            ],
            'logConfiguration': {
                'logDriver': 'awslogs',
                'options': {
                    'awslogs-group': f'/ecs/{TASK_FAMILY}',
                    'awslogs-region': AWS_REGION,
                    'awslogs-stream-prefix': 'ecs',
                    'awslogs-create-group': 'true'
                }
            }
        }
    ]
)
print(f"✓ Registered task definition: {TASK_FAMILY}:{task_def['taskDefinition']['revision']}")

# Step 5: Get VPC and subnets
print("\n[5/7] Getting VPC and subnet information...")
vpcs = ec2_client.describe_vpcs(Filters=[{'Name': 'isDefault', 'Values': ['true']}])
vpc_id = vpcs['Vpcs'][0]['VpcId']
print(f"✓ Using VPC: {vpc_id}")

subnets = ec2_client.describe_subnets(Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}])
subnet_ids = [subnet['SubnetId'] for subnet in subnets['Subnets']]
print(f"✓ Found {len(subnet_ids)} subnets")

# Step 6: Create security group
print("\n[6/7] Creating security group...")
sg_name = 'fitness-planner-sg'
try:
    sg_response = ec2_client.create_security_group(
        GroupName=sg_name,
        Description='Security group for Fitness Planner ECS service',
        VpcId=vpc_id
    )
    sg_id = sg_response['GroupId']
    print(f"✓ Created security group: {sg_id}")
    
    # Allow inbound HTTP traffic
    ec2_client.authorize_security_group_ingress(
        GroupId=sg_id,
        IpPermissions=[
            {
                'IpProtocol': 'tcp',
                'FromPort': 5000,
                'ToPort': 5000,
                'IpRanges': [{'CidrIp': '0.0.0.0/0'}]
            }
        ]
    )
    print("✓ Added inbound rule for port 5000")
except ec2_client.exceptions.ClientError as e:
    if 'InvalidGroup.Duplicate' in str(e):
        sgs = ec2_client.describe_security_groups(
            Filters=[
                {'Name': 'group-name', 'Values': [sg_name]},
                {'Name': 'vpc-id', 'Values': [vpc_id]}
            ]
        )
        sg_id = sgs['SecurityGroups'][0]['GroupId']
        print(f"✓ Security group already exists: {sg_id}")
    else:
        raise

# Step 7: Create ECS service
print("\n[7/7] Creating ECS service...")
try:
    service_response = ecs_client.create_service(
        cluster=CLUSTER_NAME,
        serviceName=SERVICE_NAME,
        taskDefinition=TASK_FAMILY,
        desiredCount=1,
        launchType='FARGATE',
        networkConfiguration={
            'awsvpcConfiguration': {
                'subnets': subnet_ids,
                'securityGroups': [sg_id],
                'assignPublicIp': 'ENABLED'
            }
        }
    )
    print(f"✓ Created ECS service: {SERVICE_NAME}")
except Exception as e:
    if 'ServiceAlreadyExists' in str(e) or 'already exists' in str(e):
        print(f"✓ Service already exists, updating...")
        ecs_client.update_service(
            cluster=CLUSTER_NAME,
            service=SERVICE_NAME,
            taskDefinition=TASK_FAMILY,
            forceNewDeployment=True
        )
        print(f"✓ Updated service: {SERVICE_NAME}")
    else:
        raise

print("\n⏳ Waiting for service to start (2-3 minutes)...")
time.sleep(30)

# Get task public IP
print("\nFetching task public IP...")
tasks = ecs_client.list_tasks(cluster=CLUSTER_NAME, serviceName=SERVICE_NAME)
if tasks['taskArns']:
    task_details = ecs_client.describe_tasks(cluster=CLUSTER_NAME, tasks=tasks['taskArns'])
    for task in task_details['tasks']:
        for attachment in task['attachments']:
            for detail in attachment['details']:
                if detail['name'] == 'networkInterfaceId':
                    eni_id = detail['value']
                    eni = ec2_client.describe_network_interfaces(NetworkInterfaceIds=[eni_id])
                    public_ip = eni['NetworkInterfaces'][0].get('Association', {}).get('PublicIp')
                    if public_ip:
                        print(f"\n✓ Your app is running at: http://{public_ip}:5000")
                        break

print("\n" + "=" * 60)
print("DEPLOYMENT COMPLETE")
print("=" * 60)
print(f"\nCluster: {CLUSTER_NAME}")
print(f"Service: {SERVICE_NAME}")
print(f"Image: {IMAGE_URI}")
print("\nTo check service status:")
print(f"aws ecs describe-services --cluster {CLUSTER_NAME} --services {SERVICE_NAME} --region {AWS_REGION}")
print("\nTo view logs:")
print(f"aws logs tail /ecs/{TASK_FAMILY} --follow --region {AWS_REGION}")
print("\nTo update the app:")
print("1. Rebuild: docker build -t fitness-planner:latest .")
print(f"2. Tag: docker tag fitness-planner:latest {IMAGE_URI}")
print(f"3. Push: docker push {IMAGE_URI}")
print(f"4. Update: aws ecs update-service --cluster {CLUSTER_NAME} --service {SERVICE_NAME} --force-new-deployment --region {AWS_REGION}")
