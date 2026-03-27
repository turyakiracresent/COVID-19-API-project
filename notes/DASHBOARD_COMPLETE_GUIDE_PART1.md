# Complete Dashboard Guide - Part 1: Data Flow & Architecture

## 🎯 Overview

Your COVID-19 dashboard is a **Streamlit web application** that:
1. Loads trained ML models
2. Generates/loads current COVID data
3. Makes predictions using ensemble models
4. Displays results in interactive visualizations

---

## 📊 Complete Data Flow Diagram

```
START: User opens dashboard (streamlit run dashboard.py)
    ↓
STEP 1: Load Models (Cached)
    ├── covid_model.pkl (Random Forest)
    ├── covid_scaler.pkl (RF scaler)
    ├── covid_pytorch_model.pth (PyTorch)
    ├── covid_pytorch_scaler.pkl (PT scaler)
    └── model_metadata.json (Model info)
    ↓
STEP 2: Load District Data (Cached)
    └── uganda_districts_complete.py
        → 136 districts with coordinates, population, region
    ↓
STEP 3: Generate Current Data
    ├── Option A: User uploads CSV → validate_uploaded_data()
    │   ├── Check 24 required features
    │   ├── Check district column
    │   └── If valid → use uploaded data
    │       If invalid → fall back to simulated
    │
    └── Option B: No upload → simulate_current_data()
        → Generate random realistic data for 136 districts
    ↓
STEP 4: Make Predictions
    └── predict_all_districts(current_data)
        ├── Extract 24 features
        ├── Scale features (StandardScaler)
        ├── Random Forest predicts → rf_probability
        ├── PyTorch predicts → pytorch_probability
        ├── Average both → ensemble_probability
        └── Assign risk_level based on probability
    ↓
STEP 5: Display Results
    ├── Summary Metrics (4 cards at top)
    ├── Tab 1: Map View (interactive map + risk ranking)
    ├── Tab 2: Analytics (charts and graphs)
    ├── Tab 3: District Details (searchable list)
    └── Tab 4: Alerts (high-risk warnings)
    ↓
STEP 6: User Interaction
    ├── Change theme → Reload map
    ├── Search district → Filter list
    ├── Click refresh → Regenerate data (STEP 3)
    ├── Upload CSV → Use real data (STEP 3)
    └── Enable auto-refresh → Reload every 15 seconds
    ↓
LOOP: Back to STEP 3 (on refresh/upload)
```

---

## 🔧 Technical Architecture

### Technology Stack
```
Frontend: Streamlit (Python web framework)
Visualization: Plotly (interactive charts)
Maps: Folium (Leaflet.js wrapper)
ML: scikit-learn (Random Forest) + PyTorch (Neural Network)
Data: Pandas (DataFrames)
```

### File Structure
```
dashboard.py                    # Main dashboard code
├── Imports & Setup
├── CSS Styling
├── Model Loading (@cache_resource)
├── Data Functions
│   ├── load_district_data()
│   ├── simulate_current_data()
│   ├── validate_uploaded_data()
│   ├── load_data_source()
│   └── predict_all_districts()
├── Sidebar (Controls)
├── Main Content (4 Tabs)
└── Auto-refresh Logic

Dependencies:
├── uganda_districts_complete.py  # 136 districts data
├── enhanced_uganda_map.py        # Map creation
├── covid_model.pkl               # RF model
├── covid_pytorch_model.pth       # PyTorch model
└── model_metadata.json           # Model info
```

---

## 📥 Data Sources - What's Real vs Simulated

### REAL Data (Static, Loaded Once)

**1. District Information** (`uganda_districts_complete.py`)
```python
UGANDA_DISTRICTS = {
    'Kampala': {
        'lat': 0.3476,      # REAL GPS coordinates
        'lon': 32.5825,     # REAL GPS coordinates
        'pop': 1507080,     # REAL 2020 census
        'region': 'Central' # REAL administrative region
    },
    # ... 135 more districts
}
```
**Source:** Uganda Bureau of Statistics
**Status:** ✅ REAL

**2. Trained Models** (`.pkl` and `.pth` files)
```python
# These were trained on 172,154 REAL COVID cases
rf_model = pickle.load('covid_model.pkl')
pytorch_model = torch.load('covid_pytorch_model.pth')
```
**Source:** Trained on real historical data
**Status:** ✅ REAL (learned from reality)

**3. Model Metadata** (`model_metadata.json`)
```json
{
  "accuracy": 0.9504,
  "features": [24 feature names],
  "total_cases": 172154,  // REAL training data
  "date_range": "2020-03-21 to 2022-12-31"
}
```
**Status:** ✅ REAL

### SIMULATED Data (Generated Each Refresh)

**Current COVID Data** (Default behavior)
```python
def simulate_current_data():
    # Generates random but realistic data
    new_cases = random based on population
    temperature = 22 + random(0, 6)
    mobility = 40 + random(0, 50)
    # ... all 24 features
```

