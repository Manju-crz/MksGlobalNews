import os
import json
import math

# Get project root relative to this file
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class ConfigUtil:
    """Utility class for reading configuration settings"""

    @staticmethod
    def get_app_config():
        """Read the root Config.json settings."""
        config_path = os.path.join(PROJECT_ROOT, "Config.json")
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"Error reading config file {config_path}: {e}")
            return {}

        if not isinstance(config, dict):
            print(f"Invalid config format in {config_path}; expected an object.")
            return {}
        return config

    @staticmethod
    def get_scraper_config():
        """
        Read scraper configuration from config.json file.

        Returns:
            dict: Configuration dictionary with scraper settings
        """
        try:
            config_path = os.path.join(PROJECT_ROOT, "data", "config.json")

            if not os.path.exists(config_path):
                print(f"Config file not found: {config_path}")
                # Return default configuration
                return {
                    "scraper_settings": {
                        "time_limit_hours": 6,
                        "include_minutes_ago": True
                    }
                }

            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)

            return config

        except Exception as e:
            print(f"Error reading config file: {str(e)}")
            # Return default configuration on error
            return {
                "scraper_settings": {
                    "time_limit_hours": 6,
                    "include_minutes_ago": True
                }
            }

    @staticmethod
    def get_time_limit_hours():
        """
        Get the time limit in hours for filtering recent news.

        Returns:
            int: Time limit in hours (default: 6)
        """
        time_limit_hours = ConfigUtil.get_app_config().get(
            "LastHoursRequired",
            6,
        )
        if (
            isinstance(time_limit_hours, bool)
            or not isinstance(time_limit_hours, int)
            or time_limit_hours <= 0
        ):
            print(
                "Invalid LastHoursRequired in Config.json; "
                "using default of 6 hours."
            )
            return 6
        return time_limit_hours

    @staticmethod
    def get_scraping_websites():
        """Get per-source enablement settings from Config.json."""
        websites = ConfigUtil.get_app_config().get("ScrapingWebsites", {})
        if not isinstance(websites, dict):
            print("Invalid ScrapingWebsites setting; all sources remain enabled.")
            return {}
        return websites

    @staticmethod
    def get_minimum_headline_similarity_percent():
        """Get the minimum headline similarity percentage from Config.json."""
        threshold = ConfigUtil.get_app_config().get(
            "MinimumHeadlineSimilarityPercent",
            80,
        )
        if (
            isinstance(threshold, bool)
            or not isinstance(threshold, (int, float))
            or not 0 <= threshold <= 100
        ):
            print(
                "Invalid MinimumHeadlineSimilarityPercent in Config.json; "
                "using default of 80%."
            )
            return 80.0
        return float(threshold)

    @staticmethod
    def should_include_minutes_ago():
        """
        Check if minutes-ago articles should be included.

        Returns:
            bool: True if minutes-ago should be included (default: True)
        """
        config = ConfigUtil.get_scraper_config()
        return config.get("scraper_settings", {}).get("include_minutes_ago", True)

    @staticmethod
    def get_metadata_timeout_seconds():
        """Get the Playwright metadata lookup timeout in seconds."""
        config = ConfigUtil.get_scraper_config()
        timeout = ConfigUtil.get_app_config().get("MetadataTimeoutSeconds")
        if timeout is None:
            timeout = config.get("scraper_settings", {}).get(
                "metadata_timeout_seconds"
            )

        try:
            timeout = float(timeout)
        except (TypeError, ValueError):
            timeout = 2.0

        return timeout if timeout > 0 else 2.0

    @staticmethod
    def get_image_preview_wait_seconds() -> float:
        """Get the configured delay after opening an image preview."""
        wait_seconds = ConfigUtil.get_app_config().get(
            "ImagePreviewWaitSeconds"
        )
        if isinstance(wait_seconds, bool) or not isinstance(
            wait_seconds, (int, float)
        ):
            raise ValueError(
                "ImagePreviewWaitSeconds must be configured as a non-negative number "
                "in Config.json"
            )

        try:
            wait_seconds = float(wait_seconds)
        except OverflowError as error:
            raise ValueError(
                "ImagePreviewWaitSeconds must be a finite number "
                "in Config.json"
            ) from error

        if not math.isfinite(wait_seconds) or wait_seconds < 0:
            raise ValueError(
                "ImagePreviewWaitSeconds must be a non-negative finite "
                "number in Config.json"
            )
        return wait_seconds

    @staticmethod
    def get_duckduckgo_max_search_chars() -> int:
        """Get the maximum number of characters typed into DuckDuckGo search."""
        max_chars = ConfigUtil.get_app_config().get("DuckDuckGoMaxSearchChars")
        if isinstance(max_chars, bool) or not isinstance(max_chars, int) or max_chars <= 0:
            raise ValueError(
                "DuckDuckGoMaxSearchChars must be configured as a positive "
                "integer in Config.json"
            )
        return max_chars

    @staticmethod
    def get_max_recording_minutes() -> float:
        """Get the maximum recording duration per record in minutes."""
        minutes = ConfigUtil.get_app_config().get("MaxRecordingMinutes")
        message = (
            "MaxRecordingMinutes must be a positive finite number "
            "in Config.json"
        )
        if isinstance(minutes, bool) or not isinstance(minutes, (int, float)):
            raise ValueError(message)
        try:
            minutes = float(minutes)
        except OverflowError as error:
            raise ValueError(message) from error
        if minutes <= 0 or not math.isfinite(minutes * 60):
            raise ValueError(message)
        return minutes


if __name__ == "__main__":
    # Test the configuration utility
    print("=== ConfigUtil Test ===")
    print(f"Project root: {PROJECT_ROOT}")
    config = ConfigUtil.get_scraper_config()
    print(f"Full config: {config}")
    print(f"Time limit hours: {ConfigUtil.get_time_limit_hours()}")
    print(f"Include minutes ago: {ConfigUtil.should_include_minutes_ago()}")