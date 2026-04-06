from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from gemini_service import GeminiService
import boto3
from decimal import Decimal

# Helper to convert Decimal to int/float for JSON serialization
def decimal_to_number(obj):
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    raise TypeError

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super(DecimalEncoder, self).default(obj)

load_dotenv()

app = Flask(__name__, static_folder='static')
app.json_encoder = DecimalEncoder
CORS(app)

# AWS Configuration
USE_AWS = os.getenv('USE_AWS', 'false').lower() == 'true'

if USE_AWS:
    dynamodb = boto3.resource('dynamodb', region_name=os.getenv('AWS_REGION', 'ap-south-1'))
    s3 = boto3.client('s3', region_name=os.getenv('AWS_REGION', 'ap-south-1'))
    
    users_table = dynamodb.Table('fitness-planner-users')
    logs_table = dynamodb.Table('fitness-planner-logs')
    plans_table = dynamodb.Table('fitness-planner-meal-plans')
    
    S3_BUCKET = os.getenv('S3_BUCKET', 'fitness-planner-meal-images-704811216421')
else:
    # In-memory storage for local development
    users = {}
    fitness_logs = {}
    meal_plans = {}

gemini = GeminiService()

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)

@app.route('/api/user/create', methods=['POST'])
def create_user():
    data = request.json
    user_id = data['name'].lower().replace(' ', '_')
    
    # Calculate BMR (Mifflin-St Jeor)
    weight_kg = data['weight']
    height_cm = data['height']
    age = data['age']
    gender = data['gender']
    
    if gender == 'male':
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    else:
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
    
    # Activity multiplier based on goal
    goal_multipliers = {
        'weight_loss': 1.2,
        'maintenance': 1.55,
        'muscle_gain': 1.75
    }
    
    daily_calories = int(bmr * goal_multipliers.get(data['goal'], 1.55))
    
    user_data = {
        'name': data['name'],
        'age': age,
        'gender': gender,
        'height': height_cm,
        'weight': weight_kg,
        'goal': data['goal'],
        'bmr': int(bmr),
        'daily_calories': daily_calories,
        'created_at': datetime.now().isoformat()
    }
    
    if USE_AWS:
        users_table.put_item(Item={'user_id': user_id, **user_data})
    else:
        users[user_id] = user_data
        fitness_logs[user_id] = []
    
    return jsonify({'user_id': user_id, 'user': user_data})

@app.route('/api/user/<user_id>', methods=['GET'])
def get_user(user_id):
    if USE_AWS:
        try:
            response = users_table.get_item(Key={'user_id': user_id})
            if 'Item' not in response:
                return jsonify({'error': 'User not found'}), 404
            return jsonify(json.loads(json.dumps(response['Item'], cls=DecimalEncoder)))
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        if user_id not in users:
            return jsonify({'error': 'User not found'}), 404
        return jsonify(users[user_id])

@app.route('/api/fitness/log', methods=['POST'])
def log_fitness():
    data = request.json
    user_id = data['user_id']
    
    # Check if user exists
    if USE_AWS:
        try:
            response = users_table.get_item(Key={'user_id': user_id})
            if 'Item' not in response:
                return jsonify({'error': 'User not found'}), 404
            user = response['Item']
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        if user_id not in users:
            return jsonify({'error': 'User not found'}), 404
        user = users[user_id]
    
    log_entry = {
        'date': data.get('date', datetime.now().strftime('%Y-%m-%d')),
        'steps': data.get('steps', 0),
        'sleep_hours': data.get('sleep_hours', 0),
        'weight': data.get('weight', float(user['weight'])),
        'calories_consumed': data.get('calories_consumed', 0)
    }
    
    if USE_AWS:
        import uuid
        log_id = str(uuid.uuid4())
        logs_table.put_item(Item={
            'log_id': log_id,
            'user_id': user_id,
            **log_entry
        })
    else:
        fitness_logs[user_id].append(log_entry)
    
    return jsonify({'message': 'Log added', 'log': log_entry})

