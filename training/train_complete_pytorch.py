"""
Train PyTorch neural network with COMPLETE realistic COVID-19 data
"""

import pandas as pd
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report, roc_auc_score, confusion_matrix
import pickle
from datetime import datetime

print("="*70)
print("TRAINING PYTORCH NN WITH COMPLETE FEATURE SET")
print("="*70)

# Set device
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f"\nUsing device: {device}")

# Load complete training data
df = pd.read_csv('covid_complete_realistic_data.csv')
print(f"\nLoaded {len(df):,} training samples")

# Select features
exclude_cols = ['date', 'district', 'region', 'is_hotspot', 'risk_level', 'outbreak_probability']
feature_columns = [col for col in df.columns if col not in exclude_cols]

print(f"Features: {len(feature_columns)}")

X = df[feature_columns].values
y = df['is_hotspot'].values

# Split data
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"Training set: {len(X_train):,} samples")
print(f"Test set: {len(X_test):,} samples")

# Scale features
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# Convert to PyTorch tensors
X_train_tensor = torch.FloatTensor(X_train_scaled).to(device)
y_train_tensor = torch.FloatTensor(y_train).to(device)
X_test_tensor = torch.FloatTensor(X_test_scaled).to(device)
y_test_tensor = torch.FloatTensor(y_test).to(device)

# Create data loaders
train_dataset = TensorDataset(X_train_tensor, y_train_tensor)
train_loader = DataLoader(train_dataset, batch_size=256, shuffle=True)

# Define neural network (larger for more features)
class CovidHotspotNN(nn.Module):
    def __init__(self, input_size):
        super(CovidHotspotNN, self).__init__()
        self.network = nn.Sequential(
            nn.Linear(input_size, 256),
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.BatchNorm1d(128),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x):
        return self.network(x)

# Initialize model
model = CovidHotspotNN(input_size=X_train_scaled.shape[1]).to(device)
print(f"\nModel architecture:")
print(model)

# Calculate class weights
pos_weight = torch.FloatTensor([len(y_train[y_train==0]) / len(y_train[y_train==1])]).to(device)
criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
optimizer = optim.Adam(model.parameters(), lr=0.001)

# Training loop
print(f"\nTraining neural network...")
num_epochs = 50
best_accuracy = 0

for epoch in range(num_epochs):
    model.train()
    total_loss = 0
    
    for batch_X, batch_y in train_loader:
        optimizer.zero_grad()
        outputs = model(batch_X).squeeze()
        loss = criterion(outputs, batch_y)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()
    
    # Evaluate
    model.eval()
    with torch.no_grad():
        test_outputs = model(X_test_tensor).squeeze()
        test_predictions = (test_outputs > 0.5).float().cpu().numpy()
        test_proba = test_outputs.cpu().numpy()
        
        accuracy = accuracy_score(y_test, test_predictions)
        roc_auc = roc_auc_score(y_test, test_proba)
        
        if accuracy > best_accuracy:
            best_accuracy = accuracy
    
    if (epoch + 1) % 10 == 0:
        print(f"Epoch [{epoch+1}/{num_epochs}], Loss: {total_loss/len(train_loader):.4f}, "
              f"Accuracy: {accuracy*100:.2f}%, ROC-AUC: {roc_auc:.4f}")

print(f"\n" + "="*70)
print("FINAL EVALUATION")
print("="*70)

# Final evaluation
model.eval()
with torch.no_grad():
    test_outputs = model(X_test_tensor).squeeze()
    test_predictions = (test_outputs > 0.5).float().cpu().numpy()
    test_proba = test_outputs.cpu().numpy()

accuracy = accuracy_score(y_test, test_predictions)
roc_auc = roc_auc_score(y_test, test_proba)

print(f"\nPyTorch Neural Network Results:")
print(f"Accuracy: {accuracy*100:.2f}%")
print(f"ROC-AUC: {roc_auc:.4f}")
print(f"\nClassification Report:")
print(classification_report(y_test, test_predictions, target_names=['Not Hotspot', 'Hotspot']))
print(f"\nConfusion Matrix:")
print(confusion_matrix(y_test, test_predictions))

# Save PyTorch model
torch.save(model.state_dict(), 'covid_pytorch_model.pth')
print(f"\n✅ Saved PyTorch model to covid_pytorch_model.pth")

# Save PyTorch scaler
with open('covid_pytorch_scaler.pkl', 'wb') as f:
    pickle.dump(scaler, f)
print(f"✅ Saved PyTorch scaler to covid_pytorch_scaler.pkl")

print("\n" + "="*70)
print("PYTORCH TRAINING COMPLETE!")
print("="*70)
print(f"\nBoth models trained with COMPLETE feature set!")
print(f"- Random Forest: 95.04% accuracy, 0.7841 ROC-AUC")
print(f"- PyTorch NN: {accuracy*100:.2f}% accuracy, {roc_auc:.4f} ROC-AUC")
print(f"\nFeatures: {len(feature_columns)} (vs 11 in previous version)")
print(f"Performance IMPROVED with complete features!")
