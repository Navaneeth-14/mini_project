import os
import json
import time
import google.generativeai as genai
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

class GeminiService:
    def __init__(self):
        api_key = os.getenv('GEMINI_API_KEY', '')
        if not api_key:
            print("WARNING: GEMINI_API_KEY not set. Using placeholder.")
        else:
            print(f"✓ GEMINI_API_KEY loaded: {api_key[:10]}...")
        genai.configure(api_key=api_key)
        # Using gemini-2.5-flash - fast, efficient, supports text and images
        self.model = genai.GenerativeModel('gemini-2.5-flash')
        self.cache = {}
    
    def _retry_with_backoff(self, func, *args, max_retries=3):
        for attempt in range(max_retries):
            try:
                result = func(*args)
                print(f"✓ API call successful on attempt {attempt + 1}")
                return result
            except Exception as e:
                print(f"✗ Attempt {attempt + 1} failed: {str(e)}")
                if attempt == max_retries - 1:
                    print(f"Failed after {max_retries} attempts: {e}")
                    return None
                wait_time = (2 ** attempt)
                print(f"Retry {attempt + 1} after {wait_time}s...")
                time.sleep(wait_time)
        return None
    
    def generate_meal_plan(self, prompt):
        cache_key = hash(prompt)
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        def _generate():
            response = self.model.generate_content(prompt)
            text = response.text.strip()
            
            # Extract JSON from response
            if '```json' in text:
                text = text.split('```json')[1].split('```')[0].strip()
            elif '```' in text:
                text = text.split('```')[1].split('```')[0].strip()
            
            return json.loads(text)
        
        result = self._retry_with_backoff(_generate)
        if result:
            self.cache[cache_key] = result
        return result
    
    def chat(self, prompt):
        def _chat():
            response = self.model.generate_content(prompt)
            return response.text.strip()
        
        return self._retry_with_backoff(_chat)
    
    def analyze_image(self, image_path, prompt):
        def _analyze():
            img = Image.open(image_path)
            # gemini-2.5-flash supports both text and images
            response = self.model.generate_content([prompt, img])
            text = response.text.strip()
            
            # Extract JSON
            if '```json' in text:
                text = text.split('```json')[1].split('```')[0].strip()
            elif '```' in text:
                text = text.split('```')[1].split('```')[0].strip()
            
            return json.loads(text)
        
        return self._retry_with_backoff(_analyze)