@app.route('/api/fitness/logs/<user_id>', methods=['GET'])
def get_fitness_logs(user_id):
    if USE_AWS:
        try:
            response = logs_table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id}
            )
            logs = response.get('Items', [])
            return jsonify(json.loads(json.dumps(logs, cls=DecimalEncoder)))
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        if user_id not in fitness_logs:
            return jsonify({'error': 'User not found'}), 404
        return jsonify(fitness_logs[user_id])

@app.route('/api/fitness/sync-tracker', methods=['POST'])
def sync_tracker():
    import random
    import uuid
    data = request.json
    user_id = data['user_id']
    
    # Check if user exists and get weight
    if USE_AWS:
        try:
            response = users_table.get_item(Key={'user_id': user_id})
            if 'Item' not in response:
                return jsonify({'error': 'User not found'}), 404
            user = response['Item']
            current_weight = float(user['weight'])
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        if user_id not in users:
            return jsonify({'error': 'User not found'}), 404
        current_weight = users[user_id]['weight']
    
    # Simulate fitness tracker data (realistic ranges)
    synced_data = {
        'user_id': user_id,
        'date': datetime.now().strftime('%Y-%m-%d'),
        'steps': random.randint(5000, 15000),
        'sleep_hours': round(random.uniform(6.0, 9.0), 1),
        'weight': current_weight + round(random.uniform(-0.5, 0.5), 1),
        'calories_consumed': random.randint(1500, 2500)
    }
    
    if USE_AWS:
        log_id = str(uuid.uuid4())
        logs_table.put_item(Item={'log_id': log_id, **synced_data})
    else:
        fitness_logs[user_id].append(synced_data)
    
    return jsonify({'message': 'Tracker synced successfully', 'data': synced_data})

@app.route('/api/analytics/<user_id>', methods=['GET'])
def get_analytics(user_id):
    # Get user and logs
    if USE_AWS:
        try:
            user_response = users_table.get_item(Key={'user_id': user_id})
            if 'Item' not in user_response:
                return jsonify({'error': 'User not found'}), 404
            user = user_response['Item']
            
            logs_response = logs_table.query(
                KeyConditionExpression='user_id = :uid',
                ExpressionAttributeValues={':uid': user_id}
            )
            logs = logs_response.get('Items', [])
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        if user_id not in users or user_id not in fitness_logs:
            return jsonify({'error': 'User not found'}), 404
        user = users[user_id]
        logs = fitness_logs[user_id]
    
    if len(logs) == 0:
        return jsonify({'message': 'No data available for analysis'})
    
    # Calculate analytics (convert Decimal to float for calculations)
    total_logs = len(logs)
    avg_steps = sum(float(log['steps']) for log in logs) / total_logs
    avg_sleep = sum(float(log['sleep_hours']) for log in logs) / total_logs
    avg_calories = sum(float(log['calories_consumed']) for log in logs) / total_logs
    
    # Weight trend
    weights = [float(log['weight']) for log in logs]
    weight_change = weights[-1] - weights[0] if len(weights) > 1 else 0
    
    # Sleep quality score (7-9 hours is optimal)
    sleep_quality = 'Good' if 7 <= avg_sleep <= 9 else 'Needs Improvement'
    
    # Activity level
    if avg_steps >= 10000:
        activity_level = 'Excellent'
    elif avg_steps >= 7000:
        activity_level = 'Good'
    elif avg_steps >= 5000:
        activity_level = 'Moderate'
    else:
        activity_level = 'Low'
    
    # Calorie adherence
    target_calories = float(user['daily_calories'])
    calorie_adherence = (avg_calories / target_calories) * 100
    
    # Generate insights
    insights = []
    
    if weight_change < -1:
        insights.append(f"Great progress! You've lost {abs(weight_change):.1f}kg")
    elif weight_change > 1:
        insights.append(f"Weight increased by {weight_change:.1f}kg. Stay focused!")
    else:
        insights.append("Weight is stable. Keep up the consistency!")
    
    if avg_sleep < 7:
        insights.append(f"Try to get more sleep. Current avg: {avg_sleep:.1f}h")
    elif avg_sleep > 9:
        insights.append(f"You might be oversleeping. Current avg: {avg_sleep:.1f}h")
    else:
        insights.append(f"Excellent sleep pattern! Avg: {avg_sleep:.1f}h")
    
    if avg_steps < 7000:
        insights.append(f"Increase daily activity. Current avg: {int(avg_steps)} steps")
    else:
        insights.append(f"Great activity level! Avg: {int(avg_steps)} steps/day")
    
    if calorie_adherence > 110:
        insights.append("You're consuming more calories than your target")
    elif calorie_adherence < 90:
        insights.append("You're under your calorie target. Eat more!")
    else:
        insights.append("Perfect calorie adherence!")
    
    analytics = {
        'total_logs': total_logs,
        'avg_steps': int(avg_steps),
        'avg_sleep': round(avg_sleep, 1),
        'avg_calories': int(avg_calories),
        'weight_change': round(weight_change, 1),
        'sleep_quality': sleep_quality,
        'activity_level': activity_level,
        'calorie_adherence': round(calorie_adherence, 1),
        'insights': insights
    }
    
    return jsonify(analytics)