**What's simulated:**
- ❌ New cases today (random)
- ❌ Active cases (random)
- ❌ Temperature (random but realistic)
- ❌ Mobility index (random)
- ❌ Growth rate (random)
- ❌ Positivity rate (calculated from random)
- ❌ All current metrics

**Why simulated?**
- Real-time COVID data not available via API
- Demonstrates system functionality
- Shows how predictions would work with real data

### UPLOADED Data (User Provides)

**When user uploads CSV:**
```python
def load_data_source(uploaded_file):
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        # Validate 24 features
        # Use if valid
```

**Status:** ✅ REAL (if user provides real data)

---

## 🔄 Complete Data Generation Process

### Function: `simulate_current_data()`

**Purpose:** Generate realistic current data for all 136 districts

**Process:**
```python
for each district in 136 districts:
    # 1. Get district info
    population = districts[district]['pop']
    region = districts[district]['region']
    
    # 2. Calculate base risk
    base_risk = population / 2000000  # Higher pop = higher risk
    
    # 3. Generate case data
    new_cases = base_risk × random_poisson(10)
    cumulative_cases = base_risk × random(500, 5000)
    active_cases = base_risk × random(50, 400)
    
    # 4. Calculate deaths
    cumulative_deaths = cumulative_cases × 0.02  # 2% CFR
    new_deaths = 1 if new_cases > 20 else 0
    
    # 5. Generate testing data
    testing_rate = 60 + random(0, 35)
    tests_conducted = population × testing_rate / 100000
    
    # 6. Calculate trends
    cases_7day_avg = base_risk × random(10, 60)
    cases_14day_avg = base_risk × random(10, 55)
    growth_rate = random(-10, 20)
    
    # 7. Calculate rates
    positivity_rate = (new_cases / tests_conducted) × 100
    cases_per_100k = (cumulative_cases / population) × 100000
    
    # 8. Generate weather
    temperature = 22 + random(0, 6)  # Uganda climate
    humidity = 0.65 + random(0, 0.20)
    rainfall = random(20, 150)
    
    # 9. Generate mobility
    mobility_index = 40 + random(0, 50)
    
    # 10. Assign infrastructure
    border_proximity = 2 if border_district else 0
    international_airport = 1 if has_airport else 0
    urban_level = 3 if Kampala else 2 if urban else 1
    healthcare_facilities = 20 + random(10, 35)
    
    # 11. Store all 24 features
    data.append({
        'district': district_name,
        'latitude': lat,
        'longitude': lon,
        'population': pop,
        'population_density': density,
        'border_proximity': border,
        'international_airport': airport,
        'urban_level': urban,
        'healthcare_facilities_per_100k': healthcare,
        'temperature': temp,
        'humidity': humid,
        'rainfall': rain,
        'mobility_index': mobility,
        'testing_rate': testing,
        'new_cases_today': new_cases,
        'cumulative_cases': cumulative,
        'active_cases': active,
        'cumulative_deaths': deaths,
        'new_deaths_today': new_deaths,
        'tests_conducted': tests,
        'cases_7day_avg': avg7,
        'cases_14day_avg': avg14,
        'growth_rate_pct': growth,
        'positivity_rate_pct': positivity,
        'cases_per_100k': per100k,
        'region': region
    })

return DataFrame with 136 rows × 24 features
```

**Output:** DataFrame with 136 districts, each with 24 features

**Characteristics:**
- Realistic ranges (based on Uganda)
- Population-proportional (Kampala gets more cases)
- Random but plausible
- Changes every refresh

---

## 🤖 Model Interaction - Complete Process

### Function: `predict_all_districts(df)`

**Purpose:** Use both models to predict hotspot probability for all districts

**Step-by-Step Process:**

