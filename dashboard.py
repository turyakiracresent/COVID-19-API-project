"""
COVID-19 Hotspot Prediction Dashboard
Interactive UI with Uganda map, real-time predictions, and analytics
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from streamlit_folium import st_folium
import pickle
import json
from datetime import datetime, timedelta
import time
from uganda_districts_complete import get_all_districts
from uganda_border import get_uganda_border
from weather_api import WeatherAPI
from mobility_api import MobilityAPI
from covid_data_api import CovidDataAPI, get_healthcare_facilities

# Page config
st.set_page_config(
    page_title="COVID-19 Hotspot Monitor - Uganda",
    page_icon="🦠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enhanced CSS with scroll preservation
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    
    * {
        font-family: 'Inter', sans-serif;
    }
    
    .main-header {
        font-size: 3rem;
        font-weight: 700;
        text-align: center;
        padding: 2rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border-radius: 15px;
        margin-bottom: 2rem;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        animation: fadeIn 0.5s;
    }
    
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(-20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        transition: transform 0.3s, box-shadow 0.3s;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 20px rgba(0,0,0,0.15);
    }
    
    .alert-critical {
        background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
        box-shadow: 0 4px 12px rgba(255,0,0,0.3);
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.8; }
    }
    
    .alert-warning {
        background: linear-gradient(135deg, #ffd93d 0%, #ffb347 100%);
        color: #333;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
        box-shadow: 0 4px 12px rgba(255,165,0,0.3);
    }
    
    .alert-safe {
        background: linear-gradient(135deg, #6dd5ed 0%, #2193b0 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
        box-shadow: 0 4px 12px rgba(0,128,0,0.3);
    }
    
    .stProgress > div > div > div > div {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    }
</style>
""", unsafe_allow_html=True)

# Add scroll preservation component
components_html = """
<script>
    const scrollKey = 'dashboard_scroll_position';
    
    // Save scroll position
    function saveScroll() {
        sessionStorage.setItem(scrollKey, window.pageYOffset.toString());
    }
    
    // Restore scroll position
    function restoreScroll() {
        const savedPos = sessionStorage.getItem(scrollKey);
        if (savedPos !== null) {
            setTimeout(() => {
                window.scrollTo(0, parseInt(savedPos));
            }, 100);
        }
    }
    
    // Save on scroll
    let scrollTimer;
    window.addEventListener('scroll', () => {
        clearTimeout(scrollTimer);
        scrollTimer = setTimeout(saveScroll, 100);
    });
    
    // Restore on load
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', restoreScroll);
    } else {
        restoreScroll();
    }
    
    // Also try after a short delay for Streamlit reruns
    setTimeout(restoreScroll, 200);
    setTimeout(restoreScroll, 500);
</script>
"""

st.components.v1.html(components_html, height=0)

# Load models
@st.cache_resource(ttl=None, show_spinner=False)
def load_models():
    """Load both trained models (Random Forest + PyTorch) for ensemble predictions"""
    try:
        # Load Random Forest
        with open('covid_model.pkl', 'rb') as f:
            rf_model = pickle.load(f)
        with open('covid_scaler.pkl', 'rb') as f:
            scaler = pickle.load(f)
        with open('model_metadata.json', 'r') as f:
            metadata = json.load(f)
        
        # Try to load PyTorch model
        try:
            import torch
            import torch.nn as nn
            
            # Define PyTorch model architecture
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
            
            # Load PyTorch model
            pytorch_model = CovidNN()
            pytorch_model.load_state_dict(torch.load('covid_pytorch_model.pth', map_location='cpu'))
            pytorch_model.eval()
            
            # Load PyTorch scaler
            with open('covid_pytorch_scaler.pkl', 'rb') as f:
                pytorch_scaler = pickle.load(f)
            
            return rf_model, scaler, pytorch_model, pytorch_scaler, metadata, True
        except:
            # PyTorch not available, use Random Forest only
            return rf_model, scaler, None, None, metadata, False
        
    except FileNotFoundError as e:
        st.error(f"⚠️ Model files not found: {e}")
        st.info("Please train models first: python train_complete_models.py")
        return None, None, None, None, None, False
    except Exception as e:
        st.error(f"⚠️ Error loading models: {e}")
        return None, None, None, None, None, False

