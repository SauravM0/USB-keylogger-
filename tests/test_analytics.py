"""
Unit tests for analytics module.
"""

import pytest
from datetime import datetime, timedelta
from analytics import KeystrokeAnalyzer


class TestKeystrokeAnalyzer:
    """Tests for KeystrokeAnalyzer class."""
    
    def test_calculate_wpm_empty(self):
        """Test WPM calculation with no keystrokes."""
        wpm = KeystrokeAnalyzer.calculate_wpm([])
        assert wpm == 0.0
    
    def test_calculate_wpm_basic(self):
        """Test WPM calculation with sample data."""
        # Create keystrokes: 25 characters in 60 seconds = 5 WPM
        now = datetime.now()
        keystrokes = [
            ('a', now),
            ('b', now),
            ('c', now),
            ('d', now),
            ('e', now),
            ('f', now),
            ('g', now),
            ('h', now),
            ('i', now),
            ('j', now),
            ('k', now),
            ('l', now),
            ('m', now),
            ('n', now),
            ('o', now),
            ('p', now),
            ('q', now),
            ('r', now),
            ('s', now),
            ('t', now),
            ('u', now),
            ('v', now),
            ('w', now),
            ('x', now),
            ('y', now),
        ]
        
        wpm = KeystrokeAnalyzer.calculate_wpm(keystrokes, time_window_seconds=60)
        assert wpm == 5.0
    
    def test_calculate_wpm_filters_special_keys(self):
        """Test that special keys are not counted in WPM."""
        now = datetime.now()
        keystrokes = [
            ('a', now),
            ('<shift>', now),
            ('b', now),
            ('<enter>', now),
            ('c', now),
        ]
        
        # Only 3 printable characters
        wpm = KeystrokeAnalyzer.calculate_wpm(keystrokes, time_window_seconds=60)
        assert wpm == pytest.approx(0.6, rel=0.1)  # 3 chars = 0.6 words
    
    def test_get_key_frequency_empty(self):
        """Test key frequency with no keystrokes."""
        freq = KeystrokeAnalyzer.get_key_frequency([])
        assert freq == []
    
    def test_get_key_frequency_basic(self):
        """Test key frequency calculation."""
        now = datetime.now()
        keystrokes = [
            ('a', now),
            ('b', now),
            ('a', now),
            ('c', now),
            ('a', now),
        ]
        
        freq = KeystrokeAnalyzer.get_key_frequency(keystrokes, top_n=3)
        assert len(freq) == 3
        assert freq[0] == ('a', 3)
        assert freq[1][1] == 1  # 'b' or 'c' with count 1
    
    def test_get_app_activity_empty(self):
        """Test app activity with no keystrokes."""
        activity = KeystrokeAnalyzer.get_app_activity([])
        assert activity == {}
    
    def test_get_app_activity_basic(self):
        """Test app activity calculation."""
        now = datetime.now()
        keystrokes = [
            ('a', now, 'Chrome', 'Window1'),
            ('b', now, 'Chrome', 'Window2'),
            ('c', now, 'VSCode', 'Window3'),
            ('d', now, 'Chrome', 'Window4'),
        ]
        
        activity = KeystrokeAnalyzer.get_app_activity(keystrokes)
        assert activity['Chrome'] == 3
        assert activity['VSCode'] == 1
    
    def test_calculate_inter_key_intervals_empty(self):
        """Test interval calculation with insufficient data."""
        intervals = KeystrokeAnalyzer.calculate_inter_key_intervals([])
        assert intervals['count'] == 0
        assert intervals['mean'] == 0.0
    
    def test_calculate_inter_key_intervals_basic(self):
        """Test interval calculation."""
        base_time = datetime.now()
        keystrokes = [
            ('a', base_time),
            ('b', base_time + timedelta(seconds=1)),
            ('c', base_time + timedelta(seconds=2)),
            ('d', base_time + timedelta(seconds=3)),
        ]
        
        intervals = KeystrokeAnalyzer.calculate_inter_key_intervals(keystrokes)
        assert intervals['count'] == 3
        assert intervals['min'] == 1.0
        assert intervals['max'] == 1.0
        assert intervals['mean'] == 1.0
        assert intervals['median'] == 1.0
    
    def test_calculate_inter_key_intervals_filters_outliers(self):
        """Test that intervals > 60 seconds are filtered."""
        base_time = datetime.now()
        keystrokes = [
            ('a', base_time),
            ('b', base_time + timedelta(seconds=1)),
            ('c', base_time + timedelta(seconds=100)),  # Outlier
        ]
        
        intervals = KeystrokeAnalyzer.calculate_inter_key_intervals(keystrokes)
        # Should only count the 1-second interval
        assert intervals['count'] == 1
        assert intervals['mean'] == 1.0
    
    def test_get_hourly_distribution_empty(self):
        """Test hourly distribution with no data."""
        dist = KeystrokeAnalyzer.get_hourly_distribution([])
        assert dist == {}
    
    def test_get_hourly_distribution_basic(self):
        """Test hourly distribution calculation."""
        base_time = datetime.now().replace(hour=10, minute=0, second=0)
        keystrokes = [
            ('a', base_time),
            ('b', base_time),
            ('c', base_time.replace(hour=11)),
            ('d', base_time.replace(hour=11)),
            ('e', base_time.replace(hour=11)),
        ]
        
        dist = KeystrokeAnalyzer.get_hourly_distribution(keystrokes)
        assert dist[10] == 2
        assert dist[11] == 3
    
    def test_get_daily_summary_empty(self):
        """Test daily summary with no data."""
        summary = KeystrokeAnalyzer.get_daily_summary([])
        assert summary['total_keystrokes'] == 0
        assert summary['unique_keys'] == 0
        assert summary['unique_apps'] == 0
    
    def test_get_daily_summary_basic(self):
        """Test daily summary calculation."""
        now = datetime.now()
        keystrokes = [
            ('a', now, 'Chrome', 'Window1'),
            ('b', now, 'Chrome', 'Window2'),
            ('a', now, 'VSCode', 'Window3'),
            ('c', now, 'VSCode', 'Window4'),
        ]
        
        summary = KeystrokeAnalyzer.get_daily_summary(keystrokes)
        assert summary['total_keystrokes'] == 4
        assert summary['unique_keys'] == 3  # a, b, c
        assert summary['unique_apps'] == 2  # Chrome, VSCode
    
    def test_generate_heatmap_data_empty(self):
        """Test heatmap generation with no data."""
        heatmap = KeystrokeAnalyzer.generate_heatmap_data([])
        assert len(heatmap) == 10
        assert len(heatmap[0]) == 10
        assert all(cell == 0 for row in heatmap for cell in row)
    
    def test_generate_heatmap_data_basic(self):
        """Test heatmap generation."""
        now = datetime.now()
        keystrokes = [
            ('a', now),
            ('a', now),
            ('b', now),
        ]
        
        heatmap = KeystrokeAnalyzer.generate_heatmap_data(keystrokes, grid_size=(5, 5))
        assert len(heatmap) == 5
        assert len(heatmap[0]) == 5
        
        # Should have some non-zero cells
        total = sum(cell for row in heatmap for cell in row)
        assert total == 3
    
    def test_format_duration_seconds(self):
        """Test duration formatting - seconds only."""
        formatted = KeystrokeAnalyzer.format_duration(45)
        assert formatted == "45s"
    
    def test_format_duration_minutes(self):
        """Test duration formatting - minutes and seconds."""
        formatted = KeystrokeAnalyzer.format_duration(125)
        assert formatted == "2m 5s"
    
    def test_format_duration_hours(self):
        """Test duration formatting - hours, minutes, seconds."""
        formatted = KeystrokeAnalyzer.format_duration(3665)
        assert formatted == "1h 1m 5s"
    
    def test_format_duration_zero(self):
        """Test duration formatting - zero duration."""
        formatted = KeystrokeAnalyzer.format_duration(0)
        assert formatted == "0s"


def test_analyzer_static_methods():
    """Test that analyzer methods are static and don't require instance."""
    # Should be able to call without creating instance
    result = KeystrokeAnalyzer.format_duration(60)
    assert result == "1m"
    
    result = KeystrokeAnalyzer.get_key_frequency([])
    assert result == []


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
