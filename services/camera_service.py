"""
Camera Access Service — PC Webcam Control

Features:
1. Webcam capture (single frame + continuous)
2. Face detection (basic OpenCV or fallback)
3. Mood analysis from facial expression
4. Screen capture integration
5. Multi-camera detection
6. Browser camera fallback
"""

import subprocess
import time
import base64
import json
import os
import sys
from typing import Dict, Optional, List
from pathlib import Path
from datetime import datetime


class CameraService:
    """
    PC Camera access for Stonic AI.
    Captures webcam frames and analyzes facial expressions.
    Supports multiple cameras and browser fallback.
    """

    def __init__(self):
        self._active = False
        self._last_capture_time = 0
        self._capture_interval = 2.0  # seconds between captures
        self._last_frame_b64 = None
        self._last_mood = "unknown"
        self._face_count = 0
        self._camera_index = 0
        self._available_cameras = []
        self._browser_mode = False
        self._config_path = Path(__file__).parent.parent / "data" / "camera_config.json"
        self._load_config()
        self._detect_cameras()

    def _load_config(self):
        """Load camera config."""
        try:
            if self._config_path.exists():
                with open(self._config_path) as f:
                    config = json.load(f)
                    self._camera_index = config.get("camera_index", 0)
                    self._capture_interval = config.get("capture_interval", 2.0)
                    self._browser_mode = config.get("browser_mode", False)
        except Exception:
            pass

    def _save_config(self):
        """Save camera config."""
        try:
            self._config_path.parent.mkdir(exist_ok=True)
            with open(self._config_path, "w") as f:
                json.dump({
                    "camera_index": self._camera_index,
                    "capture_interval": self._capture_interval,
                    "browser_mode": self._browser_mode,
                }, f, indent=2)
        except Exception:
            pass

    def _detect_cameras(self):
        """Detect all available cameras."""
        self._available_cameras = []
        
        try:
            import cv2
            
            # Try camera indices 0-4
            for i in range(5):
                try:
                    cap = cv2.VideoCapture(i)
                    if cap.isOpened():
                        # Read a test frame
                        ret, frame = cap.read()
                        if ret and frame is not None:
                            self._available_cameras.append({
                                "index": i,
                                "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                                "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                                "fps": cap.get(cv2.CAP_PROP_FPS)
                            })
                        cap.release()
                        break  # Stop after first working camera
                except Exception:
                    pass
        except ImportError:
            # OpenCV not available, check device files
            for i in range(5):
                if os.path.exists(f"/dev/video{i}"):
                    self._available_cameras.append({
                        "index": i,
                        "width": 640,
                        "height": 480,
                        "fps": 30
                    })
        
        # If no camera found via OpenCV, check device files
        if not self._available_cameras:
            for i in range(5):
                if os.path.exists(f"/dev/video{i}"):
                    self._available_cameras.append({
                        "index": i,
                        "width": 640,
                        "height": 480,
                        "fps": 30
                    })
        
        print(f"Detected {len(self._available_cameras)} camera(s): {self._available_cameras}")
        return self._available_cameras

    def is_available(self) -> bool:
        """Check if camera is available."""
        # Check if we have any detected cameras
        if self._available_cameras:
            return True
        
        # Try to detect again
        self._detect_cameras()
        return len(self._available_cameras) > 0

    def get_available_cameras(self) -> List[Dict]:
        """Get list of all available cameras."""
        self._detect_cameras()
        return self._available_cameras

    def capture_frame(self) -> Dict:
        """Capture a single frame from webcam."""
        # If in browser mode, return instructions
        if self._browser_mode:
            return {
                "success": False, 
                "output": "Browser camera mode - use browser camera API",
                "browser_mode": True
            }
        
        try:
            import cv2
            
            # Try the configured camera first
            cameras_to_try = [self._camera_index]
            
            # Add other available cameras as fallback
            for cam in self._available_cameras:
                if cam["index"] not in cameras_to_try:
                    cameras_to_try.append(cam["index"])
            
            for cam_index in cameras_to_try:
                try:
                    cap = cv2.VideoCapture(cam_index)
                    if not cap.isOpened():
                        continue
                    
                    ret, frame = cap.read()
                    cap.release()
                    
                    if ret and frame is not None:
                        # Success! Update the working camera index
                        if cam_index != self._camera_index:
                            self._camera_index = cam_index
                            self._save_config()
                            print(f"Switched to camera index {cam_index}")
                        
                        # Encode to base64
                        _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                        b64 = base64.b64encode(buffer).decode("utf-8")
                        
                        self._last_frame_b64 = b64
                        self._last_capture_time = time.time()
                        
                        # Get frame info
                        height, width = frame.shape[:2]
                        
                        return {
                            "success": True,
                            "frame": f"data:image/jpeg;base64,{b64}",
                            "width": width,
                            "height": height,
                            "camera_index": cam_index,
                            "timestamp": datetime.now().isoformat(),
                        }
                except Exception as e:
                    print(f"Camera {cam_index} error: {e}")
                    continue
            
            # No camera worked
            return {
                "success": False, 
                "output": "No camera available. Try browser camera mode.",
                "available_cameras": self._available_cameras
            }
            
        except ImportError:
            return {
                "success": False, 
                "output": "OpenCV not installed. Run: pip install opencv-python",
                "fix_command": "pip install opencv-python"
            }
        except Exception as e:
            return {"success": False, "output": str(e)}

    def capture_from_browser(self, image_data: str) -> Dict:
        """Capture frame from browser camera (base64 image)."""
        try:
            # Remove data URL prefix if present
            if "," in image_data:
                image_data = image_data.split(",")[1]
            
            # Store the frame
            self._last_frame_b64 = image_data
            self._last_capture_time = time.time()
            self._browser_mode = True
            self._save_config()
            
            return {
                "success": True,
                "frame": f"data:image/jpeg;base64,{image_data}",
                "source": "browser",
                "timestamp": datetime.now().isoformat(),
            }
        except Exception as e:
            return {"success": False, "output": str(e)}

    def capture_for_analysis(self) -> Dict:
        """Capture frame specifically for Stonic analysis."""
        result = self.capture_frame()
        if result["success"]:
            result["analyzable"] = True
            result["suggestion"] = "Send this frame to Gemini for mood/face analysis"
        return result

    def detect_faces(self) -> Dict:
        """Detect faces in latest captured frame."""
        if not self._last_frame_b64:
            return {"success": False, "output": "No frame captured yet"}

        try:
            import cv2
            import numpy as np

            # Decode base64
            img_data = base64.b64decode(self._last_frame_b64)
            nparr = np.frombuffer(img_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            if frame is None:
                return {"success": False, "output": "Failed to decode frame"}

            # Load Haar cascade for face detection
            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            face_cascade = cv2.CascadeClassifier(cascade_path)

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)

            self._face_count = len(faces)

            face_info = []
            for (x, y, w, h) in faces:
                face_info.append({
                    "x": int(x),
                    "y": int(y),
                    "width": int(w),
                    "height": int(h),
                })

            return {
                "success": True,
                "face_count": len(faces),
                "faces": face_info,
            }
        except ImportError:
            return {"success": False, "output": "OpenCV not installed"}
        except Exception as e:
            return {"success": False, "output": str(e)}

    def get_camera_info(self) -> Dict:
        """Get camera device info."""
        try:
            import cv2
            cap = cv2.VideoCapture(self._camera_index)
            if cap.isOpened():
                info = {
                    "available": True,
                    "index": self._camera_index,
                    "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                    "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                    "fps": cap.get(cv2.CAP_PROP_FPS),
                    "available_cameras": self._available_cameras,
                    "browser_mode": self._browser_mode,
                }
                cap.release()
                return info
        except ImportError:
            pass

        return {
            "available": False, 
            "index": self._camera_index,
            "available_cameras": self._available_cameras,
            "browser_mode": self._browser_mode,
        }

    def set_camera(self, index: int) -> Dict:
        """Switch camera device."""
        self._camera_index = index
        self._browser_mode = False
        self._save_config()
        return {"success": True, "camera_index": index}

    def set_browser_mode(self, enabled: bool) -> Dict:
        """Toggle browser camera mode."""
        self._browser_mode = enabled
        self._save_config()
        return {"success": True, "browser_mode": enabled}

    def get_status(self) -> Dict:
        """Get camera service status."""
        return {
            "available": self.is_available(),
            "active": self._active,
            "camera_index": self._camera_index,
            "last_capture": self._last_capture_time,
            "last_mood": self._last_mood,
            "face_count": self._face_count,
            "has_frame": self._last_frame_b64 is not None,
            "available_cameras": self._available_cameras,
            "browser_mode": self._browser_mode,
        }


# Singleton instance
camera_service = CameraService()
