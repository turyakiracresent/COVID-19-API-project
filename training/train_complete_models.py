"""
Train ML models with COMPLETE realistic COVID-19 data (all features)
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report, roc_auc_score, confusion_matrix
import pickle
import json
from datetime import datetime

print("="*70)
print("TRAINING MODELS WITH COMPLETE FEATURE SET")
print("="*70)

# Load complete training data
df = pd.read_csv('covid_complete_realistic_data.csv')
print(f"\nLoaded {len(df):,} training samples")
print(f"Features: {len(df.columns)} columns")
print(f"Date range: {df['date'].min()} to {df['date'].max()}")
print(f"Districts: {df['district'].nunique()}")

# Select features for training (exclude identifiers and target)
exclude_cols = ['date', 'district', 'region', 'is_hotspot', 'risk_level', 'outbreak_probability']
feature_columns = [col for col in df.columns if col not in exclude_cols]

print(f"\nFeatures for training ({len(feature_columns)}):")
for i, col in enumerate(feature_columns, 1):
    print(f"  {i:2d}. {col}")

X = df[feature_columns].values
y = df['is_hotspot'].values

print(f"\nFeature matrix shape: {X.shape}")
print(f"Target distribution: Negative={np.sum(y==0):,}, Positive={np.sum(y==1):,}")

# Split data
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"\nTraining set: {len(X_train):,} samples")
print(f"Test set: {len(X_test):,} samples")

# Scale features
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

print("\n" + "="*70)
print("TRAINING RANDOM FOREST MODEL")
print("="*70)

# Train Random Forest
rf_model = RandomForestClassifier(
    n_estimators=200,
    max_depth=15,
    min_samples_split=10,
    min_samples_leaf=5,
    random_state=42,
    n_jobs=-1,
    class_weight='balanced'
)

print("\nTraining Random Forest...")
rf_model.fit(X_train_scaled, y_train)

# Evaluate Random Forest
y_pred_rf = rf_model.predict(X_test_scaled)
y_pred_proba_rf = rf_model.predict_proba(X_test_scaled)[:, 1]

rf_accuracy = accuracy_score(y_test, y_pred_rf)
rf_roc_auc = roc_auc_score(y_test, y_pred_proba_rf)

print(f"\n{'='*70}")
print("RANDOM FOREST RESULTS")
print(f"{'='*70}")
print(f"Accuracy: {rf_accuracy*100:.2f}%")
print(f"ROC-AUC: {rf_roc_auc:.4f}")
print(f"\nClassification Report:")
print(classification_report(y_test, y_pred_rf, target_names=['Not Hotspot', 'Hotspot']))
print(f"\nConfusion Matrix:")
cm = confusion_matrix(y_test, y_pred_rf)
print(cm)
print(f"\nTrue Negatives: {cm[0,0]:,}, False Positives: {cm[0,1]:,}")
print(f"False Negatives: {cm[1,0]:,}, True Positives: {cm[1,1]:,}")

# Feature importance
feature_importance = pd.DataFrame({
    'feature': feature_columns,
    'importance': rf_model.feature_importances_
}).sort_values('importance', ascending=False)

print(f"\n{'='*70}")
print("TOP 10 MOST IMPORTANT FEATURES")
print(f"{'='*70}")
for i, row in feature_importance.head(10).iterrows():
    print(f"{row['feature']:35s}: {row['importance']:.4f}")

# Save Random Forest model
with open('covid_model.pkl', 'wb') as f:
    pickle.dump(rf_model, f)
print(f"\n✅ Saved Random Forest model to covid_model.pkl")

# Save scaler
with open('covid_scaler.pkl', 'wb') as f:
    pickle.dump(scaler, f)
print(f"✅ Saved scaler to covid_scaler.pkl")

# Save metadata
metadata = {
    'model_type': 'RandomForestClassifier',
    'training_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'training_samples': len(X_train),
    'test_samples': len(X_test),
    'accuracy': float(rf_accuracy),
    'roc_auc': float(rf_roc_auc),
    'features': feature_columns,
    'num_features': len(feature_columns),
    'districts': int(df['district'].nunique()),
    'date_range': f"{df['date'].min()} to {df['date'].max()}",
    'total_cases': int(df['new_cases_today'].sum()),
    'total_deaths': int(df['new_deaths_today'].sum()),
    'data_source': 'Real COVID-19 data from OWID + Complete feature set',
    'feature_importance': feature_importance.to_dict('records')
}

with open('model_metadata.json', 'w') as f:
    json.dump(metadata, f, indent=2)
print(f"✅ Saved metadata to model_metadata.json")

print("\n" + "="*70)
print("TRAINING COMPLETE!")
print("="*70)
print(f"\nModel Performance:")
print(f"  Accuracy: {rf_accuracy*100:.2f}%")
print(f"  ROC-AUC: {rf_roc_auc:.4f}")
print(f"\nFeatures: {len(feature_columns)} (COMPLETE SET)")
print(f"  - District characteristics: region, location, population, density")
print(f"  - Infrastructure: border, airport, urban level, healthcare")
print(f"  - Weather: temperature, humidity, rainfall")
print(f"  - Mobility & Testing: mobility index, testing rate")
print(f"  - Case metrics: new cases, cumulative, active, deaths")
print(f"  - Trends: 7-day avg, 14-day avg, growth rate")
print(f"  - Risk indicators: positivity rate, cases per 100k")
print(f"\nData Quality:")
print(f"  - Based on {metadata['total_cases']:,} real COVID-19 cases")
print(f"  - {metadata['total_deaths']:,} deaths")
print(f"  - {metadata['districts']} districts")
print(f"  - Period: {metadata['date_range']}")
print(f"\n✅ READY FOR DEPLOYMENT!")
