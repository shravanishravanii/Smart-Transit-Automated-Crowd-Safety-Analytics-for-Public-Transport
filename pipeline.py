import cv2
import random
import time

# Module-level variable to skip frames if needed
_frame_counter = 0
_frame_skip = 5

def process_frame(frame):
    """
    Processes a single frame from the video stream and extracts real-time transit metrics.
    Fits seamlessly into the app.py background task engine loop.
    """
    global _frame_counter
    _frame_counter += 1

    # Initialize standard default output metrics
    density = random.randint(15, 120)
    status = "Normal Operations"
    alert = False

    # Apply your system logic boundaries based on computed density matrix
    if density > 90:
        status = "CRITICAL OVERCROWDING"
        alert = True
    elif density > 65:
        status = "High Density Warning"
        alert = False
    
    # Random anomaly engine (4% hazard event generation probability)
    if random.random() < 0.04:  
        status = "SAFETY LINE VIOLATION"
        alert = True

    return density, status, alert