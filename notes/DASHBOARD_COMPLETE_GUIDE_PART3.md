# Complete Dashboard Guide - Part 3: Real-Time Data Solutions & Technical Details

## 🔄 Auto-Refresh Mechanism

### How It Works
```python
if auto_refresh:
    time.sleep(15)  # Wait 15 seconds
    st.rerun()      # Reload entire dashboard
```

**Process:**
1. User enables "Auto-update data" checkbox
2. Dashboard runs normally
3. At end of script, waits 15 seconds
4. Calls `st.rerun()` to reload
5. Goes back to STEP 3 (generate new data)
6. Predictions update
7. UI refreshes
8. Repeat

**Scroll Preservation:**
```javascript
// JavaScript component saves scroll position
sessionStorage.setItem('dashboard_scroll_position', window.pageYOffset);

// On reload, restores position
window.scrollTo(0, savedPosition);
```

**Result:** Data updates but page doesn't jump to top

---

## 📡 Real-Time Data Solutions

### Current Situation
**Problem:** Dashboard uses simulated data (random generation)
**Why:** No real-time COVID API available for Uganda district-level data

### Solution 1: Manual CSV Upload ✅ IMPLEMENTED

**How it works:**
```python
# User uploads CSV file
uploaded_file = st.file_uploader("Upload COVID Data (CSV)")

# System validates
def validate_uploaded_data(df):
    required_features = metadata.get('features')  # 24 features
    missing = [f for f in required_features if f not in df.columns]
    
    if missing:
        return False, f"Missing: {', '.join(missing)}"
    if len(df) == 0:
        return False, "File is empty"
    if 'district' not in df.columns:
        return False, "Missing district column"
    
    return True, "Valid"

# If valid, use uploaded data
if valid:
    predictions_df = predict_all_districts(uploaded_df)
```

**Advantages:**
- ✅ Works now
- ✅ User controls data
- ✅ No API needed
- ✅ Flexible (any source)

**Disadvantages:**
- ❌ Manual process
- ❌ Not automatic
- ❌ Requires user action

**Use Case:** Health officials with access to real data

### Solution 2: Database Connection (Recommended)

**Architecture:**
```
Real-Time Data Flow:
    ↓
Hospital/Clinic Systems
    ↓
Central Database (PostgreSQL/MySQL)
    ↓
Dashboard connects via SQLAlchemy
    ↓
Query latest data every refresh
    ↓
Make predictions
    ↓
Display results
```

**Implementation:**
```python
import sqlalchemy as sa

# Connect to database
engine = sa.create_engine('postgresql://user:pass@host:5432/covid_db')

def load_realtime_data():
    query = """
    SELECT 
        district,
        latitude,
        longitude,
        population,
        new_cases_today,
        active_cases,
        temperature,
        mobility_index,
        -- ... all 24 features
    FROM covid_current_data
    WHERE date = CURRENT_DATE
    """
    
    df = pd.read_sql(query, engine)
    return df

# In dashboard
current_data = load_realtime_data()  # Instead of simulate_current_data()
predictions_df = predict_all_districts(current_data)
```

**Advantages:**
- ✅ Automatic updates
- ✅ Real-time data
- ✅ Centralized source
- ✅ Historical tracking

**Disadvantages:**
- ❌ Requires database setup
- ❌ Needs data pipeline
- ❌ Infrastructure cost

**Use Case:** Government health ministry with centralized system

### Solution 3: API Integration

**Architecture:**
```
Real-Time Data Flow:
    ↓
COVID Data API (REST/GraphQL)
    ↓
Dashboard makes HTTP request
    ↓
Parse JSON response
    ↓
Transform to required format
    ↓
Make predictions
    ↓
Display results
```

**Implementation:**
```python
import requests

def fetch_covid_data_from_api():
    # Example API endpoint
    url = "https://api.health.go.ug/covid/districts/current"
    headers = {"Authorization": "Bearer YOUR_API_KEY"}
    
    response = requests.get(url, headers=headers)
    data = response.json()
    
    # Transform to required format
    df = pd.DataFrame(data['districts'])
    
    # Ensure all 24 features present
    # Add missing features if needed
    
    return df

# In dashboard
current_data = fetch_covid_data_from_api()
predictions_df = predict_all_districts(current_data)
```

**Advantages:**
- ✅ Real-time updates
- ✅ Standardized format
- ✅ Easy to integrate
- ✅ Scalable

**Disadvantages:**
- ❌ Requires API availability
- ❌ API key management
- ❌ Rate limits
- ❌ Network dependency

**Use Case:** Integration with existing health information system

### Solution 4: IoT/Sensor Data

