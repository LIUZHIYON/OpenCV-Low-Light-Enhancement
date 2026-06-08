"""
Low-Light Image Enhancer - Core Module
Implements the most effective OpenCV-based low-light enhancement algorithms.
Methods: CLAHE, Gamma Correction, MSRCR, Adaptive Enhancement, Histogram Equalization
"""
import cv2
import numpy as np
from typing import Tuple, Optional


class LowLightEnhancer:
    """Low-light image enhancement using OpenCV methods."""

    @staticmethod
    def enhance(image: np.ndarray, method: str = "clahe",
                clip_limit: float = 3.0, tile_grid_size: int = 8,
                gamma: float = 1.5, alpha: float = 1.3, beta: float = 40.0) -> np.ndarray:
        """
        Enhance a low-light image using the specified method.

        Args:
            image: BGR input image (numpy array)
            method: One of 'clahe', 'gamma', 'msrcr', 'adaptive', 'he'
            clip_limit: CLAHE contrast clip limit (default 3.0)
            tile_grid_size: CLAHE tile grid size (default 8)
            gamma: Gamma correction value >1 brightens (default 1.5)
            alpha: Contrast multiplier for adaptive (default 1.3)
            beta: Brightness offset for adaptive (default 40)

        Returns:
            Enhanced BGR image
        """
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
    def _clahe(image: np.ndarray, clip_limit: float = 3.0,
               tile_grid_size: int = 8, *args, **kwargs) -> np.ndarray:
        """
        CLAHE (Contrast Limited Adaptive Histogram Equalization).
        Most widely used method for low-light enhancement.
        Works in LAB color space on the L (lightness) channel.
        """
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=clip_limit,
                               tileGridSize=(tile_grid_size, tile_grid_size))
        l_eq = clahe.apply(l)
        lab_eq = cv2.merge([l_eq, a, b])
        return cv2.cvtColor(lab_eq, cv2.COLOR_LAB2BGR)

    @staticmethod
    def _gamma_correction(image: np.ndarray, *args,
                          gamma: float = 1.5, **kwargs) -> np.ndarray:
        """
        Gamma correction - classic power-law transformation.
        gamma > 1 brightens dark regions; gamma < 1 darkens bright regions.
        """
        inv_gamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** inv_gamma) * 255
                         for i in range(256)]).astype("uint8")
        return cv2.LUT(image, table)

    @staticmethod
    def _msrcr(image: np.ndarray, *args, **kwargs) -> np.ndarray:
        """
        Multi-Scale Retinex with Color Restoration (MSRCR).
        One of the most effective methods for low-light enhancement.
        Uses Gaussian blur at multiple scales to estimate illumination.
        """
        img_float = image.astype(np.float32) + 1.0
        scales = [15, 80, 250]
        retinex = np.zeros_like(img_float)

        for sigma in scales:
            blur = cv2.GaussianBlur(img_float, (0, 0), sigma)
            retinex += np.log10(img_float) - np.log10(blur)

        retinex /= len(scales)

        # Color restoration
        img_sum = np.sum(img_float, axis=2, keepdims=True) + 1.0
        color_restoration = np.log10(125.0 * img_float) - np.log10(img_sum)

        msrcr = color_restoration * retinex
        msrcr = msrcr * 30.0

        # Normalize and clip
        for i in range(3):
            channel = msrcr[:, :, i]
            min_val, max_val = channel.min(), channel.max()
            if max_val > min_val:
                msrcr[:, :, i] = (channel - min_val) / (max_val - min_val) * 255.0

        msrcr = np.clip(msrcr, 0, 255).astype(np.uint8)
        return msrcr

    @staticmethod
    def _adaptive(image: np.ndarray, *args,
                  alpha: float = 1.3, beta: float = 40.0, **kwargs) -> np.ndarray:
        """
        Adaptive brightness and contrast enhancement.
        Uses convertScaleAbs: dst = alpha * src + beta
        """
        return cv2.convertScaleAbs(image, alpha=alpha, beta=beta)

    @staticmethod
    def _histogram_equalization(image: np.ndarray, *args, **kwargs) -> np.ndarray:
        """
        Simple histogram equalization on the V channel of HSV.
        Baseline method for comparison.
        """
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        v_eq = cv2.equalizeHist(v)
        hsv_eq = cv2.merge([h, s, v_eq])
        return cv2.cvtColor(hsv_eq, cv2.COLOR_HSV2BGR)

    @staticmethod
    def auto_adjust(image: np.ndarray) -> Tuple[float, float]:
        """
        Automatically estimate good alpha/beta values based on image statistics.
        Returns (alpha, beta) for adaptive enhancement.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        mean_val = gray.mean()
        if mean_val < 50:
            return 1.8, 60.0
        elif mean_val < 80:
            return 1.5, 45.0
        elif mean_val < 120:
            return 1.3, 30.0
        else:
            return 1.1, 10.0
