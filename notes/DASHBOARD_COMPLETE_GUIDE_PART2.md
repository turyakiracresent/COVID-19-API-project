# Complete Dashboard Guide - Part 2: UI Components & Views

## 🎨 Dashboard Layout

### Overall Structure
```
┌─────────────────────────────────────────────────────────┐
│  🦠 COVID-19 Hotspot Prediction System - Uganda        │
│  (Main Header - Gradient Purple)                        │
├──────────────┬──────────────────────────────────────────┤
│              │  📊 Summary Metrics (4 cards)            │
│   SIDEBAR    │  ┌────┬────┬────┬────┐                  │
│              │  │🔴 │🟡 │🟢 │📊│                  │
│  ⚙️ Controls │  │High│Med │Low │Avg│                  │
│              │  └────┴────┴────┴────┘                  │
│  📁 Upload   │                                          │
│  🎨 Theme    │  📑 Tabs                                 │
│  🔄 Refresh  │  ┌──────────────────────────────────┐   │
│  📊 Info     │  │ 🗺️ Map | 📊 Analytics | ...    │   │
│              │  ├──────────────────────────────────┤   │
│              │  │                                  │   │
│              │  │  [TAB CONTENT HERE]              │   │
│              │  │                                  │   │
│              │  │                                  │   │
│              │  └──────────────────────────────────┘   │
└──────────────┴──────────────────────────────────────────┘
```

---

## 📱 Sidebar Components

### 1. Uganda Flag
```python
st.image("https://upload.wikimedia.org/wikipedia/commons/4/4e/Flag_of_Uganda.svg", 
         width=200)
```
**Purpose:** Visual branding
**Source:** Wikipedia (public domain)

### 2. Data Upload Section
```python
st.subheader("📁 Data Source")
uploaded_file = st.file_uploader("Upload COVID Data (CSV)", type=['csv'])
```

**Features:**
- File uploader widget
- Accepts only CSV files
- Validates 24 required features
- Falls back to simulated if invalid

**Template Download:**
```python
if st.button("📥 Download Template"):
    example_data = simulate_current_data().head(3)
    csv = example_data.to_csv(index=False)
    st.download_button("💾 Save Template CSV", data=csv, ...)
```

### 3. Theme Selector
```python
theme = st.selectbox("🎨 Map Theme", ["Light", "Dark"], index=0)
map_theme = theme.lower()
```

**Options:**
- Light: OpenStreetMap (white background)
- Dark: CartoDB Dark Matter (dark background)

**Effect:** Changes map tiles and colors

### 4. Auto-Refresh Toggle
```python
auto_refresh = st.checkbox("🔄 Auto-update data", value=False)
```

**Behavior:**
- If enabled: Refreshes every 15 seconds
- Regenerates data and predictions
- Map stays in place (scroll preserved)

### 5. System Info
```python
st.metric("Accuracy", f"{metadata.get('accuracy', 0):.1%}")
st.metric("Districts", len(districts))

if pytorch_available:
    st.success("🤖 Ensemble Mode")
    st.caption("Using RF + PyTorch")
```

**Displays:**
- Model accuracy (95.04%)
- Number of districts (136)
- Model mode (Ensemble or Single)

### 6. Refresh Button
```python
if st.button("🔄 Refresh Data", use_container_width=True):
    st.rerun()
```

**Action:** Regenerates all data and predictions

### 7. Timestamp
```python
st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
```

**Shows:** Current date and time

---

## 📊 Summary Metrics (Top Cards)

### Layout
```python
col1, col2, col3, col4 = st.columns(4)
```

**Creates 4 equal-width columns**

### Card 1: High Risk
```python
with col1:
    high_risk = len(predictions_df[predictions_df['risk_level'] == 'Most Likely'])
    st.metric("🔴 High Risk", high_risk, 
              delta=f"{high_risk/len(predictions_df)*100:.0f}%",
              delta_color="inverse")
```