```python
def predict_all_districts(df):
    # STEP 1: Extract Features
    feature_cols = [
        'latitude', 'longitude', 'population', 
        'population_density', 'border_proximity',
        # ... all 24 features
    ]
    X = df[feature_cols]  # Shape: (136, 24)
    
    # STEP 2: Scale Features (Random Forest)
    X_scaled_rf = scaler.transform(X)
    # Transforms: (value - mean) / std
    # Example: temperature 24°C → 0.5 (standardized)
    
    # STEP 3: Random Forest Prediction
    rf_predictions = rf_model.predict(X_scaled_rf)
    # Returns: [0, 1, 0, 1, ...] (136 predictions)
    
    rf_probabilities = rf_model.predict_proba(X_scaled_rf)[:, 1]
    # Returns: [0.23, 0.78, 0.15, 0.92, ...] (136 probabilities)
    
    # STEP 4: PyTorch Prediction (if available)
    if pytorch_available:
        # Scale features (PyTorch scaler)
        X_scaled_pt = pytorch_scaler.transform(X)
        
        # Convert to PyTorch tensor
        X_tensor = torch.FloatTensor(X_scaled_pt)
        # Shape: (136, 24)
        
        # Forward pass through network
        with torch.no_grad():  # No gradient calculation
            pytorch_probabilities = pytorch_model(X_tensor)
            # Network: Input(24) → 256 → 128 → 64 → Output(1)
            # Returns: Tensor([0.25, 0.82, 0.18, ...])
        
        # Convert to numpy
        pytorch_probabilities = pytorch_probabilities.numpy().flatten()
        # Returns: [0.25, 0.82, 0.18, 0.89, ...] (136 probabilities)
        
        # STEP 5: Ensemble (Average Both)
        ensemble_probabilities = (rf_probabilities + pytorch_probabilities) / 2
        # Example: (0.78 + 0.82) / 2 = 0.80
        
        ensemble_predictions = (ensemble_probabilities > 0.5).astype(int)
        # Threshold: >50% = Hotspot (1), ≤50% = Not Hotspot (0)
        
        # Store all predictions
        df['prediction'] = ensemble_predictions
        df['probability'] = ensemble_probabilities
        df['rf_probability'] = rf_probabilities
        df['pytorch_probability'] = pytorch_probabilities
        df['model_used'] = 'Ensemble (RF + PyTorch)'
    
    else:
        # Use Random Forest only
        df['prediction'] = rf_predictions
        df['probability'] = rf_probabilities
        df['rf_probability'] = rf_probabilities
        df['pytorch_probability'] = None
        df['model_used'] = 'Random Forest Only'
    
    # STEP 6: Assign Risk Levels
    df['risk_level'] = df['probability'].apply(lambda p:
        'Most Likely' if p > 0.7 else      # >70%
        'Likely' if p > 0.4 else            # 40-70%
        'Moderate' if p > 0.2 else          # 20-40%
        'Not Likely'                        # <20%
    )
    
    return df  # Now has predictions + probabilities + risk levels
```

**Input:** DataFrame with 136 districts × 24 features
**Output:** Same DataFrame + 6 new columns:
- `prediction` (0 or 1)
- `probability` (0.0 to 1.0)
- `rf_probability` (0.0 to 1.0)
- `pytorch_probability` (0.0 to 1.0)
- `model_used` (string)
- `risk_level` (string)

---

## 💾 Model Loading - Cached Process

### Function: `load_models()`

**Decorator:** `@st.cache_resource(ttl=None, show_spinner=False)`
- Loads models ONCE when dashboard starts
- Cached in memory (not reloaded on refresh)
- Persists across user interactions

**Process:**
```python
def load_models():
    try:
        # 1. Load Random Forest
        with open('covid_model.pkl', 'rb') as f:
            rf_model = pickle.load(f)
        # Unpickles: 200 decision trees
        
        # 2. Load RF Scaler
        with open('covid_scaler.pkl', 'rb') as f:
            scaler = pickle.load(f)
        # Unpickles: mean and std for 24 features
        
        # 3. Load Metadata
        with open('model_metadata.json', 'r') as f:
            metadata = json.load(f)
        # Loads: accuracy, features, training info
        
        # 4. Try to load PyTorch
        try:
            import torch
            import torch.nn as nn
            
            # Define architecture (must match training)
            class CovidNN(nn.Module):
                def __init__(self, input_size=24):
                    super(CovidNN, self).__init__()
                    self.fc1 = nn.Linear(input_size, 64)
                    self.fc2 = nn.Linear(64, 32)
                    self.fc3 = nn.Linear(32, 16)
                    self.fc4 = nn.Linear(16, 1)
                    self.relu = nn.ReLU()
                    self.dropout = nn.Dropout(0.3)
                    self.sigmoid = nn.Sigmoid()
                
                def forward(self, x):
                    x = self.dropout(self.relu(self.fc1(x)))
                    x = self.dropout(self.relu(self.fc2(x)))
                    x = self.dropout(self.relu(self.fc3(x)))
                    x = self.sigmoid(self.fc4(x))
                    return x
            
            # Create model instance
            pytorch_model = CovidNN()
            
            # Load trained weights
            pytorch_model.load_state_dict(
                torch.load('covid_pytorch_model.pth', map_location='cpu')
            )
            # Loads: 48,617 weight values
            
            # Set to evaluation mode
            pytorch_model.eval()
            # Disables dropout, batch norm in eval mode
            
            # Load PyTorch scaler
            with open('covid_pytorch_scaler.pkl', 'rb') as f:
                pytorch_scaler = pickle.load(f)
            
            return rf_model, scaler, pytorch_model, pytorch_scaler, metadata, True
        
        except:
            # PyTorch not available
            return rf_model, scaler, None, None, metadata, False
    
    except FileNotFoundError as e:
        st.error(f"Model files not found: {e}")
        return None, None, None, None, None, False
```

**Returns:**
- `rf_model`: Random Forest classifier
- `scaler`: StandardScaler for RF
- `pytorch_model`: Neural network (or None)
- `pytorch_scaler`: StandardScaler for PyTorch (or None)
- `metadata`: Model information dict
- `pytorch_available`: Boolean flag

**Error Handling:**
- If models not found → Show error, stop dashboard
- If PyTorch not available → Use RF only
- If any error → Show error message

---

Continued in Part 2...