@app.route('/api/meal/generate', methods=['POST'])
def generate_meal_plan():
    data = request.json
    user_id = data['user_id']
    
    # Get user
    if USE_AWS:
        try:
            response = users_table.get_item(Key={'user_id': user_id})
            if 'Item' not in response:
                return jsonify({'error': 'User not found'}), 404
            user = response['Item']
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        if user_id not in users:
            return jsonify({'error': 'User not found'}), 404
        user = users[user_id]
    
    dietary_pref = data.get('dietary_preference', 'balanced')
    
    prompt = f"""Generate a daily meal plan for:
- Calories: {user['daily_calories']} kcal
- Goal: {user['goal']}
- Dietary preference: {dietary_pref}

Return ONLY valid JSON in this exact format:
{{
  "breakfast": {{"name": "meal name", "calories": 400, "protein": 20, "carbs": 50, "fat": 15}},
  "lunch": {{"name": "meal name", "calories": 500, "protein": 30, "carbs": 60, "fat": 20}},
  "dinner": {{"name": "meal name", "calories": 450, "protein": 25, "carbs": 55, "fat": 18}},
  "snacks": {{"name": "snack name", "calories": 200, "protein": 10, "carbs": 25, "fat": 8}}
}}"""
    
    try:
        meal_plan = gemini.generate_meal_plan(prompt)
        
        if meal_plan:
            plan_id = f"{user_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            if USE_AWS:
                plans_table.put_item(Item={
                    'plan_id': plan_id,
                    'user_id': user_id,
                    'plan': json.dumps(meal_plan),
                    'created_at': datetime.now().isoformat()
                })
            else:
                meal_plans[plan_id] = {
                    'user_id': user_id,
                    'plan': meal_plan,
                    'created_at': datetime.now().isoformat()
                }
            
            return jsonify({'plan_id': plan_id, 'meal_plan': meal_plan})
        else:
            return jsonify({'error': 'Failed to generate meal plan - API returned null'}), 500
    except Exception as e:
        print(f"Error generating meal plan: {str(e)}")
        return jsonify({'error': f'Error: {str(e)}'}), 500

