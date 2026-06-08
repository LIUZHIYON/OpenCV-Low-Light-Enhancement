"""
Video Processor for Low-Light Enhancement.
Processes video files frame by frame using the selected enhancement method.
"""
import cv2
import numpy as np
import os
import uuid
from typing import Generator, Tuple, Optional
from .enhancer import LowLightEnhancer


class VideoProcessor:
    """Process low-light videos frame by frame using OpenCV methods."""

    def __init__(self, enhancer: Optional[LowLightEnhancer] = None):
        self.enhancer = enhancer or LowLightEnhancer()

    def process(self, input_path: str, output_path: str,
                method: str = "clahe", start_frame: int = 0,
                max_frames: Optional[int] = None,
                clip_limit: float = 3.0, tile_grid_size: int = 8,
                gamma: float = 1.5, alpha: float = 1.3, beta: float = 40.0,
                progress_callback=None) -> str:
        """
        Process a video file, enhancing each frame.

        Args:
            input_path: Path to input video file
            output_path: Path for output processed video
            method: Enhancement method name
            start_frame: Frame to start from
            max_frames: Maximum frames to process (None = all)
            progress_callback: Optional callback(current_frame, total_frames)
            clip_limit, tile_grid_size, gamma, alpha, beta: Enhancement params

        Returns:
            Path to the processed video file
        """
        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {input_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        if total_frames <= 0:
            total_frames = 1

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

        frame_idx = 0
        processed_count = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx >= start_frame:
                enhanced = self.enhancer.enhance(
                    frame, method=method,
                    clip_limit=clip_limit, tile_grid_size=tile_grid_size,
                    gamma=gamma, alpha=alpha, beta=beta
                )
                out.write(enhanced)
                processed_count += 1

                if progress_callback:
                    progress_callback(processed_count, total_frames)

            frame_idx += 1
            if max_frames and processed_count >= max_frames:
                break

        cap.release()
        out.release()
        return output_path

    def process_frame(self, frame: np.ndarray, method: str = "clahe",
                      **kwargs) -> np.ndarray:
        """Process a single video frame."""
        return self.enhancer.enhance(frame, method=method, **kwargs)

    @staticmethod
    def get_video_info(video_path: str) -> dict:
        """Get metadata for a video file."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {}
        info = {
            "fps": cap.get(cv2.CAP_PROP_FPS),
            "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            "total_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            "duration": cap.get(cv2.CAP_PROP_FRAME_COUNT) / max(cap.get(cv2.CAP_PROP_FPS), 1.0),
        }
        cap.release()
        return info

    @staticmethod
    def extract_frame(video_path: str, frame_num: int = 0) -> Optional[np.ndarray]:
        """Extract a specific frame from a video as a preview image."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
        ret, frame = cap.read()
        cap.release()
        return frame if ret else None