rf_model, scaler, pytorch_model, pytorch_scaler, metadata, pytorch_available = load_models()

if rf_model is None:
    st.error("❌ Models not loaded. Please train the models first.")
    st.code("python train_complete_models.py", language="bash")
    st.stop()

# Load district data
@st.cache_data
def load_district_data():
    return get_all_districts()

districts = load_district_data()

# Initialize Weather API
@st.cache_resource
def get_weather_api():
    """Initialize Weather API (cached)"""
    return WeatherAPI()

weather_api = get_weather_api()

# Initialize Mobility API
@st.cache_resource
def get_mobility_api():
    """Initialize Mobility API (cached)"""
    return MobilityAPI()

mobility_api = get_mobility_api()

# Initialize COVID Data API
@st.cache_resource
def get_covid_api():
    """Initialize COVID Data API (cached)"""
    return CovidDataAPI()

covid_api = get_covid_api()

# Fetch real-time weather (cached for 1 hour)
@st.cache_data(ttl=3600)
def get_realtime_weather():
    """Fetch real weather for all districts (cached for 1 hour)"""
    return weather_api.get_weather_for_districts(districts)

# Fetch real-time mobility (cached for 6 hours)
@st.cache_data(ttl=21600)
def get_realtime_mobility():
    """Fetch real mobility for all districts (cached for 6 hours)"""
    return mobility_api.get_mobility_for_districts(districts)

# Fetch real-time COVID data (cached for 12 hours)
@st.cache_data(ttl=43200)
def get_realtime_covid():
    """Fetch real COVID data for all districts (cached for 12 hours)"""
    return covid_api.get_covid_data_for_districts(districts)

def engineer_features(df):
    """No longer needed - complete features already in data"""
    return df

def simulate_current_data():
    """Generate real-time data for all districts with REAL WEATHER, MOBILITY, and COVID DATA"""
    
    # Get real weather for all districts (cached for 1 hour)
    weather_data = get_realtime_weather()
    
    # Get real mobility for all districts (cached for 6 hours)
    mobility_data = get_realtime_mobility()
    
    # Get real COVID data for all districts (cached for 12 hours)
    covid_data = get_realtime_covid()
    
    data = []
    for district, info in districts.items():
        # Get REAL weather for this district
        weather = weather_data.get(district, {
            'temperature': 24.0,
            'humidity': 0.70,
            'rainfall': 0.0
        })
        
        # Get REAL mobility for this district
        mobility = mobility_data.get(district, {'mobility_index': 60.0})
        
        # Get REAL COVID data for this district
        covid = covid_data.get(district, {
            'new_cases_today': 0,
            'cumulative_cases': 0,
            'active_cases': 0,
            'cumulative_deaths': 0,
            'new_deaths_today': 0,
            'tests_conducted': 0,
            'testing_rate': 60.0,
            'positivity_rate_pct': 5.0,
            'cases_per_100k': 100.0,
            'cases_7day_avg': 0.0,
            'cases_14day_avg': 0.0,
            'growth_rate_pct': 0.0
        })
        
        data.append({
            'district': district,
            'latitude': info['lat'],
            'longitude': info['lon'],
            'population': info['pop'],
            'population_density': info['pop'] / 100 + np.random.randint(-50, 50),
            'border_proximity': 2 if district in ['Arua', 'Mbale', 'Kasese', 'Koboko', 'Tororo', 'Busia'] else 0,
            'international_airport': 1 if district in ['Kampala', 'Entebbe', 'Wakiso'] else 0,
            'urban_level': 3 if district == 'Kampala' else 2 if district in ['Wakiso', 'Gulu', 'Mbarara', 'Jinja'] else 1 if info['pop'] > 300000 else 0,
            'healthcare_facilities_per_100k': get_healthcare_facilities(district),  # REAL from UBOS
            'temperature': weather['temperature'],              # REAL from Open-Meteo API
            'humidity': weather['humidity'],                    # REAL from Open-Meteo API
            'rainfall': weather['rainfall'],                    # REAL from Open-Meteo API
            'mobility_index': mobility['mobility_index'],       # REAL from Meta / Estimated
            'testing_rate': covid['testing_rate'],              # REAL from disease.sh API
            'new_cases_today': covid['new_cases_today'],        # REAL from disease.sh API
            'cumulative_cases': covid['cumulative_cases'],      # REAL from disease.sh API
            'active_cases': covid['active_cases'],              # REAL from disease.sh API
            'cumulative_deaths': covid['cumulative_deaths'],    # REAL from disease.sh API
            'new_deaths_today': covid['new_deaths_today'],      # REAL from disease.sh API
            'tests_conducted': covid['tests_conducted'],        # REAL from disease.sh API
            'cases_7day_avg': covid['cases_7day_avg'],          # REAL from disease.sh API
            'cases_14day_avg': covid['cases_14day_avg'],        # REAL from disease.sh API
            'growth_rate_pct': covid['growth_rate_pct'],        # REAL from disease.sh API
            'positivity_rate_pct': covid['positivity_rate_pct'],# REAL from disease.sh API
            'cases_per_100k': covid['cases_per_100k'],          # REAL from disease.sh API
            'region': info['region']
        })
    return pd.DataFrame(data)

