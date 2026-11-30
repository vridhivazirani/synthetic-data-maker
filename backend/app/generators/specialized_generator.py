"""Specialized Generators: Time-Series, Geospatial, and Event Logs."""
from __future__ import annotations

import math
import random
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import numpy as np


class SpecializedDataGenerator:
    """Specialized synthesis for Time-Series, Geospatial, and Structured Event Logs."""

    @staticmethod
    def generate_time_series(
        feature_name: str = "metric_stream",
        n_points: int = 100,
        frequency_minutes: int = 15,
        trend_slope: float = 0.05,
        seasonal_period: int = 24,
        noise_level: float = 1.0,
        seed: Optional[int] = 42,
    ) -> List[Dict[str, Any]]:
        """Generate time-series with deterministic trend, seasonal sine wave, and AR(1) noise."""
        rng = np.random.default_rng(seed)
        start_time = datetime.now() - timedelta(minutes=n_points * frequency_minutes)

        results = []
        ar_val = 0.0
        for i in range(n_points):
            t = start_time + timedelta(minutes=i * frequency_minutes)
            trend = trend_slope * i
            seasonal = 10.0 * math.sin(2 * math.pi * (i % seasonal_period) / seasonal_period)
            ar_val = 0.7 * ar_val + float(rng.normal(0, noise_level))
            value = round(50.0 + trend + seasonal + ar_val, 3)

            results.append({
                "timestamp": t.isoformat(),
                "step": i,
                feature_name: value,
                "trend_component": round(trend, 2),
                "seasonal_component": round(seasonal, 2),
                "noise_residual": round(ar_val, 2),
            })
        return results

    @staticmethod
    def generate_geospatial(
        center_lat: float = 37.7749,
        center_lon: float = -122.4194,
        radius_km: float = 25.0,
        n_points: int = 100,
        seed: Optional[int] = 42,
    ) -> List[Dict[str, Any]]:
        """Generate realistic geospatial points clustered within a geographical radius."""
        rng = np.random.default_rng(seed)
        results = []
        for i in range(n_points):
            # Distance in km from center
            r = float(rng.uniform(0.1, radius_km))
            theta = float(rng.uniform(0, 2 * math.pi))

            # Approximate conversion: 1 deg lat ~ 111 km, 1 deg lon ~ 111 * cos(lat)
            d_lat = (r * math.cos(theta)) / 111.0
            d_lon = (r * math.sin(theta)) / (111.0 * math.cos(math.radians(center_lat)))

            lat = round(center_lat + d_lat, 6)
            lon = round(center_lon + d_lon, 6)

            results.append({
                "location_id": f"GEO-{1000 + i}",
                "latitude": lat,
                "longitude": lon,
                "distance_from_center_km": round(r, 2),
                "altitude_m": round(float(rng.normal(35.0, 12.0)), 1),
                "geo_zone": f"Sector_{(i % 4) + 1}",
            })
        return results