**Architecture:**
```
Real-Time Data Flow:
    ↓
Temperature Sensors
Mobility Trackers
Testing Centers
    ↓
IoT Platform (AWS IoT, Azure IoT)
    ↓
Data Lake/Stream Processing
    ↓
Dashboard queries aggregated data
    ↓
Make predictions
    ↓
Display results
```

**Implementation:**
```python
from azure.iot.hub import IoTHubRegistryManager

def get_iot_data():
    # Connect to IoT Hub
    registry_manager = IoTHubRegistryManager(connection_string)
    
    # Get latest telemetry
    devices = registry_manager.get_devices()
    
    data = []
    for device in devices:
        telemetry = device.get_latest_telemetry()
        data.append({
            'district': device.properties['district'],
            'temperature': telemetry['temperature'],
            'mobility_index': telemetry['mobility'],
            # ... other features
        })
    
    return pd.DataFrame(data)
```

**Advantages:**
- ✅ Automated collection
- ✅ Real-time sensors
- ✅ Accurate data
- ✅ Continuous monitoring

**Disadvantages:**
- ❌ Expensive infrastructure
- ❌ Complex setup
- ❌ Maintenance required
- ❌ Privacy concerns

**Use Case:** Smart city implementation with IoT infrastructure

### Solution 5: Web Scraping (Not Recommended)

**Architecture:**
```
Real-Time Data Flow:
    ↓
Government Health Website
    ↓
Web Scraper (BeautifulSoup/Scrapy)
    ↓
Parse HTML tables
    ↓
Extract data
    ↓
Transform to required format
    ↓
Make predictions
```

**Implementation:**
```python
from bs4 import BeautifulSoup
import requests

def scrape_covid_data():
    url = "https://health.go.ug/covid-dashboard"
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Find data table
    table = soup.find('table', {'id': 'district-data'})
    
    # Parse rows
    data = []
    for row in table.find_all('tr')[1:]:
        cols = row.find_all('td')
        data.append({
            'district': cols[0].text,
            'new_cases': int(cols[1].text),
            # ... other columns
        })
    
    return pd.DataFrame(data)
```

**Advantages:**
- ✅ No API needed
- ✅ Works with any website
- ✅ Free

**Disadvantages:**
- ❌ Fragile (breaks if HTML changes)
- ❌ Legal/ethical concerns
- ❌ Rate limiting
- ❌ Incomplete data

**Use Case:** Last resort when no API available

### Recommended Solution: Hybrid Approach

**Best Practice:**
```python
def load_data_source(uploaded_file=None):
    # Priority 1: User uploaded file
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        if validate_uploaded_data(df):
            return df, "Uploaded"
    
    # Priority 2: Database connection
    try:
        df = load_from_database()
        if len(df) > 0:
            return df, "Database"
    except:
        pass
    
    # Priority 3: API
    try:
        df = fetch_from_api()
        if len(df) > 0:
            return df, "API"
    except:
        pass
    
    # Fallback: Simulated data
    df = simulate_current_data()
    return df, "Simulated"
```

**Advantages:**
- ✅ Multiple data sources
- ✅ Automatic fallback
- ✅ Flexible
- ✅ Robust

---

## 🔐 Security & Privacy Considerations

### Data Privacy

**Sensitive Information:**
- Individual patient data (NOT used)
- Personal identifiers (NOT collected)
- Location tracking (Aggregated only)

**Dashboard Uses:**
- ✅ Aggregated district-level data
- ✅ No personal information
- ✅ Statistical summaries only

**GDPR/Privacy Compliance:**
```python
# Anonymize data before display
def anonymize_data(df):
    # Remove any personal identifiers
    df = df.drop(columns=['patient_id', 'name', 'address'], errors='ignore')
    
    # Aggregate small numbers
    df.loc[df['new_cases'] < 5, 'new_cases'] = '<5'
    
    return df
```

### Authentication (If Needed)

**Add User Login:**
```python
import streamlit_authenticator as stauth

# Create authenticator
authenticator = stauth.Authenticate(
    credentials,
    'covid_dashboard',
    'auth_key',
    cookie_expiry_days=30
)

# Login widget
name, authentication_status, username = authenticator.login('Login', 'main')

if authentication_status:
    # Show dashboard
    st.write(f'Welcome {name}')
    # ... dashboard code
elif authentication_status == False:
    st.error('Username/password is incorrect')
elif authentication_status == None:
    st.warning('Please enter your username and password')
```

### API Key Management

**Secure Storage:**
```python
import os
from dotenv import load_dotenv

# Load from environment variables
load_dotenv()
API_KEY = os.getenv('COVID_API_KEY')

# Use in requests
headers = {"Authorization": f"Bearer {API_KEY}"}
```