def predict_all_districts(df):
    """Make predictions for all districts using ensemble of both models"""
    # Get features from metadata
    feature_cols = metadata.get('features', metadata.get('feature_columns', []))
    
    # Ensure all required features are present
    X = df[feature_cols]
    
    # Random Forest prediction
    X_scaled_rf = scaler.transform(X)
    rf_predictions = rf_model.predict(X_scaled_rf)
    rf_probabilities = rf_model.predict_proba(X_scaled_rf)[:, 1]
    
    # PyTorch prediction (if available)
    if pytorch_available:
        import torch
        X_scaled_pt = pytorch_scaler.transform(X)
        X_tensor = torch.FloatTensor(X_scaled_pt)
        
        with torch.no_grad():
            pytorch_probabilities = pytorch_model(X_tensor).numpy().flatten()
        
        # Ensemble: Average both models
        ensemble_probabilities = (rf_probabilities + pytorch_probabilities) / 2
        ensemble_predictions = (ensemble_probabilities > 0.5).astype(int)
        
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
    
    df['risk_level'] = df['probability'].apply(lambda p: 
        'Most Likely' if p > 0.7 else 'Likely' if p > 0.4 else 'Moderate' if p > 0.2 else 'Not Likely')
    
    return df

# Header
st.markdown('<div class="main-header">🦠 COVID-19 Hotspot Prediction System - Uganda</div>', 
            unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/4/4e/Flag_of_Uganda.svg", width=200)
    st.title("⚙️ Control Panel")
    
    # Theme selection
    theme = st.selectbox("🎨 Map Theme", ["Light", "Dark"], index=0, key="map_theme_selector")
    map_theme = theme.lower()
    
    st.markdown("---")
    st.subheader("📊 System Info")
    st.metric("Accuracy", f"{metadata.get('accuracy', 0):.1%}")
    st.metric("Districts", len(districts))
    
    # Show ensemble status
    if pytorch_available:
        st.success("🤖 Ensemble Mode")
        st.caption("Using RF + PyTorch")
    else:
        st.info("🤖 Single Model")
        st.caption("Using Random Forest")
    
    # Weather API status
    st.markdown("---")
    st.info("🌤️ Real Weather")
    st.caption("Open-Meteo API")
    st.caption("Updates hourly")
    
    # Mobility API status
    st.info("📱 Mobility Data")
    mobility_info = mobility_api.get_data_source_info()
    st.caption(mobility_info['source'])
    st.caption(f"Updates: {mobility_info['update_frequency']}")
    
    # COVID API status
    st.info("🦠 COVID Data")
    covid_info = covid_api.get_data_source_info()
    st.caption(covid_info['source'])
    st.caption(f"Updates: {covid_info['update_frequency']}")
    if 'api_updated' in covid_info:
        st.caption(f"⚠️ Data from: {covid_info['api_updated']}")
    
    st.markdown("---")
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    
    st.markdown("---")
    st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# Get current predictions
with st.spinner("🔍 Analyzing districts..."):
    current_data = simulate_current_data()
    predictions_df = predict_all_districts(current_data)

# Summary metrics
col1, col2, col3, col4 = st.columns(4)

high_risk = len(predictions_df[predictions_df['risk_level'] == 'Most Likely'])
medium_risk = len(predictions_df[predictions_df['risk_level'] == 'Likely'])
low_risk = len(predictions_df[predictions_df['risk_level'].isin(['Moderate', 'Not Likely'])])
avg_prob = predictions_df['probability'].mean()

with col1:
    st.metric("🔴 High Risk", high_risk, 
              delta=f"{high_risk/len(predictions_df)*100:.0f}%",
              delta_color="inverse")

with col2:
    st.metric("🟡 Medium Risk", medium_risk,
              delta=f"{medium_risk/len(predictions_df)*100:.0f}%")

with col3:
    st.metric("🟢 Low Risk", low_risk,
              delta=f"{low_risk/len(predictions_df)*100:.0f}%",
              delta_color="normal")

with col4:
    st.metric("📊 Avg Probability", f"{avg_prob:.1%}")

st.markdown("---")

# Main content tabs
tab1, tab2, tab3, tab4 = st.tabs(["🗺️ Map View", "📊 Analytics", "📋 District Details", "⚠️ Alerts"])

with tab1:
    st.subheader("🗺️ Uganda COVID-19 Hotspot Map")
    
    # Split screen: Map on left, risk ranking on right
    col_map, col_ranking = st.columns([2.5, 1])
    
    with col_map:
        # Use enhanced map with theme support
        from enhanced_uganda_map import create_enhanced_uganda_map
        m = create_enhanced_uganda_map(predictions_df=predictions_df, center=[1.0, 32.3], zoom=7.2, theme=map_theme)
        
        st_folium(m, width=None, height=700, key="uganda_map", returned_objects=[])
    
    with col_ranking:
        st.markdown("### 🎯 Risk Ranking")
        
        # Summary stats at top
        st.metric("Total Districts", len(predictions_df))
        st.metric("Avg Risk", f"{avg_prob:.1%}")
        st.metric("Total Active", f"{int(predictions_df['active_cases'].sum()):,}")
        
        st.markdown("---")
        st.caption("Top 20 Highest Risk")
        
        # Show top 20 districts sorted by probability
        sorted_df = predictions_df.sort_values('probability', ascending=False).head(20)
        
        for idx, row in sorted_df.iterrows():
            if row['risk_level'] == 'Most Likely':
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%); 
                            color: white; padding: 10px; border-radius: 8px; margin: 5px 0;
                            box-shadow: 0 2px 4px rgba(0,0,0,0.2);">
                    <div style="font-weight: bold; font-size: 1.1rem;">🔴 {row['district']}</div>
                    <div style="font-size: 1.3rem; margin: 3px 0;"><b>{row['probability']:.1%}</b></div>
                    <div style="font-size: 0.85rem; opacity: 0.9;">Active: {int(row['active_cases'])} | Growth: {row['growth_rate_pct']:.1f}%</div>
                </div>
                """, unsafe_allow_html=True)
            elif row['risk_level'] == 'Likely':
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #ffd93d 0%, #ffb347 100%); 
                            color: #333; padding: 10px; border-radius: 8px; margin: 5px 0;
                            box-shadow: 0 2px 4px rgba(0,0,0,0.2);">
                    <div style="font-weight: bold; font-size: 1rem;">🟡 {row['district']}</div>
                    <div style="font-size: 1.2rem; margin: 3px 0;"><b>{row['probability']:.1%}</b></div>
                    <div style="font-size: 0.85rem;">Active: {int(row['active_cases'])} | Growth: {row['growth_rate_pct']:.1f}%</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style="background: linear-gradient(135deg, #6dd5ed 0%, #2193b0 100%); 
                            color: white; padding: 8px; border-radius: 8px; margin: 5px 0;
                            box-shadow: 0 2px 4px rgba(0,0,0,0.2);">
                    <div style="font-weight: bold; font-size: 0.95rem;">🟢 {row['district']}</div>
                    <div style="font-size: 1.1rem; margin: 3px 0;"><b>{row['probability']:.1%}</b></div>
                    <div style="font-size: 0.8rem; opacity: 0.9;">Active: {int(row['active_cases'])} | Growth: {row['growth_rate_pct']:.1f}%</div>
                </div>
                """, unsafe_allow_html=True)
    
    # Show quick stats below map
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🔴 High Risk Districts", high_risk)
        if high_risk > 0:
            high_risk_list = predictions_df[predictions_df['risk_level'] == 'Most Likely']['district'].tolist()
            st.caption(", ".join(high_risk_list[:5]) + ("..." if len(high_risk_list) > 5 else ""))
    with col2:
        st.metric("🟡 Medium Risk Districts", medium_risk)
        if medium_risk > 0:
            med_risk_list = predictions_df[predictions_df['risk_level'] == 'Likely']['district'].tolist()
            st.caption(", ".join(med_risk_list[:5]) + ("..." if len(med_risk_list) > 5 else ""))
    with col3:
        st.metric("🟢 Low Risk Districts", low_risk)
        st.caption(f"Average probability: {avg_prob:.1%}")