**Shows:**
- Number of high-risk districts
- Percentage of total
- Red color (inverse = bad)

### Card 2: Medium Risk
```python
with col2:
    medium_risk = len(predictions_df[predictions_df['risk_level'] == 'Likely'])
    st.metric("🟡 Medium Risk", medium_risk,
              delta=f"{medium_risk/len(predictions_df)*100:.0f}%")
```

**Shows:**
- Number of medium-risk districts
- Percentage of total
- Yellow color

### Card 3: Low Risk
```python
with col3:
    low_risk = len(predictions_df[predictions_df['risk_level'].isin(['Moderate', 'Not Likely'])])
    st.metric("🟢 Low Risk", low_risk,
              delta=f"{low_risk/len(predictions_df)*100:.0f}%",
              delta_color="normal")
```

**Shows:**
- Number of low-risk districts
- Percentage of total
- Green color (normal = good)

### Card 4: Average Probability
```python
with col4:
    avg_prob = predictions_df['probability'].mean()
    st.metric("📊 Avg Probability", f"{avg_prob:.1%}")
```

**Shows:**
- Average outbreak probability across all districts
- Formatted as percentage

---

## 🗺️ Tab 1: Map View

### Layout
```python
col_map, col_ranking = st.columns([2.5, 1])
```

**Split:** 70% map, 30% ranking

### Left Side: Interactive Map

**Map Creation:**
```python
from enhanced_uganda_map import create_enhanced_uganda_map
m = create_enhanced_uganda_map(
    predictions_df=predictions_df, 
    center=[1.0, 32.3],  # Uganda center
    zoom=7.2, 
    theme=map_theme
)
```

**Map Features:**
- Color-coded markers (red/orange/yellow/green)
- Popup on click showing district details
- Restricted to Uganda bounds
- Theme-aware (light/dark)
- Zoom levels: 7-12

**Display:**
```python
st_folium(m, width=None, height=700, key="uganda_map")
```

**Interaction:**
- Click marker → See district info
- Zoom in/out
- Pan (restricted to Uganda)

### Right Side: Risk Ranking

**Summary Stats:**
```python
st.metric("Total Districts", len(predictions_df))
st.metric("Avg Risk", f"{avg_prob:.1%}")
st.metric("Total Active", f"{int(predictions_df['active_cases'].sum()):,}")
```

**Top 20 List:**
```python
sorted_df = predictions_df.sort_values('probability', ascending=False).head(20)

for idx, row in sorted_df.iterrows():
    if row['risk_level'] == 'Most Likely':
        # Red gradient card
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%); 
                    color: white; padding: 10px; border-radius: 8px;">
            <div>🔴 {row['district']}</div>
            <div><b>{row['probability']:.1%}</b></div>
            <div>Active: {int(row['active_cases'])} | Growth: {row['growth_rate_pct']:.1f}%</div>
        </div>
        """, unsafe_allow_html=True)
```

**Card Colors:**
- Most Likely: Red gradient
- Likely: Orange gradient
- Moderate/Not Likely: Blue gradient

**Information Shown:**
- District name
- Probability percentage
- Active cases
- Growth rate

### Bottom: Quick Stats
```python
col1, col2, col3 = st.columns(3)

with col1:
    st.metric("🔴 High Risk Districts", high_risk)
    # List first 5 districts
    
with col2:
    st.metric("🟡 Medium Risk Districts", medium_risk)
    # List first 5 districts
    
with col3:
    st.metric("🟢 Low Risk Districts", low_risk)
    st.caption(f"Average probability: {avg_prob:.1%}")
```

---

## 📊 Tab 2: Analytics

### Section 1: Risk Distribution (2 columns)

