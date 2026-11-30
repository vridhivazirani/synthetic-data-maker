"""Statistical distribution sampling: Normal, Lognormal, Beta, Exponential, Uniform, and Categorical."""
from __future__ import annotations

import random
from typing import Any, List, Optional
import numpy as np

from app.core.types import ColumnSpec, DistributionType


class StatisticalSampler:
    """Samples numerical and categorical values according to scientific probability distributions."""

    def __init__(self, seed: Optional[int] = None):
        self.rng = np.random.default_rng(seed)

    def sample_column(self, spec: ColumnSpec, size: int = 1) -> np.ndarray:
        """Draw samples according to the specified distribution and bounds."""
        dist = spec.distribution

        if dist == DistributionType.NORMAL:
            loc = spec.mean if spec.mean is not None else 0.0
            scale = spec.std_dev if spec.std_dev is not None else 1.0
            samples = self.rng.normal(loc=loc, scale=scale, size=size)

        elif dist == DistributionType.LOGNORMAL:
            # If mean and std provided in original domain
            m = spec.mean if spec.mean is not None else 100.0
            s = spec.std_dev if spec.std_dev is not None else (m * 0.3)
            # Convert normal moments to lognormal parameters mu and sigma
            var = s ** 2
            mu = np.log((m ** 2) / np.sqrt(var + m ** 2))
            sigma = np.sqrt(np.log(1 + (var / (m ** 2))))
            samples = self.rng.lognormal(mean=mu, sigma=sigma, size=size)

        elif dist == DistributionType.EXPONENTIAL:
            scale = spec.mean if spec.mean is not None else 1.0
            samples = self.rng.exponential(scale=scale, size=size)

        elif dist == DistributionType.BETA:
            # Standard beta shaped for bounded values (0 to 1) or scaled
            a = 2.0
            b = 5.0
            raw = self.rng.beta(a=a, b=b, size=size)
            min_v = spec.min_value if spec.min_value is not None else 0.0
            max_v = spec.max_value if spec.max_value is not None else 1.0
            samples = min_v + raw * (max_v - min_v)

        elif dist == DistributionType.CATEGORICAL or spec.categories:
            cats = spec.categories or ["Option_A", "Option_B"]
            weights = spec.category_weights
            if weights and len(weights) == len(cats):
                probs = np.array(weights) / sum(weights)
            else:
                probs = None
            return self.rng.choice(cats, size=size, p=probs)

        else:  # UNIFORM default
            low = spec.min_value if spec.min_value is not None else 0.0
            high = spec.max_value if spec.max_value is not None else 100.0
            if low > high:
                low, high = high, low
            samples = self.rng.uniform(low=low, high=high, size=size)

        # Enforce hard scientific bounds if specified
        if spec.min_value is not None:
            samples = np.maximum(samples, spec.min_value)
        if spec.max_value is not None:
            samples = np.minimum(samples, spec.max_value)

        # Round floats cleanly
        return np.round(samples, 3)

