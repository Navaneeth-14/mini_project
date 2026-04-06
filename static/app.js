// Use relative URL so it works both locally and on AWS
const API_URL = '/api';
let currentUserId = null;

// User Profile Creation
document.getElementById('userForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const userData = {
        name: document.getElementById('name').value,
        age: parseInt(document.getElementById('age').value),
        gender: document.getElementById('gender').value,
        height: parseInt(document.getElementById('height').value),
        weight: parseFloat(document.getElementById('weight').value),
        goal: document.getElementById('goal').value
    };
    
    try {
        const response = await fetch(`${API_URL}/user/create`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(userData)
        });
        
        const data = await response.json();
        currentUserId = data.user_id;
        
        displayUserDashboard(data.user);
    } catch (error) {
        alert('Error creating profile: ' + error.message);
    }
});

function displayUserDashboard(user) {
    document.getElementById('userSetup').classList.add('hidden');
    document.getElementById('dashboard').classList.remove('hidden');
    
    document.getElementById('userName').textContent = user.name;
    document.getElementById('bmr').textContent = user.bmr + ' kcal';
    document.getElementById('dailyCalories').textContent = user.daily_calories + ' kcal';
    document.getElementById('userGoal').textContent = user.goal.replace('_', ' ');
    
    document.getElementById('currentWeight').value = user.weight;
    
    loadFitnessLogs();
}

// Fitness Logging
document.getElementById('fitnessForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const logData = {
        user_id: currentUserId,
        steps: parseInt(document.getElementById('steps').value),
        sleep_hours: parseFloat(document.getElementById('sleep').value),
        weight: parseFloat(document.getElementById('currentWeight').value),
        calories_consumed: parseInt(document.getElementById('caloriesConsumed').value)
    };
    
    try {
        await fetch(`${API_URL}/fitness/log`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(logData)
        });
        
        e.target.reset();
        loadFitnessLogs();
        alert('Fitness data logged successfully!');
    } catch (error) {
        alert('Error logging data: ' + error.message);
    }
});

async function loadFitnessLogs() {
    try {
        const response = await fetch(`${API_URL}/fitness/logs/${currentUserId}`);
        const logs = await response.json();
        
        const logsDiv = document.getElementById('fitnessLogs');
        logsDiv.innerHTML = '<h4>Your Logs</h4>';
        
        logs.reverse().forEach(log => {
            logsDiv.innerHTML += `
                <div class="log-entry">
                    <strong>${log.date}</strong><br>
                    Steps: ${log.steps} | Sleep: ${log.sleep_hours}h | Weight: ${log.weight}kg | Calories: ${log.calories_consumed}
                </div>
            `;
        });
    } catch (error) {
        console.error('Error loading logs:', error);
    }
}

// Meal Plan Generation
async function generateMealPlan() {
    const dietary = document.getElementById('dietaryPref').value;
    
    try {
        const response = await fetch(`${API_URL}/meal/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: currentUserId,
                dietary_preference: dietary
            })
        });
        
        const data = await response.json();
        displayMealPlan(data.meal_plan);
    } catch (error) {
        alert('Error generating meal plan: ' + error.message);
    }
}

function displayMealPlan(plan) {
    const mealDiv = document.getElementById('mealPlan');
    mealDiv.innerHTML = '<h4>Your Meal Plan</h4>';
    
    for (const [meal, details] of Object.entries(plan)) {
        mealDiv.innerHTML += `
            <div class="meal-card">
                <h4>${meal.charAt(0).toUpperCase() + meal.slice(1)}</h4>
                <p><strong>${details.name}</strong></p>
                <p>Calories: ${details.calories} | Protein: ${details.protein}g | Carbs: ${details.carbs}g | Fat: ${details.fat}g</p>
            </div>
        `;
    }
}

// AI Coach Chat
async function sendMessage() {
    const input = document.getElementById('chatInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    const chatDiv = document.getElementById('chatMessages');
    chatDiv.innerHTML += `<div class="message user-message">${message}</div>`;
    
    input.value = '';
    
    try {
        const response = await fetch(`${API_URL}/coach/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                user_id: currentUserId,
                message: message
            })
        });
        
        const data = await response.json();
        chatDiv.innerHTML += `<div class="message coach-message">${data.response}</div>`;
        chatDiv.scrollTop = chatDiv.scrollHeight;
    } catch (error) {
        alert('Error chatting with coach: ' + error.message);
    }
}

