"""
Enhanced Uganda Map with Beautiful Styling
"""

import folium
from folium import plugins
from uganda_border import get_uganda_border
import pandas as pd

def create_enhanced_uganda_map(predictions_df=None, center=[1.0, 32.3], zoom=7.2, theme='light'):
    """
    Create a beautiful, enhanced Uganda map with:
    - Theme-aware styling (light/dark)
    - Color-coded districts
    - Interactive tooltips
    - Legend
    - Better styling
    
    Args:
        predictions_df: DataFrame with district predictions
        center: Map center coordinates
        zoom: Initial zoom level
        theme: 'light' or 'dark' to match UI theme
    """
    
    # Choose tiles based on theme
    if theme == 'dark':
        default_tiles = 'CartoDB dark_matter'
        bg_color = '#1e1e1e'
    else:
        default_tiles = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'
        bg_color = '#ffffff'
    
    # Create map with theme-appropriate base layer
    m = folium.Map(
        location=center,
        zoom_start=zoom,
        tiles=default_tiles if theme == 'dark' else None,
        attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' if theme == 'light' else None,
        prefer_canvas=True,
        control_scale=True,
        max_zoom=12,
        min_zoom=7,
        max_bounds=True,  # Restrict panning to bounds
        max_bounds_viscosity=1.0  # Strong boundary enforcement
    )
    
    # Set bounds to Uganda only (prevents panning outside)
    # Uganda bounds: roughly -1.5 to 4.2 latitude, 29.5 to 35.0 longitude
    m.fit_bounds([[-1.5, 29.5], [4.2, 35.0]])
    
    # Add tile layer for light theme
    if theme == 'light':
        folium.TileLayer(
            tiles='https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
            attr='&copy; OpenStreetMap contributors',
            name='Street Map',
            overlay=False,
            control=True,
            bounds=[[-1.5, 29.5], [4.2, 35.0]]  # Restrict tile loading
        ).add_to(m)
    
    # Add alternative tile layers
    folium.TileLayer(
        tiles='https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
        attr='Map data: &copy; OpenStreetMap contributors, SRTM | Map style: &copy; OpenTopoMap',
        name='Topographic',
        overlay=False,
        control=True,
        bounds=[[-1.5, 29.5], [4.2, 35.0]]
    ).add_to(m)
    
    if theme == 'light':
        folium.TileLayer('CartoDB dark_matter', name='Dark Mode', bounds=[[-1.5, 29.5], [4.2, 35.0]]).add_to(m)
    else:
        folium.TileLayer('CartoDB positron', name='Light Mode', bounds=[[-1.5, 29.5], [4.2, 35.0]]).add_to(m)
    
    # Add custom CSS for theme-aware styling
    map_css = f"""
    <style>
        .leaflet-container {{
            background: {bg_color} !important;
            font-family: Arial, sans-serif;
        }}
        .leaflet-control-layers {{
            background: {'#2d2d2d' if theme == 'dark' else 'white'};
            color: {'white' if theme == 'dark' else 'black'};
            border: 2px solid rgba(0,0,0,0.2);
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.2);
        }}
        .leaflet-popup-content-wrapper {{
            background: {'#2d2d2d' if theme == 'dark' else 'white'};
            color: {'white' if theme == 'dark' else 'black'};
        }}
        .leaflet-popup-tip {{
            background: {'#2d2d2d' if theme == 'dark' else 'white'};
        }}
    </style>
    """
    m.get_root().html.add_child(folium.Element(map_css))
    
    # Border removed per user request - just show districts on base map
    
    # Add district markers if predictions provided
    if predictions_df is not None and len(predictions_df) > 0:
        # Create marker clusters for better performance
        marker_cluster_hotspot = plugins.MarkerCluster(
            name='Hotspots',
            overlay=True,
            control=True,
            icon_create_function="""
            function(cluster) {
                return L.divIcon({
                    html: '<div style="background-color: rgba(255, 59, 48, 0.8); color: white; border-radius: 50%; width: 40px; height: 40px; display: flex; align-items: center; justify-content: center; font-weight: bold; border: 3px solid white; box-shadow: 0 2px 8px rgba(0,0,0,0.3);">' + cluster.getChildCount() + '</div>',
                    className: 'marker-cluster',
                    iconSize: L.point(40, 40)
                });
            }
            """
        )
        
        marker_cluster_safe = plugins.MarkerCluster(
            name='Safe Areas',
            overlay=True,
            control=True,
            show=False,  # Hidden by default
            icon_create_function="""
            function(cluster) {
                return L.divIcon({
                    html: '<div style="background-color: rgba(52, 199, 89, 0.8); color: white; border-radius: 50%; width: 40px; height: 40px; display: flex; align-items: center; justify-content: center; font-weight: bold; border: 3px solid white; box-shadow: 0 2px 8px rgba(0,0,0,0.3);">' + cluster.getChildCount() + '</div>',
                    className: 'marker-cluster',
                    iconSize: L.point(40, 40)
                });
            }
            """
        )
        
        # Add markers for each district
        for _, row in predictions_df.iterrows():
            # Determine color and icon based on risk
            if row.get('prediction', 0) == 1 or row.get('probability', 0) > 0.7:
                color = '#ff3b30'  # Red
                icon_name = 'exclamation-triangle'
                risk_text = 'HOTSPOT'
                cluster = marker_cluster_hotspot
            elif row.get('probability', 0) > 0.4:
                color = '#ff9500'  # Orange
                icon_name = 'exclamation-circle'
                risk_text = 'ELEVATED RISK'
                cluster = marker_cluster_hotspot
            elif row.get('probability', 0) > 0.2:
                color = '#ffcc00'  # Yellow
                icon_name = 'info-circle'
                risk_text = 'MODERATE'
                cluster = marker_cluster_safe
            else:
                color = '#34c759'  # Green
                icon_name = 'check-circle'
                risk_text = 'SAFE'
                cluster = marker_cluster_safe
            
            # Create detailed popup
            popup_html = f"""
            <div style="font-family: Arial, sans-serif; width: 250px;">
                <h4 style="margin: 0 0 10px 0; color: {color}; border-bottom: 2px solid {color}; padding-bottom: 5px;">
                    📍 {row['district']}
                </h4>
                <div style="margin: 8px 0;">
                    <strong>Risk Level:</strong> 
                    <span style="color: {color}; font-weight: bold;">{risk_text}</span>
                </div>
                <div style="margin: 8px 0;">
                    <strong>Probability:</strong> {row.get('probability', 0):.1%}
                </div>
                <div style="margin: 8px 0;">
                    <strong>Region:</strong> {row.get('region', 'N/A')}
                </div>
                <div style="margin: 8px 0;">
                    <strong>Population:</strong> {row.get('population', 0):,}
                </div>
                {f"<div style='margin: 8px 0;'><strong>New Cases:</strong> {int(row.get('new_cases_today', 0))}</div>" if 'new_cases_today' in row else ""}
                {f"<div style='margin: 8px 0;'><strong>Active Cases:</strong> {int(row.get('active_cases', 0))}</div>" if 'active_cases' in row else ""}
                <div style="margin-top: 10px; padding-top: 8px; border-top: 1px solid #ddd; font-size: 11px; color: #666;">
                    Lat: {row['latitude']:.4f}, Lon: {row['longitude']:.4f}
                </div>
            </div>
            """
            
            # Create marker
            folium.Marker(
                location=[row['latitude'], row['longitude']],
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=f"{row['district']}: {risk_text}",
                icon=folium.Icon(
                    color='red' if color == '#ff3b30' else 'orange' if color == '#ff9500' else 'lightgreen' if color == '#ffcc00' else 'green',
                    icon=icon_name,
                    prefix='fa'
                )
            ).add_to(cluster)
        
        # Add clusters to map
        marker_cluster_hotspot.add_to(m)
        marker_cluster_safe.add_to(m)
        
        # Add heatmap layer (optional, can be toggled)
        heat_data = [
            [row['latitude'], row['longitude'], row.get('probability', 0)]
            for _, row in predictions_df.iterrows()
        ]
        
        plugins.HeatMap(
            heat_data,
            name='Risk Heatmap',
            min_opacity=0.2,
            max_opacity=0.8,
            radius=25,
            blur=20,
            gradient={
                0.0: '#34c759',
                0.3: '#ffcc00',
                0.6: '#ff9500',
                1.0: '#ff3b30'
            },
            overlay=True,
            control=True,
            show=False  # Hidden by default
        ).add_to(m)
    
    # Add fullscreen button
    plugins.Fullscreen(
        position='topleft',
        title='Fullscreen',
        title_cancel='Exit fullscreen',
        force_separate_button=True
    ).add_to(m)
    
    # Add measure control
    plugins.MeasureControl(
        position='topleft',
        primary_length_unit='kilometers',
        secondary_length_unit='miles',
        primary_area_unit='sqkilometers',
        secondary_area_unit='acres'
    ).add_to(m)
    
    # Add minimap
    minimap = plugins.MiniMap(
        tile_layer='CartoDB positron',
        position='bottomright',
        width=150,
        height=150,
        zoom_level_offset=-5
    )
    m.add_child(minimap)
    
    # Add layer control
    folium.LayerControl(
        position='topright',
        collapsed=False
    ).add_to(m)
    
    # Add custom legend
    legend_html = '''
    <div style="position: fixed; 
                bottom: 50px; 
                right: 50px; 
                width: 200px; 
                background-color: white; 
                border: 2px solid grey; 
                border-radius: 10px;
                z-index: 9999; 
                font-size: 14px;
                padding: 15px;
                box-shadow: 0 4px 8px rgba(0,0,0,0.2);">
        <h4 style="margin: 0 0 10px 0; text-align: center; color: #333;">Risk Levels</h4>
        <div style="margin: 8px 0;">
            <i class="fa fa-circle" style="color: #ff3b30;"></i> 
            <strong>Hotspot</strong> (>70%)
        </div>
        <div style="margin: 8px 0;">
            <i class="fa fa-circle" style="color: #ff9500;"></i> 
            <strong>Elevated</strong> (40-70%)
        </div>
        <div style="margin: 8px 0;">
            <i class="fa fa-circle" style="color: #ffcc00;"></i> 
            <strong>Moderate</strong> (20-40%)
        </div>
        <div style="margin: 8px 0;">
            <i class="fa fa-circle" style="color: #34c759;"></i> 
            <strong>Safe</strong> (<20%)
        </div>
    </div>
    '''
    m.get_root().html.add_child(folium.Element(legend_html))
    
    return m


def create_simple_uganda_map(center=[1.0, 32.3], zoom=7.2):
    """Create a simple Uganda map with just the border"""
    m = folium.Map(
        location=center,
        zoom_start=zoom,
        tiles='CartoDB positron',
        control_scale=True
    )
    
    border_data = get_uganda_border()
    
    folium.GeoJson(
        border_data,
        style_function=lambda x: {
            'fillColor': '#e8f4f8',
            'fillOpacity': 0.2,
            'color': '#2c5aa0',
            'weight': 3,
            'opacity': 0.9
        }
    ).add_to(m)
    
    return m
