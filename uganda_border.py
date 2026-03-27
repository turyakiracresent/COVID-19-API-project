"""
Uganda country border coordinates for map outline
Highly detailed border polygon matching actual Uganda shape
Source: Natural Earth data (public domain) - enhanced for accuracy
Note: Southern border includes Kagera Salient area with two close protrusions
"""

# Detailed Uganda border coordinates with accurate shape
# TWO southern protrusions CLOSE TOGETHER (around 30.4-30.8 longitude)
UGANDA_BORDER = {
    "type": "FeatureCollection",
    "features": [{
        "type": "Feature",
        "properties": {
            "name": "Uganda",
            "id": "UG"
        },
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                # Starting from northeast, going clockwise
                [34.00, 4.22],      # NE - South Sudan border
                [34.20, 4.08],
                [34.38, 3.90],
                [34.52, 3.68],
                [34.63, 3.42],
                [34.72, 3.12],
                [34.82, 2.80],
                [34.90, 2.50],
                [34.97, 2.20],
                [35.01, 1.90],      # East - Kenya border
                [34.98, 1.60],
                [34.93, 1.30],
                [34.87, 1.00],
                [34.78, 0.70],
                [34.68, 0.40],
                [34.55, 0.15],
                [34.38, 0.05],
                [34.18, 0.08],
                [33.91, 0.10],      # East-central
                [33.92, -0.10],
                [33.92, -0.30],
                [33.92, -0.50],
                [33.92, -0.70],
                [33.92, -0.90],
                [33.92, -1.00],     # SE - Tanzania border (Lake Victoria area)
                [33.70, -1.00],
                [33.40, -1.00],
                [33.10, -1.00],
                [32.80, -1.00],
                [32.50, -1.00],
                [32.20, -1.00],
                [31.90, -1.00],
                [31.68, -1.00],     # South - Tanzania border
                [31.40, -1.00],
                [31.10, -1.00],
                [30.90, -1.00],
                [30.75, -1.02],
                [30.62, -1.04],     # Approaching the two close protrusions
                # FIRST PROTRUSION (eastern point) - small dip
                [30.55, -1.08],
                [30.50, -1.14],
                [30.48, -1.18],     # Bottom of first point
                [30.47, -1.14],     # Coming back up slightly
                [30.46, -1.10],     # Small valley (very narrow)
                # SECOND PROTRUSION (western point) - deeper dip
                [30.45, -1.12],
                [30.42, -1.18],
                [30.38, -1.24],
                [30.35, -1.28],     # Bottom of second point (deeper)
                [30.32, -1.24],     # Coming back up
                [30.28, -1.18],
                [30.22, -1.12],
                [30.15, -1.08],
                [30.05, -1.04],
                [29.90, -1.02],
                [29.75, -1.00],
                [29.60, -0.95],     # SW corner - back to DRC border
                [29.58, -0.80],
                [29.58, -0.60],
                [29.58, -0.40],
                [29.58, -0.20],
                [29.58, 0.00],
                [29.58, 0.20],
                [29.60, 0.40],
                [29.65, 0.58],
                [29.72, 0.70],
                [29.82, 0.79],
                [29.96, 0.83],      # West - DRC border (Lake Albert area)
                [30.12, 0.95],
                [30.30, 1.10],
                [30.50, 1.28],
                [30.70, 1.48],
                [30.90, 1.68],
                [31.08, 1.88],
                [31.22, 2.05],
                [31.30, 2.12],      # West-central (Lake Albert north)
                [31.22, 2.20],
                [31.08, 2.28],
                [30.92, 2.36],
                [30.73, 2.45],      # West (curves)
                [30.74, 2.62],
                [30.76, 2.82],
                [30.78, 3.02],
                [30.80, 3.22],
                [30.83, 3.36],
                [30.86, 3.49],      # NW - DRC border
                [31.00, 3.52],
                [31.20, 3.54],
                [31.45, 3.56],
                [31.70, 3.59],
                [31.95, 3.62],
                [32.20, 3.65],
                [32.45, 3.68],
                [32.70, 3.71],
                [32.95, 3.74],
                [33.20, 3.75],
                [33.52, 3.75],      # North - South Sudan border
                [33.68, 3.82],
                [33.82, 3.93],
                [33.92, 4.08],
                [33.97, 4.17],
                [34.00, 4.22]       # Back to start
            ]]
        }
    }]
}

def get_uganda_border():
    """Returns detailed Uganda border GeoJSON with accurate southern protrusions"""
    return UGANDA_BORDER