document.getElementById('chatInput').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendMessage();
});

// Image Calorie Analysis
async function analyzeMeal() {
    const fileInput = document.getElementById('mealImage');
    const file = fileInput.files[0];
    
    if (!file) {
        alert('Please select an image');
        return;
    }
    
    const formData = new FormData();
    formData.append('image', file);
    formData.append('user_id', currentUserId);
    
    try {
        const response = await fetch(`${API_URL}/meal/estimate-calories`, {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        document.getElementById('imageResult').innerHTML = `
            <h4>Analysis Result</h4>
            <p><strong>Food:</strong> ${data.food_name}</p>
            <p><strong>Estimated Calories:</strong> ${data.estimated_calories} kcal</p>
            <p><strong>Confidence:</strong> ${data.confidence}</p>
            <p><strong>Remaining Today:</strong> ${data.remaining_calories} kcal</p>
        `;
        
        loadFitnessLogs();
    } catch (error) {
        alert('Error analyzing image: ' + error.message);
    }
}

// Fitness Tracker Sync
async function syncTracker() {
    try {
        const response = await fetch(`${API_URL}/fitness/sync-tracker`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ user_id: currentUserId })
        });
        
        const data = await response.json();
        
        if (data.data) {
            alert(`✓ Tracker Synced!\nSteps: ${data.data.steps}\nSleep: ${data.data.sleep_hours}h\nWeight: ${data.data.weight}kg`);
            loadFitnessLogs();
        }
    } catch (error) {
        alert('Error syncing tracker: ' + error.message);
    }
}

// ML Analytics
async function loadAnalytics() {
    try {
        const response = await fetch(`${API_URL}/analytics/${currentUserId}`);
        const data = await response.json();
        
        if (data.message) {
            document.getElementById('analyticsContent').innerHTML = `<p>${data.message}</p>`;
            return;
        }
        
        const analyticsDiv = document.getElementById('analyticsContent');
        analyticsDiv.innerHTML = `
            <div style="margin-top: 20px;">
                <div class="stats">
                    <div class="stat-card">
                        <h3>Total Logs</h3>
                        <p>${data.total_logs}</p>
                    </div>
                    <div class="stat-card">
                        <h3>Avg Steps</h3>
                        <p>${data.avg_steps}</p>
                    </div>
                    <div class="stat-card">
                        <h3>Avg Sleep</h3>
                        <p>${data.avg_sleep}h</p>
                    </div>
                    <div class="stat-card">
                        <h3>Weight Change</h3>
                        <p>${data.weight_change > 0 ? '+' : ''}${data.weight_change}kg</p>
                    </div>
                </div>
                
                <div style="margin-top: 20px;">
                    <div class="meal-card">
                        <h4>Sleep Quality</h4>
                        <p>${data.sleep_quality}</p>
                    </div>
                    <div class="meal-card">
                        <h4>Activity Level</h4>
                        <p>${data.activity_level}</p>
                    </div>
                    <div class="meal-card">
                        <h4>Calorie Adherence</h4>
                        <p>${data.calorie_adherence}%</p>
                    </div>
                </div>
                
                <div style="margin-top: 20px;">
                    <h4>AI-Powered Insights</h4>
                    ${data.insights.map(insight => `
                        <div class="log-entry" style="border-left-color: #11998e;">
                            💡 ${insight}
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    } catch (error) {
        alert('Error loading analytics: ' + error.message);
    }
}

// Tab Navigation
function showTab(tabName) {
    document.querySelectorAll('.tab-content').forEach(tab => tab.classList.add('hidden'));
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    
    document.getElementById(tabName + 'Tab').classList.remove('hidden');
    event.target.classList.add('active');
    
    // Auto-load analytics when tab is opened
    if (tabName === 'analytics') {
        loadAnalytics();
    }
}
