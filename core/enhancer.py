"""
Low-Light Image Enhancer - Core Module
Implements the most effective OpenCV-based low-light enhancement algorithms.
Methods: CLAHE, Gamma, MSRCR, Adaptive, HE
Includes intelligent auto-analysis for one-click enhancement.
"""
import cv2
import numpy as np
from typing import Tuple, Optional, Dict


class LowLightEnhancer:
    """Low-light image enhancement using OpenCV methods."""

    @staticmethod
    def enhance(image: np.ndarray, method: str = "clahe",
                clip_limit: float = 3.0, tile_grid_size: int = 8,
                gamma: float = 1.5, alpha: float = 1.3, beta: float = 40.0) -> np.ndarray:
        method_map = {
            "clahe": LowLightEnhancer._clahe,
            "gamma": LowLightEnhancer._gamma_correction,
            "msrcr": LowLightEnhancer._msrcr,
            "adaptive": LowLightEnhancer._adaptive,
            "he": LowLightEnhancer._histogram_equalization,
        }
        if method not in method_map:
            raise ValueError(f"Unknown method: {method}. Choose from {list(method_map.keys())}")
        return method_map[method](image, clip_limit, tile_grid_size, gamma, alpha, beta)

    @staticmethod
    def _clahe(image, clip_limit=3.0, tile_grid_size=8, *args, **kwargs):
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(tile_grid_size, tile_grid_size))
        l_eq = clahe.apply(l)
        return cv2.cvtColor(cv2.merge([l_eq, a, b]), cv2.COLOR_LAB2BGR)

    @staticmethod
    def _gamma_correction(image, *args, gamma=1.5, **kwargs):
        inv_gamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in range(256)]).astype("uint8")
        return cv2.LUT(image, table)

    @staticmethod
    def _msrcr(image, *args, **kwargs):
        img_float = image.astype(np.float32) + 1.0
        scales = [15, 80, 250]
        retinex = np.zeros_like(img_float)
        for sigma in scales:
            blur = cv2.GaussianBlur(img_float, (0, 0), sigma)
            retinex += np.log10(img_float) - np.log10(blur)
        retinex /= len(scales)
        img_sum = np.sum(img_float, axis=2, keepdims=True) + 1.0
        color_restoration = np.log10(125.0 * img_float) - np.log10(img_sum)
        msrcr = color_restoration * retinex * 30.0
        for i in range(3):
            ch = msrcr[:, :, i]
            mn, mx = ch.min(), ch.max()
            if mx > mn:
                msrcr[:, :, i] = (ch - mn) / (mx - mn) * 255.0
        return np.clip(msrcr, 0, 255).astype(np.uint8)

    @staticmethod
    def _adaptive(image, *args, alpha=1.3, beta=40.0, **kwargs):
        return cv2.convertScaleAbs(image, alpha=alpha, beta=beta)

    @staticmethod
    def _histogram_equalization(image, *args, **kwargs):
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        v_eq = cv2.equalizeHist(v)
        return cv2.cvtColor(cv2.merge([h, s, v_eq]), cv2.COLOR_HSV2BGR)

    @staticmethod
    def auto_analyze(image: np.ndarray) -> Dict:
        """
        Analyze image brightness and return optimal method + tuned parameters.
        Uses grayscale mean, std, and histogram dark-pixel ratio to decide.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        mean_val = float(gray.mean())
        std_val = float(gray.std())

        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        total = gray.size
        dark_ratio = float(hist[:51].sum()) / total  # pixels 0-50 window

        # Brightness level label
        if mean_val < 30:
            level = "extremely dark"
        elif mean_val < 55:
            level = "very dark"
        elif mean_val < 90:
            level = "dark"
        elif mean_val < 130:
            level = "slightly dark"
        else:
            level = "moderate"

        result = {
            "brightness_level": level,
            "mean": round(mean_val, 1),
            "std": round(std_val, 1),
            "dark_ratio": round(dark_ratio, 3),
            "method": "clahe",
            "clip_limit": 3.0,
            "tile_grid_size": 8,
            "gamma": 1.5,
            "alpha": 1.3,
            "beta": 40.0,
        }

        if mean_val < 30 or dark_ratio > 0.65:
            result["method"] = "msrcr"
            result["clip_limit"] = 5.0
        elif mean_val < 55 or dark_ratio > 0.40:
            result["method"] = "clahe"
            result["clip_limit"] = round(min(4.0 + (55 - max(mean_val, 15)) * 0.05, 8.0), 1)
            result["tile_grid_size"] = 6 if std_val < 35 else 8
        elif mean_val < 90 or dark_ratio > 0.20:
            result["method"] = "clahe"
            result["clip_limit"] = round(min(3.0 + (90 - mean_val) * 0.03, 5.0), 1)
        elif mean_val < 130:
            result["method"] = "adaptive"
            result["alpha"] = round(min(1.1 + (130 - mean_val) * 0.005, 1.6), 1)
            result["beta"] = round(max(10, 10 + (130 - mean_val) * 0.6), 0)
        else:
            if std_val < 40:
                result["method"] = "clahe"
                result["clip_limit"] = 2.0
            else:
                result["method"] = "gamma"
                result["gamma"] = 1.15

        return result

    @staticmethod
    def auto_enhance(image: np.ndarray) -> Tuple[np.ndarray, Dict]:
        """One-click: analyze + enhance, returns (enhanced_image, analysis_dict)."""
        analysis = LowLightEnhancer.auto_analyze(image)
        enhanced = LowLightEnhancer.enhance(
            image,
            method=analysis["method"],
            clip_limit=analysis["clip_limit"],
            tile_grid_size=analysis["tile_grid_size"],
            gamma=analysis["gamma"],
            alpha=analysis["alpha"],
            beta=analysis["beta"],
        )
        return enhanced, analysis