**Left: Donut Chart**
```python
risk_counts = predictions_df['risk_level'].value_counts()

# Explicit color mapping
color_map = {
    'Most Likely': '#ff4444',   # Red
    'Likely': '#ffaa00',         # Orange
    'Moderate': '#ffdd00',       # Yellow
    'Not Likely': '#44ff44'      # Green
}

fig_pie = go.Figure(data=[go.Pie(
    labels=labels,
    values=values,
    hole=0.4,  # Donut hole
    marker=dict(colors=colors),
    textinfo='label+percent+value'
)])
```

**Shows:**
- Distribution of risk levels
- Number of districts in each category
- Percentage of total
- Color-coded by risk

**Right: Probability Histogram**
```python
fig_hist = px.histogram(
    predictions_df,
    x='probability',
    nbins=20,
    title="Outbreak Probability Distribution"
)

# Add colored zones
fig_hist.add_vrect(x0=0, x1=0.2, fillcolor="green", opacity=0.1)
fig_hist.add_vrect(x0=0.2, x1=0.4, fillcolor="yellow", opacity=0.1)
fig_hist.add_vrect(x0=0.4, x1=0.7, fillcolor="orange", opacity=0.1)
fig_hist.add_vrect(x0=0.7, x1=1.0, fillcolor="red", opacity=0.1)
```

**Shows:**
- Distribution of probabilities
- Colored risk zones
- Number of districts in each range

### Section 2: Regional Analysis

**Bar Chart:**
```python
regional_stats = predictions_df.groupby('region').agg({
    'probability': 'mean',
    'active_cases': 'sum',
    'district': 'count'
})

fig_region = px.bar(
    regional_stats,
    x='region',
    y='Avg Probability',
    color='Avg Probability',
    color_continuous_scale='RdYlGn'  # Red to Green
)
```

**Shows:**
- Average probability per region
- Color gradient (red=high, green=low)
- Regions: Central, East, West, North

### Section 3: All Districts Bar Chart

**Main Feature:**
```python
district_sorted = predictions_df.sort_values('district', ascending=True)

colors = district_sorted['risk_level'].map({
    'Most Likely': '#ff4444',
    'Likely': '#ffaa00',
    'Moderate': '#ffdd00',
    'Not Likely': '#44ff44'
})

fig_districts = go.Figure(data=[go.Bar(
    x=district_sorted['district'],
    y=district_sorted['probability'] * 100,
    marker=dict(color=colors),
    text=[f"{p:.1f}%" for p in district_sorted['probability'] * 100],
    textposition='outside'
)])
```

**Shows:**
- All 136 districts alphabetically
- Probability as bar height
- Color-coded by risk level
- Percentage labels on top

### Section 4: Key Risk Indicators (3 columns)

**Column 1: Most Active Cases**
```python
top_cases = predictions_df.nlargest(5, 'active_cases')
for idx, row in top_cases.iterrows():
    st.write(f"• {row['district']}: {int(row['active_cases'])}")
```

**Column 2: Highest Growth Rate**
```python
top_growth = predictions_df.nlargest(5, 'growth_rate_pct')
for idx, row in top_growth.iterrows():
    st.write(f"• {row['district']}: {row['growth_rate_pct']:.1f}%")
```

**Column 3: Highest Positivity**
```python
top_positivity = predictions_df.nlargest(5, 'positivity_rate_pct')
for idx, row in top_positivity.iterrows():
    st.write(f"• {row['district']}: {row['positivity_rate_pct']:.1f}%")
```

### Section 5: Model Comparison (if ensemble)

**Left: Scatter Plot**
```python
fig_compare = go.Figure()
fig_compare.add_trace(go.Scatter(
    x=predictions_df['rf_probability'],
    y=predictions_df['pytorch_probability'],
    mode='markers',
    marker=dict(
        color=predictions_df['probability'],
        colorscale='RdYlGn_r'
    ),
    text=predictions_df['district']
))

# Add diagonal line (perfect agreement)
fig_compare.add_trace(go.Scatter(
    x=[0, 1], y=[0, 1],
    mode='lines',
    line=dict(color='gray', dash='dash')
))
```

