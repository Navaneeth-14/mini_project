"""
ML Model Training Script for Fitness Analytics
Trains a regression model to predict daily calorie needs based on user metrics
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
import pickle

# Generate synthetic training data (simulating real user data)
np.random.seed(42)
n_samples = 5000

# Features: age, weight, height, gender (0=female, 1=male), activity_level (1-5), goal (0=loss, 1=maintain, 2=gain)
data = {
    'age': np.random.randint(18, 65, n_samples),
    'weight': np.random.uniform(50, 120, n_samples),
    'height': np.random.uniform(150, 200, n_samples),
    'gender': np.random.randint(0, 2, n_samples),
    'activity_level': np.random.randint(1, 6, n_samples),
    'goal': np.random.randint(0, 3, n_samples)
}

df = pd.DataFrame(data)

# Calculate target: daily calorie needs using Mifflin-St Jeor equation
def calculate_calories(row):
    # Base BMR calculation
    if row['gender'] == 1:  # male
        bmr = 10 * row['weight'] + 6.25 * row['height'] - 5 * row['age'] + 5
    else:  # female
        bmr = 10 * row['weight'] + 6.25 * row['height'] - 5 * row['age'] - 161
    
    # Activity multiplier
    activity_multipliers = {1: 1.2, 2: 1.375, 3: 1.55, 4: 1.725, 5: 1.9}
    calories = bmr * activity_multipliers[row['activity_level']]
    
    # Goal adjustment
    if row['goal'] == 0:  # weight loss
        calories *= 0.85
    elif row['goal'] == 2:  # muscle gain
        calories *= 1.15
    
    return calories

df['daily_calories'] = df.apply(calculate_calories, axis=1)

# Prepare features and target
X = df[['age', 'weight', 'height', 'gender', 'activity_level', 'goal']]
y = df['daily_calories']

# Split data
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train Random Forest model
print("Training Random Forest Regressor...")
model = RandomForestRegressor(
    n_estimators=100,
    max_depth=15,
    min_samples_split=5,
    min_samples_leaf=2,
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)

# Evaluate model
y_pred = model.predict(X_test)
mse = mean_squared_error(y_test, y_pred)
rmse = np.sqrt(mse)
mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)

print("\n" + "="*60)
print("MODEL EVALUATION RESULTS")
print("="*60)
print(f"R² Score:                {r2:.4f}")
print(f"Mean Absolute Error:     {mae:.2f} kcal")
print(f"Root Mean Squared Error: {rmse:.2f} kcal")
print(f"Training Samples:        {len(X_train)}")
print(f"Test Samples:            {len(X_test)}")
print("="*60)

# Feature importance
feature_importance = pd.DataFrame({
    'feature': X.columns,
    'importance': model.feature_importances_
}).sort_values('importance', ascending=False)

print("\nFEATURE IMPORTANCE:")
print(feature_importance.to_string(index=False))

# Save model
model_filename = 'calorie_predictor.pkl'
with open(model_filename, 'wb') as f:
    pickle.dump(model, f)

print(f"\n✓ Model saved as: {model_filename}")

# Save feature names for reference
feature_info = {
    'features': list(X.columns),
    'metrics': {
        'r2_score': float(r2),
        'mae': float(mae),
        'rmse': float(rmse)
    }
}

with open('model_info.pkl', 'wb') as f:
    pickle.dump(feature_info, f)

print("✓ Model info saved as: model_info.pkl")
print("\nModel is ready for deployment!")