with tab2:
    st.subheader("📊 Analytics Dashboard")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Risk distribution pie chart with explicit color mapping
        risk_counts = predictions_df['risk_level'].value_counts()
        
        # Define explicit color mapping for each risk level
        color_map = {
            'Most Likely': '#ff4444',    # Red - Highest risk (>70%)
            'Likely': '#ffaa00',          # Orange - High risk (40-70%)
            'Moderate': '#ffdd00',        # Yellow - Medium risk (20-40%)
            'Not Likely': '#44ff44'       # Green - Low risk (<20%)
        }
        
        # Ensure consistent order and colors
        ordered_levels = ['Most Likely', 'Likely', 'Moderate', 'Not Likely']
        labels = [level for level in ordered_levels if level in risk_counts.index]
        values = [risk_counts[level] for level in labels]
        colors = [color_map[level] for level in labels]
        
        fig_pie = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            hole=0.4,
            marker=dict(colors=colors),
            textinfo='label+percent+value',
            textposition='auto',
            hovertemplate='<b>%{label}</b><br>Districts: %{value}<br>Percentage: %{percent}<extra></extra>'
        )])
        fig_pie.update_layout(
            title="Risk Level Distribution",
            height=400,
            showlegend=True,
            legend=dict(
                orientation="v",
                yanchor="middle",
                y=0.5,
                xanchor="left",
                x=1.05
            )
        )
        st.plotly_chart(fig_pie, use_container_width=True)
        
        # Add color legend explanation
        st.caption("🔴 Most Likely: >70% | 🟡 Likely: 40-70% | 🟠 Moderate: 20-40% | 🟢 Not Likely: <20%")
    
    with col2:
        # Probability distribution with risk zones
        fig_hist = px.histogram(
            predictions_df,
            x='probability',
            nbins=20,
            title="Outbreak Probability Distribution",
            labels={'probability': 'Outbreak Probability', 'count': 'Number of Districts'}
        )
        
        # Add colored zones for risk levels
        fig_hist.add_vrect(x0=0, x1=0.2, fillcolor="green", opacity=0.1, line_width=0, annotation_text="Not Likely", annotation_position="top left")
        fig_hist.add_vrect(x0=0.2, x1=0.4, fillcolor="yellow", opacity=0.1, line_width=0, annotation_text="Moderate", annotation_position="top left")
        fig_hist.add_vrect(x0=0.4, x1=0.7, fillcolor="orange", opacity=0.1, line_width=0, annotation_text="Likely", annotation_position="top left")
        fig_hist.add_vrect(x0=0.7, x1=1.0, fillcolor="red", opacity=0.1, line_width=0, annotation_text="Most Likely", annotation_position="top left")
        
        fig_hist.update_layout(height=400)
        st.plotly_chart(fig_hist, use_container_width=True)
    
    # Regional analysis
    st.subheader("Regional Breakdown")
    regional_stats = predictions_df.groupby('region').agg({
        'probability': 'mean',
        'active_cases': 'sum',
        'district': 'count'
    }).round(3)
    regional_stats.columns = ['Avg Probability', 'Total Active Cases', 'Districts']
    
    # Color bars by probability (red = high, green = low)
    fig_region = px.bar(
        regional_stats.reset_index(),
        x='region',
        y='Avg Probability',
        title="Average Outbreak Probability by Region",
        color='Avg Probability',
        color_continuous_scale='RdYlGn',  # Red (high) to Green (low) - NOT reversed
        range_color=[0, 1]
    )
    fig_region.update_layout(
        coloraxis_colorbar=dict(
            title="Probability",
            tickformat='.0%'
        )
    )
    st.plotly_chart(fig_region, use_container_width=True)
    
    # All districts bar chart - MAIN FEATURE
    st.subheader("📊 Outbreak Probability by District")
    
    # Sort by district name for consistent display
    district_sorted = predictions_df.sort_values('district', ascending=True)
    
    # Create color based on risk level
    colors = district_sorted['risk_level'].map({
        'Most Likely': '#ff4444',
        'Likely': '#ffaa00',
        'Moderate': '#ffdd00',
        'Not Likely': '#44ff44'
    })
    
    fig_districts = go.Figure(data=[
        go.Bar(
            x=district_sorted['district'],
            y=district_sorted['probability'] * 100,  # Convert to percentage
            marker=dict(
                color=colors,
                line=dict(color='rgba(0,0,0,0.3)', width=1)
            ),
            text=[f"{p:.1f}%" for p in district_sorted['probability'] * 100],
            textposition='outside',
            hovertemplate='<b>%{x}</b><br>Probability: %{y:.1f}%<extra></extra>'
        )
    ])
    
    fig_districts.update_layout(
        title="Outbreak Probability for All Districts (Alphabetical Order)",
        xaxis_title="District",
        yaxis_title="Outbreak Probability (%)",
        height=500,
        showlegend=False,
        xaxis={'tickangle': -45},
        yaxis={'range': [0, 105]}  # Extra space for text labels
    )
    
    st.plotly_chart(fig_districts, use_container_width=True)
    
    # Top risk factors
    st.subheader("🎯 Key Risk Indicators")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        top_cases = predictions_df.nlargest(5, 'active_cases')[['district', 'active_cases']]
        st.write("**Most Active Cases**")
        for idx, row in top_cases.iterrows():
            st.write(f"• {row['district']}: {int(row['active_cases'])}")
    
    with col2:
        top_growth = predictions_df.nlargest(5, 'growth_rate_pct')[['district', 'growth_rate_pct']]
        st.write("**Highest Growth Rate**")
        for idx, row in top_growth.iterrows():
            st.write(f"• {row['district']}: {row['growth_rate_pct']:.1f}%")
    
    with col3:
        top_positivity = predictions_df.nlargest(5, 'positivity_rate_pct')[['district', 'positivity_rate_pct']]
        st.write("**Highest Positivity**")
        for idx, row in top_positivity.iterrows():
            st.write(f"• {row['district']}: {row['positivity_rate_pct']:.1f}%")
    
    # Model comparison (if ensemble is active)
    if pytorch_available:
        st.markdown("---")
        st.subheader("🤖 Model Comparison")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Scatter plot comparing both models
            fig_compare = go.Figure()
            
            fig_compare.add_trace(go.Scatter(
                x=predictions_df['rf_probability'],
                y=predictions_df['pytorch_probability'],
                mode='markers',
                marker=dict(
                    size=8,
                    color=predictions_df['probability'],
                    colorscale='RdYlGn_r',
                    showscale=True,
                    colorbar=dict(title="Ensemble<br>Probability")
                ),
                text=predictions_df['district'],
                hovertemplate='<b>%{text}</b><br>RF: %{x:.1%}<br>PyTorch: %{y:.1%}<extra></extra>'
            ))
            
            # Add diagonal line (perfect agreement)
            fig_compare.add_trace(go.Scatter(
                x=[0, 1],
                y=[0, 1],
                mode='lines',
                line=dict(color='gray', dash='dash'),
                showlegend=False,
                hoverinfo='skip'
            ))
            
            fig_compare.update_layout(
                title="Random Forest vs PyTorch Predictions",
                xaxis_title="Random Forest Probability",
                yaxis_title="PyTorch Probability",
                height=400,
                xaxis=dict(tickformat='.0%'),
                yaxis=dict(tickformat='.0%')
            )
            st.plotly_chart(fig_compare, use_container_width=True)
            st.caption("Points near diagonal = Models agree | Points far from diagonal = Models disagree")
        
        with col2:
            # Show agreement statistics
            agreement = (predictions_df['rf_probability'] - predictions_df['pytorch_probability']).abs()
            
            st.metric("Average Difference", f"{agreement.mean():.1%}")
            st.metric("Max Difference", f"{agreement.max():.1%}")
            st.metric("Models Agree (±5%)", f"{(agreement < 0.05).sum()} districts")
            
            # Show districts where models disagree most
            st.write("**Largest Disagreements:**")
            disagreements = predictions_df.nlargest(5, agreement.values)[['district', 'rf_probability', 'pytorch_probability']]
            for idx, row in disagreements.iterrows():
                diff = abs(row['rf_probability'] - row['pytorch_probability'])
                st.write(f"• {row['district']}: RF {row['rf_probability']:.1%} vs PT {row['pytorch_probability']:.1%} (Δ{diff:.1%})")
            
            st.caption("Ensemble averages both predictions for more robust results")

