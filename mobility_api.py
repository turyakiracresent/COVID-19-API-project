"""
Mobility Data API Integration
Provides real-time population movement data for COVID-19 predictions

Data Sources (in priority order):
1. Meta/Facebook Data for Good - Movement Range Maps (via HDX)
2. Fallback: Simulated data based on population and urban level
"""

import requests
import pandas as pd
from typing import Dict, Tuple, Optional
from datetime import datetime, timedelta
import numpy as np

class MobilityAPI:
    """Fetch real-time mobility data from multiple sources"""
    
    # HDX (Humanitarian Data Exchange) - Meta Data for Good
    HDX_BASE_URL = "https://data.humdata.org/api/3/action"
    HDX_DATASET_ID = "movement-range-maps"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'COVID-Dashboard/1.0'
        })
        self.cache = {}
        self.cache_timestamp = None
        self.cache_duration = timedelta(hours=6)  # Cache for 6 hours
    
    def get_mobility_for_location(self, district: str, latitude: float, longitude: float, 
                                  population: int, urban_level: int) -> Dict[str, float]:
        """
        Get mobility index for a specific location
        
        Args:
            district: District name
            latitude: Location latitude
            longitude: Location longitude
            population: District population
            urban_level: Urban classification (0-3)
        
        Returns:
            dict: Mobility data (mobility_index: 0-100)
        """
        
        # Try to get real data from cache or API
        real_data = self._get_cached_mobility(district)
        
        if real_data is not None:
            return {'mobility_index': real_data}
        
        # Fallback: Estimate based on population and urban level
        return self._estimate_mobility(population, urban_level)
    
    def get_mobility_for_districts(self, districts_dict: Dict) -> Dict[str, Dict[str, float]]:
        """
        Get mobility for all districts
        
        Args:
            districts_dict: Dictionary of districts with 'lat', 'lon', 'pop', 'urban_level'
        
        Returns:
            dict: District name -> mobility data
        """
        mobility_data = {}
        real_count = 0
        
        # Try to fetch real data from HDX
        hdx_data = self._fetch_hdx_mobility_data()
        
        for district, info in districts_dict.items():
            # Check if we have real data for this district
            if hdx_data and district in hdx_data:
                mobility_data[district] = {'mobility_index': hdx_data[district]}
                real_count += 1
            else:
                # Fallback to estimation
                mobility_data[district] = self._estimate_mobility(
                    info.get('pop', 100000),
                    info.get('urban_level', 1)
                )
        
        if real_count > 0:
            print(f"✅ Fetched real mobility data for {real_count}/{len(districts_dict)} districts")
        else:
            print(f"⚠️ Using estimated mobility data (real data unavailable)")
        
        return mobility_data
    
    def _fetch_hdx_mobility_data(self) -> Optional[Dict[str, float]]:
        """
        Fetch mobility data from HDX (Meta Data for Good)
        
        Returns:
            dict: District -> mobility_index or None if unavailable
        """
        # Check cache first
        if self._is_cache_valid():
            return self.cache
        
        try:
            # Get dataset metadata
            metadata_url = f"{self.HDX_BASE_URL}/package_show"
            params = {'id': self.HDX_DATASET_ID}
            
            response = self.session.get(metadata_url, params=params, timeout=15)
            
            if response.status_code != 200:
                print(f"⚠️ HDX API returned status {response.status_code}")
                return None
            
            data = response.json()
            
            if not data.get('success'):
                print("⚠️ HDX API request unsuccessful")
                return None
            
            # Get resources (CSV files)
            resources = data.get('result', {}).get('resources', [])
            
            # Look for Uganda movement data
            uganda_resource = None
            for resource in resources:
                name = resource.get('name', '').lower()
                if 'uganda' in name or 'uga' in name:
                    uganda_resource = resource
                    break
            
            if not uganda_resource:
                print("⚠️ Uganda mobility data not found in HDX")
                return None
            
            # Download and parse CSV
            csv_url = uganda_resource.get('url')
            if not csv_url:
                print("⚠️ No download URL for Uganda mobility data")
                return None
            
            df = pd.read_csv(csv_url)
            
            # Parse mobility data (format varies by dataset)
            mobility_dict = self._parse_hdx_data(df)
            
            # Update cache
            self.cache = mobility_dict
            self.cache_timestamp = datetime.now()
            
            return mobility_dict
        
        except requests.exceptions.Timeout:
            print("⚠️ HDX API timeout")
            return None
        
        except requests.exceptions.RequestException as e:
            print(f"⚠️ HDX API error: {e}")
            return None
        
        except Exception as e:
            print(f"⚠️ Error parsing HDX data: {e}")
            return None
    
    def _parse_hdx_data(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Parse HDX mobility data into district -> mobility_index mapping
        
        Args:
            df: DataFrame from HDX CSV
        
        Returns:
            dict: District -> mobility_index (0-100)
        """
        mobility_dict = {}
        
        try:
            # Meta Movement Range Maps typically have these columns:
            # - polygon_name or admin_name (district name)
            # - all_day_bing_tiles_visited_relative_change (mobility change)
            # - baseline_movement (baseline)
            
            # Find district column
            district_col = None
            for col in ['polygon_name', 'admin_name', 'district', 'name']:
                if col in df.columns:
                    district_col = col
                    break
            
            if not district_col:
                print("⚠️ Could not find district column in HDX data")
                return {}
            
            # Find mobility metric column
            mobility_col = None
            for col in ['all_day_bing_tiles_visited_relative_change', 'movement_change', 
                       'mobility_index', 'change_in_movement']:
                if col in df.columns:
                    mobility_col = col
                    break
            
            if not mobility_col:
                print("⚠️ Could not find mobility metric in HDX data")
                return {}
            
            # Convert to 0-100 scale
            for _, row in df.iterrows():
                district = row[district_col]
                mobility_value = row[mobility_col]
                
                # Convert relative change (-1 to +1) to index (0-100)
                # -1 (lockdown) -> 20, 0 (normal) -> 60, +1 (high movement) -> 100
                if pd.notna(mobility_value):
                    mobility_index = 60 + (mobility_value * 40)
                    mobility_index = np.clip(mobility_index, 0, 100)
                    mobility_dict[district] = float(mobility_index)
            
            return mobility_dict
        
        except Exception as e:
            print(f"⚠️ Error parsing mobility data: {e}")
            return {}
    
    def _get_cached_mobility(self, district: str) -> Optional[float]:
        """Get mobility from cache if valid"""
        if self._is_cache_valid() and district in self.cache:
            return self.cache[district]
        return None
    
    def _is_cache_valid(self) -> bool:
        """Check if cache is still valid"""
        if not self.cache or not self.cache_timestamp:
            return False
        
        age = datetime.now() - self.cache_timestamp
        return age < self.cache_duration
    
    def _estimate_mobility(self, population: int, urban_level: int) -> Dict[str, float]:
        """
        Estimate mobility based on population and urban level
        
        Args:
            population: District population
            urban_level: Urban classification (0=rural, 1=town, 2=city, 3=capital)
        
        Returns:
            dict: Estimated mobility data
        """
        # Base mobility by urban level
        base_mobility = {
            0: 40,  # Rural - low mobility
            1: 55,  # Town - moderate mobility
            2: 70,  # City - high mobility
            3: 85   # Capital - very high mobility
        }
        
        base = base_mobility.get(urban_level, 60)
        
        # Adjust for population (larger = more movement)
        pop_factor = min(population / 500000, 1.0) * 15
        
        # Add some realistic variation
        variation = np.random.uniform(-5, 5)
        
        mobility_index = base + pop_factor + variation
        mobility_index = np.clip(mobility_index, 20, 95)
        
        return {'mobility_index': float(mobility_index)}
    
    def test_connection(self) -> Tuple[bool, str]:
        """
        Test if HDX API is accessible
        
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            # Test HDX API
            url = f"{self.HDX_BASE_URL}/package_show"
            params = {'id': self.HDX_DATASET_ID}
            
            response = self.session.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    resources = data.get('result', {}).get('resources', [])
                    return True, f"✅ HDX API working! Found {len(resources)} mobility datasets"
            
            return False, f"⚠️ HDX API returned status {response.status_code}"
        
        except Exception as e:
            return False, f"❌ HDX API test failed: {e}"
    
    def get_data_source_info(self) -> Dict[str, str]:
        """Get information about current data source"""
        if self._is_cache_valid():
            return {
                'source': 'Meta Data for Good (HDX)',
                'status': 'Real Data',
                'last_updated': self.cache_timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'districts_covered': len(self.cache),
                'update_frequency': '6 hours'
            }
        else:
            return {
                'source': 'Estimated (Population-based)',
                'status': 'Simulated Data',
                'last_updated': 'N/A',
                'districts_covered': 0,
                'update_frequency': 'Real-time'
            }


# Test the API when run directly
if __name__ == "__main__":
    print("Testing Mobility Data API...")
    print("=" * 60)
    
    api = MobilityAPI()
    
    # Test connection
    success, message = api.test_connection()
    print(message)
    print()
    
    if success:
        print("Testing mobility data fetch:")
        print("-" * 60)
        
        # Test with sample districts
        test_districts = {
            'Kampala': {'lat': 0.3476, 'lon': 32.5825, 'pop': 1507080, 'urban_level': 3},
            'Gulu': {'lat': 2.7724, 'lon': 32.2881, 'pop': 150306, 'urban_level': 2},
            'Mbarara': {'lat': -0.6072, 'lon': 30.6545, 'pop': 195318, 'urban_level': 2},
            'Kasese': {'lat': 0.1699, 'lon': 30.0781, 'pop': 101065, 'urban_level': 1}
        }
        
        mobility_data = api.get_mobility_for_districts(test_districts)
        
        for district, data in mobility_data.items():
            print(f"{district:12s}: Mobility Index = {data['mobility_index']:.1f}")
        
        print()
        print("Data Source Info:")
        print("-" * 60)
        info = api.get_data_source_info()
        for key, value in info.items():
            print(f"{key:20s}: {value}")
        
        print("\n✅ Mobility API is working!")
    else:
        print("\n⚠️ Using fallback estimation mode")
        print("Real mobility data unavailable - will estimate based on population")