@app.route('/api/coach/chat', methods=['POST'])
def coach_chat():
    data = request.json
    user_id = data['user_id']
    message = data['message']
    
    # Get user
    if USE_AWS:
        try:
            response = users_table.get_item(Key={'user_id': user_id})
            if 'Item' not in response:
                return jsonify({'error': 'User not found'}), 404
            user = response['Item']
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        if user_id not in users:
            return jsonify({'error': 'User not found'}), 404
        user = users[user_id]
    
    prompt = f"""You are a fitness coach. User profile:
- Name: {user['name']}, Age: {user['age']}, Goal: {user['goal']}
- Daily calories: {user['daily_calories']} kcal

User asks: {message}

Give a short, motivating, and helpful response (max 3 sentences)."""
    
    try:
        response = gemini.chat(prompt)
        
        if response:
            return jsonify({'response': response})
        else:
            return jsonify({'response': 'Sorry, I could not generate a response. Please try again.'}), 200
    except Exception as e:
        print(f"Error in coach chat: {str(e)}")
        return jsonify({'response': f'Error: {str(e)}'}), 500

@app.route('/api/meal/estimate-calories', methods=['POST'])
def estimate_calories():
    if 'image' not in request.files:
        return jsonify({'error': 'No image provided'}), 400
    
    image = request.files['image']
    user_id = request.form.get('user_id')
    
    # Get user
    if USE_AWS:
        try:
            response = users_table.get_item(Key={'user_id': user_id})
            if 'Item' not in response:
                return jsonify({'error': 'User not found'}), 404
            user = response['Item']
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        if user_id not in users:
            return jsonify({'error': 'User not found'}), 404
        user = users[user_id]
    
    # Save image temporarily
    img_path = f"temp_{user_id}.jpg"
    image.save(img_path)
    
    prompt = """Analyze this food image and estimate calories. Return ONLY valid JSON:
{"food_name": "name", "estimated_calories": 500, "confidence": "high/medium/low"}"""
    
    result = gemini.analyze_image(img_path, prompt)
    
    # Clean up
    if os.path.exists(img_path):
        os.remove(img_path)
    
    if result:
        # Update today's log
        today = datetime.now().strftime('%Y-%m-%d')
        
        if USE_AWS:
            import uuid
            # Get today's logs - scan with filter since date is not a key
            try:
                logs_response = logs_table.scan(
                    FilterExpression='user_id = :uid AND #d = :today',
                    ExpressionAttributeNames={'#d': 'date'},
                    ExpressionAttributeValues={':uid': user_id, ':today': today}
                )
                today_logs = logs_response.get('Items', [])
                
                if today_logs:
                    # Update existing log
                    log_id = today_logs[0]['log_id']
                    current_calories = int(today_logs[0].get('calories_consumed', 0))
                    logs_table.update_item(
                        Key={'log_id': log_id, 'user_id': user_id},
                        UpdateExpression='SET calories_consumed = :cal',
                        ExpressionAttributeValues={':cal': current_calories + result['estimated_calories']}
                    )
                else:
                    # Create new log
                    log_id = str(uuid.uuid4())
                    logs_table.put_item(Item={
                        'log_id': log_id,
                        'user_id': user_id,
                        'date': today,
                        'steps': 0,
                        'sleep_hours': 0,
                        'weight': float(user['weight']),
                        'calories_consumed': result['estimated_calories']
                    })
            except Exception as e:
                print(f"Error updating log: {str(e)}")
                # Continue anyway to return the result
        else:
            user_logs = fitness_logs.get(user_id, [])
            today_log = next((log for log in user_logs if log['date'] == today), None)
            
            if today_log:
                today_log['calories_consumed'] += result['estimated_calories']
            else:
                new_log = {
                    'date': today,
                    'steps': 0,
                    'sleep_hours': 0,
                    'weight': user['weight'],
                    'calories_consumed': result['estimated_calories']
                }
                fitness_logs[user_id].append(new_log)
        
        remaining = float(user['daily_calories']) - result['estimated_calories']
        result['remaining_calories'] = remaining
        
        return jsonify(result)
    
    return jsonify({'error': 'Failed to analyze image'}), 500

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', debug=False, port=port)
