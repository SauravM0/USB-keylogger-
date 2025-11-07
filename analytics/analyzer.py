"""
Analytics module for keystroke analysis.
Provides WPM calculation, key frequency, and activity patterns.
"""

from typing import Dict, List, Tuple
from datetime import datetime, timedelta
from collections import Counter, defaultdict
import statistics


class KeystrokeAnalyzer:
    """Analyzes keystroke patterns and generates insights."""
    
    @staticmethod
    def calculate_wpm(keystrokes: List[tuple], time_window_seconds: int = 60) -> float:
        """
        Calculate words per minute (WPM) estimate.
        Assumes average word length of 5 characters.
        
        Args:
            keystrokes: List of (key, timestamp) tuples
            time_window_seconds: Time window for calculation
            
        Returns:
            WPM estimate
        """
        if not keystrokes:
            return 0.0
        
        # Filter to recent keystrokes in time window
        cutoff_time = datetime.now() - timedelta(seconds=time_window_seconds)
        recent_keys = [k for k in keystrokes 
                       if isinstance(k[1], datetime) and k[1] > cutoff_time]
        
        if not recent_keys:
            return 0.0
        
        # Count printable characters (exclude special keys)
        char_count = sum(1 for k in recent_keys 
                        if len(k[0]) == 1 and k[0].isprintable())
        
        # Calculate WPM (5 chars = 1 word)
        words = char_count / 5.0
        minutes = time_window_seconds / 60.0
        wpm = words / minutes if minutes > 0 else 0.0
        
        return round(wpm, 1)
    
    @staticmethod
    def get_key_frequency(keystrokes: List[tuple], top_n: int = 20) -> List[Tuple[str, int]]:
        """
        Get most frequently pressed keys.
        
        Args:
            keystrokes: List of (key, timestamp) tuples
            top_n: Number of top keys to return
            
        Returns:
            List of (key, count) tuples sorted by frequency
        """
        if not keystrokes:
            return []
        
        # Count key frequencies
        key_counter = Counter(k[0] for k in keystrokes)
        
        # Return top N
        return key_counter.most_common(top_n)
    
    @staticmethod
    def get_app_activity(keystrokes: List[tuple]) -> Dict[str, int]:
        """
        Get keystroke counts per application.
        
        Args:
            keystrokes: List of (key, timestamp, app_name, window_title) tuples
            
        Returns:
            Dictionary mapping app_name to keystroke count
        """
        if not keystrokes:
            return {}
        
        app_counts = defaultdict(int)
        
        for keystroke in keystrokes:
            if len(keystroke) >= 3:
                app_name = keystroke[2] if keystroke[2] else "Unknown"
                app_counts[app_name] += 1
        
        return dict(sorted(app_counts.items(), key=lambda x: x[1], reverse=True))
    
    @staticmethod
    def calculate_inter_key_intervals(keystrokes: List[tuple]) -> Dict[str, float]:
        """
        Calculate inter-key interval statistics.
        
        Args:
            keystrokes: List of (key, timestamp) tuples
            
        Returns:
            Dictionary with min, max, mean, median intervals in seconds
        """
        if len(keystrokes) < 2:
            return {
                'min': 0.0,
                'max': 0.0,
                'mean': 0.0,
                'median': 0.0,
                'count': 0
            }
        
        intervals = []
        for i in range(1, len(keystrokes)):
            if isinstance(keystrokes[i][1], datetime) and isinstance(keystrokes[i-1][1], datetime):
                interval = (keystrokes[i][1] - keystrokes[i-1][1]).total_seconds()
                # Filter out unreasonable intervals (> 60 seconds)
                if 0 < interval < 60:
                    intervals.append(interval)
        
        if not intervals:
            return {
                'min': 0.0,
                'max': 0.0,
                'mean': 0.0,
                'median': 0.0,
                'count': 0
            }
        
        return {
            'min': round(min(intervals), 3),
            'max': round(max(intervals), 3),
            'mean': round(statistics.mean(intervals), 3),
            'median': round(statistics.median(intervals), 3),
            'count': len(intervals)
        }
    
    @staticmethod
    def get_hourly_distribution(keystrokes: List[tuple]) -> Dict[int, int]:
        """
        Get keystroke distribution by hour of day.
        
        Args:
            keystrokes: List of (key, timestamp) tuples
            
        Returns:
            Dictionary mapping hour (0-23) to keystroke count
        """
        hourly_counts = defaultdict(int)
        
        for keystroke in keystrokes:
            if len(keystroke) >= 2 and isinstance(keystroke[1], datetime):
                hour = keystroke[1].hour
                hourly_counts[hour] += 1
        
        return dict(sorted(hourly_counts.items()))
    
    @staticmethod
    def get_daily_summary(keystrokes: List[tuple]) -> Dict[str, any]:
        """
        Get comprehensive daily summary.
        
        Args:
            keystrokes: List of (key, timestamp, app_name, window_title) tuples
            
        Returns:
            Dictionary with summary statistics
        """
        if not keystrokes:
            return {
                'total_keystrokes': 0,
                'unique_keys': 0,
                'unique_apps': 0,
                'wpm_estimate': 0.0,
                'active_hours': []
            }
        
        # Basic counts
        total = len(keystrokes)
        unique_keys = len(set(k[0] for k in keystrokes))
        
        # Unique apps
        apps = set()
        for k in keystrokes:
            if len(k) >= 3 and k[2]:
                apps.add(k[2])
        
        # WPM estimate
        wpm = KeystrokeAnalyzer.calculate_wpm(keystrokes, time_window_seconds=3600)
        
        # Active hours
        hours = set()
        for k in keystrokes:
            if len(k) >= 2 and isinstance(k[1], datetime):
                hours.add(k[1].hour)
        
        return {
            'total_keystrokes': total,
            'unique_keys': unique_keys,
            'unique_apps': len(apps),
            'wpm_estimate': wpm,
            'active_hours': sorted(list(hours))
        }
    
    @staticmethod
    def generate_heatmap_data(keystrokes: List[tuple], grid_size: Tuple[int, int] = (10, 10)) -> List[List[int]]:
        """
        Generate simple heatmap data for key frequency visualization.
        Maps keys to grid positions based on key code hash.
        
        Args:
            keystrokes: List of (key, timestamp) tuples
            grid_size: Tuple of (rows, cols) for heatmap grid
            
        Returns:
            2D list representing heatmap intensities
        """
        rows, cols = grid_size
        heatmap = [[0 for _ in range(cols)] for _ in range(rows)]
        
        # Map each key to a grid position using hash
        for keystroke in keystrokes:
            key = keystroke[0]
            if key and len(key) > 0:
                # Use hash to distribute keys across grid
                key_hash = hash(key)
                row = abs(key_hash) % rows
                col = abs(key_hash // rows) % cols
                heatmap[row][col] += 1
        
        return heatmap
    
    @staticmethod
    def format_duration(seconds: float) -> str:
        """
        Format duration in human-readable format.
        
        Args:
            seconds: Duration in seconds
            
        Returns:
            Formatted string (e.g., "2h 15m 30s")
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        parts = []
        if hours > 0:
            parts.append(f"{hours}h")
        if minutes > 0:
            parts.append(f"{minutes}m")
        if secs > 0 or not parts:
            parts.append(f"{secs}s")
        
        return " ".join(parts)