with tab3:
    st.subheader("📋 District-by-District Details")
    
    # Search box with live filtering
    col1, col2 = st.columns([3, 1])
    with col1:
        search_term = st.text_input("🔍 Search districts", 
                                    placeholder="Type to filter (e.g., 'Ka' shows Kampala, Kasese)...",
                                    key="district_search_main")
    with col2:
        st.metric("📍 Total", len(predictions_df))
    
    # Sort alphabetically (constant positions)
    sorted_df = predictions_df.sort_values('district', ascending=True)
    
    # Filter by search term - show matching districts as you type
    if search_term:
        sorted_df = sorted_df[sorted_df['district'].str.contains(search_term, case=False, na=False)]
        if len(sorted_df) == 0:
            st.warning(f"❌ No districts match '{search_term}'")
        else:
            st.success(f"✅ Showing {len(sorted_df)} district(s) matching '{search_term}'")
    else:
        st.caption(f"📍 Showing all {len(sorted_df)} districts in alphabetical order")
    
    # Compact spacing CSS
    st.markdown("""
    <style>
        .streamlit-expanderHeader {
            font-size: 1rem;
            padding: 0.5rem 1rem !important;
        }
        div[data-testid="stExpander"] {
            margin-bottom: 0.3rem !important;
            border: 1px solid #e0e0e0;
            border-radius: 5px;
        }
        div[data-testid="stExpander"] > div {
            padding: 0.5rem !important;
        }
    </style>
    """, unsafe_allow_html=True)
    
    for idx, row in sorted_df.iterrows():
        district_name = row['district']
        
        # Icon based on risk
        if row['risk_level'] == 'Most Likely':
            icon = "🔴"
        elif row['risk_level'] == 'Likely':
            icon = "🟡"
        else:
            icon = "🟢"
        
        # Use expander with unique key to maintain state
        with st.expander(f"{icon} {row['district']} - {row['probability']:.1%} ({row['risk_level']})", 
                        expanded=False, 
                        key=f"exp_{district_name}_{row['probability']:.4f}"):
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Outbreak Probability", f"{row['probability']:.1%}")
                if pytorch_available:
                    st.caption(f"RF: {row['rf_probability']:.1%} | PT: {row['pytorch_probability']:.1%}")
                st.metric("Active Cases", int(row['active_cases']))
                st.metric("Population", f"{row['population']:,}")
            
            with col2:
                st.metric("7-Day Average", f"{row['cases_7day_avg']:.1f}")
                st.metric("Growth Rate", f"{row['growth_rate_pct']:.1f}%")
                st.metric("Positivity Rate", f"{row['positivity_rate_pct']:.1f}%")
            
            with col3:
                st.metric("Temperature", f"{row['temperature']:.1f}°C")
                st.metric("Mobility Index", f"{row['mobility_index']:.0f}")
                st.metric("Testing Rate", f"{row['testing_rate']:.0f}%")
            
            # Recommendations
            if row['risk_level'] == 'Most Likely':
                st.error("⚠️ **URGENT ACTION REQUIRED**")
                st.write("• Activate emergency response team")
                st.write("• Increase testing capacity immediately")
            elif row['risk_level'] == 'Likely':
                st.warning("⚠️ **Enhanced Surveillance Needed**")
                st.write("• Increase monitoring frequency")
                st.write("• Mobilize additional healthcare workers")