**Never:**
- ❌ Hardcode API keys in code
- ❌ Commit keys to Git
- ❌ Share keys publicly

---

## ⚡ Performance Optimization

### Current Performance

**Metrics:**
- Model loading: ~2 seconds (cached)
- Data generation: ~0.5 seconds
- Predictions: ~0.1 seconds
- UI rendering: ~1 second
- **Total:** ~3.5 seconds initial load

### Optimization Strategies

**1. Caching**
```python
@st.cache_resource  # Models (never expire)
@st.cache_data      # Data (expires on change)
```

**2. Lazy Loading**
```python
# Only load map when tab is active
if tab == "Map View":
    m = create_enhanced_uganda_map(...)
```

**3. Pagination**
```python
# Show 20 districts at a time
page = st.number_input("Page", 1, total_pages)
start = (page - 1) * 20
end = start + 20
display_df = sorted_df.iloc[start:end]
```

**4. Async Loading**
```python
import asyncio

async def load_data_async():
    # Load data in background
    pass

# Use with st.spinner
with st.spinner("Loading..."):
    data = asyncio.run(load_data_async())
```

**5. GPU Acceleration**
```python
# Use GPU for PyTorch predictions
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
model = model.to(device)
X_tensor = X_tensor.to(device)
```

---

## 🐛 Error Handling

### Model Loading Errors
```python
try:
    rf_model = pickle.load(...)
except FileNotFoundError:
    st.error("❌ Model files not found")
    st.info("Run: python train_complete_models.py")
    st.stop()
except Exception as e:
    st.error(f"❌ Error loading models: {e}")
    st.stop()
```

### Data Validation Errors
```python
try:
    df = pd.read_csv(uploaded_file)
    is_valid, message = validate_uploaded_data(df)
    
    if not is_valid:
        st.error(f"❌ Invalid data: {message}")
        st.info("📥 Using simulated data instead")
        df = simulate_current_data()
except Exception as e:
    st.error(f"❌ Error reading file: {e}")
    df = simulate_current_data()
```

### Prediction Errors
```python
try:
    predictions_df = predict_all_districts(current_data)
except KeyError as e:
    st.error(f"❌ Missing feature: {e}")
    st.info("Check that data has all 24 required features")
except Exception as e:
    st.error(f"❌ Prediction error: {e}")
```

---

## 📊 Data Flow Summary

### Complete Pipeline

```
USER ACTION: Opens dashboard
    ↓
LOAD MODELS (Cached)
├── covid_model.pkl → Random Forest
├── covid_pytorch_model.pth → PyTorch
└── model_metadata.json → Info
    ↓
LOAD DISTRICTS (Cached)
└── uganda_districts_complete.py → 136 districts
    ↓
GET CURRENT DATA
├── Option A: User uploads CSV
│   ├── Validate 24 features
│   └── Use if valid
├── Option B: Query database (if configured)
├── Option C: Call API (if configured)
└── Option D: Generate simulated data (default)
    ↓
MAKE PREDICTIONS
├── Extract 24 features
├── Scale features
├── Random Forest predicts → rf_prob
├── PyTorch predicts → pytorch_prob
├── Average → ensemble_prob
└── Assign risk_level
    ↓
DISPLAY RESULTS
├── Summary metrics (4 cards)
├── Tab 1: Map + Ranking
├── Tab 2: Analytics charts
├── Tab 3: District details
└── Tab 4: Alerts
    ↓
USER INTERACTION
├── Search districts
├── Click map markers
├── Change theme
├── Upload new data
└── Enable auto-refresh
    ↓
REFRESH (if auto-refresh enabled)
└── Loop back to GET CURRENT DATA
```

---

## 🎯 Key Takeaways

### What's Real
✅ Trained models (learned from 172K real cases)
✅ District information (real coordinates, populations)
✅ Model predictions (real algorithms)
✅ Prediction accuracy (95% on real test data)

### What's Simulated
❌ Current COVID data (random generation)
❌ Today's cases (random)
❌ Current weather (random but realistic)
❌ Current mobility (random)

### How to Get Real Data
1. **Upload CSV** (works now)
2. **Connect database** (requires setup)
3. **Integrate API** (requires API)
4. **IoT sensors** (requires infrastructure)

### Dashboard Capabilities
- ✅ Predicts outbreak probability
- ✅ Shows risk levels
- ✅ Interactive visualizations
- ✅ Real-time updates (with real data)
- ✅ Ensemble predictions (95% accurate)
- ✅ 136 districts coverage
- ✅ Theme support
- ✅ Search functionality
- ✅ Export capabilities

---

**The dashboard is a fully functional prediction system that works with both simulated and real data. Upload real data to get real predictions!**