**Shows:**
- RF probability vs PyTorch probability
- Each point = one district
- Diagonal = perfect agreement
- Color = ensemble probability

**Right: Agreement Statistics**
```python
agreement = (predictions_df['rf_probability'] - 
             predictions_df['pytorch_probability']).abs()

st.metric("Average Difference", f"{agreement.mean():.1%}")
st.metric("Max Difference", f"{agreement.max():.1%}")
st.metric("Models Agree (±5%)", f"{(agreement < 0.05).sum()} districts")

# Show largest disagreements
disagreements = predictions_df.nlargest(5, agreement.values)
```

**Shows:**
- How much models agree/disagree
- Districts where models differ most
- Confidence indicator

---

## 📋 Tab 3: District Details

### Search Functionality

**Search Box:**
```python
search_term = st.text_input("🔍 Search districts", 
                            placeholder="Type to filter...")
```

**Live Filtering:**
```python
sorted_df = predictions_df.sort_values('district', ascending=True)

if search_term:
    sorted_df = sorted_df[sorted_df['district'].str.contains(
        search_term, case=False, na=False
    )]
```

**Behavior:**
- Type "Ka" → Shows Kampala, Kasese, Kabarole, etc.
- Case-insensitive
- Real-time filtering
- Shows match count

### District List

**Expandable Cards:**
```python
for idx, row in sorted_df.iterrows():
    icon = "🔴" if row['risk_level'] == 'Most Likely' else \
           "🟡" if row['risk_level'] == 'Likely' else "🟢"
    
    with st.expander(f"{icon} {row['district']} - {row['probability']:.1%}", 
                     expanded=False):
        # District details inside
```

**Card Header:**
- Icon (🔴/🟡/🟢)
- District name
- Probability
- Risk level

**Card Content (3 columns):**

**Column 1:**
- Outbreak Probability
- Model breakdown (RF | PT)
- Active Cases
- Population

**Column 2:**
- 7-Day Average
- Growth Rate
- Positivity Rate

**Column 3:**
- Temperature
- Mobility Index
- Testing Rate

**Recommendations:**
```python
if row['risk_level'] == 'Most Likely':
    st.error("⚠️ URGENT ACTION REQUIRED")
    st.write("• Activate emergency response team")
    st.write("• Increase testing capacity immediately")
elif row['risk_level'] == 'Likely':
    st.warning("⚠️ Enhanced Surveillance Needed")
    st.write("• Increase monitoring frequency")
    st.write("• Mobilize additional healthcare workers")
```

---

## ⚠️ Tab 4: Alerts

### Summary Metrics (3 columns)
```python
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("🔴 Critical Alerts", high_risk)
with col2:
    st.metric("🟡 Warning Alerts", medium_risk)
with col3:
    st.metric("📊 Total Active Cases", f"{int(total_active):,}")
```

### High Risk Alerts

**Filter:**
```python
high_risk_districts = predictions_df[
    predictions_df['risk_level'] == 'Most Likely'
].sort_values('probability', ascending=False)
```

**Display:**
```python
if len(high_risk_districts) > 0:
    st.error(f"🚨 {len(high_risk_districts)} HIGH RISK ALERT(S)")
    
    for idx, row in high_risk_districts.iterrows():
        with st.expander(f"🔴 {row['district']} - {row['probability']:.1%}", 
                         expanded=True):
            # Show metrics
            # Show recommended actions
```

**Recommended Actions:**
- Activate emergency response team
- Increase testing capacity
- Prepare isolation facilities
- Enhance public health communication

### Medium Risk Alerts

**Similar structure, but:**
- Orange color
- Expanded=False (collapsed by default)
- Different recommendations

### Low Risk Summary
```python
st.info(f"ℹ️ {low_risk} districts are at low risk and require routine monitoring only")
```

---

Continued in Part 3...