with tab4:
    st.subheader("⚠️ Active Alerts")
    
    # Summary at top
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🔴 Critical Alerts", high_risk)
    with col2:
        st.metric("🟡 Warning Alerts", medium_risk)
    with col3:
        st.metric("📊 Total Active Cases", f"{int(predictions_df['active_cases'].sum()):,}")
    
    st.markdown("---")
    
    high_risk_districts = predictions_df[predictions_df['risk_level'] == 'Most Likely'].sort_values('probability', ascending=False)
    
    if len(high_risk_districts) > 0:
        st.error(f"🚨 {len(high_risk_districts)} HIGH RISK ALERT(S)")
        
        for idx, row in high_risk_districts.iterrows():
            with st.expander(f"🔴 {row['district']} - {row['probability']:.1%}", expanded=True):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Outbreak Probability", f"{row['probability']:.1%}")
                    st.metric("Active Cases", int(row['active_cases']))
                with col2:
                    st.metric("7-Day Average", f"{row['cases_7day_avg']:.1f}")
                    st.metric("Growth Rate", f"{row['growth_rate_pct']:.1f}%")
                with col3:
                    st.metric("Positivity Rate", f"{row['positivity_rate_pct']:.1f}%")
                    st.metric("Population", f"{row['population']:,}")
                
                st.markdown("**🚨 Recommended Actions:**")
                st.write("• Activate emergency response team immediately")
                st.write("• Increase testing capacity and contact tracing")
                st.write("• Prepare isolation facilities and medical supplies")
                st.write("• Enhance public health communication")
    else:
        st.success("✅ No high-risk alerts at this time")
    
    st.markdown("---")
    
    # Medium risk
    medium_risk_districts = predictions_df[predictions_df['risk_level'] == 'Likely'].sort_values('probability', ascending=False)
    if len(medium_risk_districts) > 0:
        st.warning(f"⚠️ {len(medium_risk_districts)} MEDIUM RISK ALERT(S)")
        for idx, row in medium_risk_districts.iterrows():
            with st.expander(f"🟡 {row['district']} - {row['probability']:.1%}", expanded=False):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Outbreak Probability", f"{row['probability']:.1%}")
                    st.metric("Active Cases", int(row['active_cases']))
                with col2:
                    st.metric("7-Day Average", f"{row['cases_7day_avg']:.1f}")
                    st.metric("Growth Rate", f"{row['growth_rate_pct']:.1f}%")
                with col3:
                    st.metric("Positivity Rate", f"{row['positivity_rate_pct']:.1f}%")
                    st.metric("Population", f"{row['population']:,}")
                
                st.markdown("**⚠️ Recommended Actions:**")
                st.write("• Increase monitoring frequency")
                st.write("• Mobilize additional healthcare workers")
                st.write("• Prepare contingency plans")
    
    # Low risk summary
    st.markdown("---")
    st.info(f"ℹ️ {low_risk} districts are at low risk and require routine monitoring only")


