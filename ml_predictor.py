"""
ML Predictor Module - Optional enhancement for analytics
Falls back gracefully if model file doesn't exist
"""

import pickle
import os
import numpy as np

class CaloriePredictor:
    def __init__(self):
        self.model = None
        self.model_info = None
        self.load_model()
    
    def load_model(self):
        """Load the trained model if available"""
        try:
            if os.path.exists('calorie_predictor.pkl'):
                with open('calorie_predictor.pkl', 'rb') as f:
                    self.model = pickle.load(f)
                
                if os.path.exists('model_info.pkl'):
                    with open('model_info.pkl', 'rb') as f:
                        self.model_info = pickle.load(f)
                
                print("✓ ML model loaded successfully")
            else:
                print("ℹ ML model not found - using fallback calculations")
        except Exception as e:
            print(f"⚠ Could not load ML model: {e}")
            self.model = None
    
    def predict_calories(self, age, weight, height, gender, activity_level, goal):
        """
        Predict daily calorie needs using ML model
        Falls back to formula-based calculation if model unavailable
        
        Args:
            age: int (18-65)
            weight: float (kg)
            height: float (cm)
            gender: str ('male' or 'female')
            activity_level: int (1-5)
            goal: str ('weight_loss', 'maintenance', 'muscle_gain')
        
        Returns:
            int: predicted daily calories
        """
        # Convert inputs to model format
        gender_encoded = 1 if gender == 'male' else 0
        goal_map = {'weight_loss': 0, 'maintenance': 1, 'muscle_gain': 2}
        goal_encoded = goal_map.get(goal, 1)
        
        if self.model is not None:
            # Use ML model prediction
            features = np.array([[age, weight, height, gender_encoded, activity_level, goal_encoded]])
            prediction = self.model.predict(features)[0]
            return int(prediction)
        else:
            # Fallback to formula-based calculation
            return self._fallback_calculation(age, weight, height, gender, activity_level, goal)
    
    def _fallback_calculation(self, age, weight, height, gender, activity_level, goal):
        """Fallback calculation using Mifflin-St Jeor equation"""
        # Calculate BMR
        if gender == 'male':
            bmr = 10 * weight + 6.25 * height - 5 * age + 5
        else:
            bmr = 10 * weight + 6.25 * height - 5 * age - 161
        
        # Activity multiplier
        activity_multipliers = {1: 1.2, 2: 1.375, 3: 1.55, 4: 1.725, 5: 1.9}
        calories = bmr * activity_multipliers.get(activity_level, 1.55)
        
        # Goal adjustment
        if goal == 'weight_loss':
            calories *= 0.85
        elif goal == 'muscle_gain':
            calories *= 1.15
        
        return int(calories)
    
    def get_model_metrics(self):
        """Return model performance metrics if available"""
        if self.model_info:
            return self.model_info.get('metrics', {})
        return None
    
    def is_model_loaded(self):
        """Check if ML model is loaded"""
        return self.model is not None


# Example usage
if __name__ == '__main__':
    predictor = CaloriePredictor()
    
    # Test prediction
    result = predictor.predict_calories(
        age=30,
        weight=70,
        height=175,
        gender='male',
        activity_level=3,
        goal='maintenance'
    )
    
    print(f"\nPredicted daily calories: {result} kcal")
    
    if predictor.is_model_loaded():
        metrics = predictor.get_model_metrics()
        print(f"\nModel Performance:")
        print(f"  R² Score: {metrics['r2_score']:.4f}")
        print(f"  MAE: {metrics['mae']:.2f} kcal")
        print(f"  RMSE: {metrics['rmse']:.2f} kcal")
