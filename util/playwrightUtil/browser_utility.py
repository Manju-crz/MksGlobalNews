import ctypes
import os
import sys
from datetime import datetime
from pathlib import Path

from playwright.sync_api import Video, sync_playwright
import time

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
FAILURE_SCREENSHOTS_FOLDER = os.path.join(
    PROJECT_ROOT,
    "Dumps_MaithiliNews",
    "FailureScreenshots",
)


def _get_primary_screen_resolution() -> tuple[int, int]:
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        raise OSError("Automatic screen resolution detection requires Windows")

    user32 = windll.user32
    width = user32.GetSystemMetrics(0)
    height = user32.GetSystemMetrics(1)
    if width <= 0 or height <= 0:
        raise RuntimeError(
            f"Unable to detect primary screen resolution: {width}x{height}"
        )
    return width, height


class BrowserUtility:

    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    @staticmethod
    def _timeout_until_deadline(
        deadline: float | None,
        maximum_timeout_ms: int = 60_000,
    ) -> int:
        if deadline is None:
            return maximum_timeout_ms
        remaining_ms = int((deadline - time.monotonic()) * 1000)
        return max(1, min(maximum_timeout_ms, remaining_ms))

    def capture_failure_screenshot(self) -> str | None:
        """Save the current page to the failure screenshots folder."""
        if self.page is None:
            print("Cannot capture failure screenshot: no browser page is available.")
            return None

        os.makedirs(FAILURE_SCREENSHOTS_FOLDER, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        screenshot_path = os.path.join(
            FAILURE_SCREENSHOTS_FOLDER,
            f"failure_{timestamp}.png",
        )
        self.page.screenshot(path=screenshot_path, full_page=True)
        print(f"Failure screenshot saved to {screenshot_path}")
        return screenshot_path

    def launch_browser(
        self,
        url,
        headless=False,
        browser_type="chromium",
        record_video_dir: str | os.PathLike[str] | None = None,
        deadline: float | None = None,
    ):
        try:
            self.playwright = sync_playwright().start()
            screen_width, screen_height = _get_primary_screen_resolution()
            video_directory = None
            if record_video_dir is not None:
                video_directory = os.fspath(record_video_dir)
                os.makedirs(video_directory, exist_ok=True)

            if browser_type.lower() in ["chromium", "chrome"]:
                launch_options = {
                    "headless": headless,
                    "args": [
                        "--start-maximized",
                        "--window-position=0,0",
                        f"--window-size={screen_width},{screen_height}",
                    ],
                }
                if deadline is not None:
                    launch_options["timeout"] = (
                        self._timeout_until_deadline(deadline)
                    )
                self.browser = self.playwright.chromium.launch(
                    **launch_options
                )

            elif browser_type.lower() == "firefox":
                launch_options = {"headless": headless}
                if deadline is not None:
                    launch_options["timeout"] = (
                        self._timeout_until_deadline(deadline)
                    )
                self.browser = self.playwright.firefox.launch(**launch_options)

            elif browser_type.lower() in ["webkit", "edge"]:
                launch_options = {"headless": headless}
                if deadline is not None:
                    launch_options["timeout"] = (
                        self._timeout_until_deadline(deadline)
                    )
                self.browser = self.playwright.webkit.launch(**launch_options)

            else:
                raise ValueError(
                    f"Unsupported browser type: {browser_type}"
                )

            if headless:
                if video_directory is None:
                    self.context = self.browser.new_context(
                        viewport={
                            "width": screen_width,
                            "height": screen_height,
                        }
                    )
                else:
                    self.context = self.browser.new_context(
                        viewport={
                            "width": screen_width,
                            "height": screen_height,
                        },
                        record_video_dir=video_directory,
                    )
            else:
                if video_directory is None:
                    self.context = self.browser.new_context(
                        viewport=None,
                        no_viewport=True
                    )
                else:
                    self.context = self.browser.new_context(
                        viewport=None,
                        no_viewport=True,
                        record_video_dir=video_directory,
                    )

            self.page = self.context.new_page()

            navigation_timeout = self._timeout_until_deadline(deadline)
            self.page.set_default_navigation_timeout(navigation_timeout)

            self.page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=navigation_timeout,
            )

            print(f"Browser launched successfully. Navigated to: {url}")
            print(f"Headless mode: {headless}")

            return self.page

        except Exception as e:
            print(f"Error launching browser: {str(e)}")
            raise


    def close_browser(self):
        if self.page:
            try:
                self.page.close()
                print("Browser page closed successfully")
            except Exception as e:
                print(f"Error closing browser page: {str(e)}")
        else:
            print("No browser page to close")

    def quit_browser(
        self,
        capture_failure: bool = True,
        video: Video | None = None,
    ) -> Path | None:
        recording_path = None
        if video is None and self.page is not None:
            video = self.page.video
        try:
            if (
                capture_failure
                and sys.exc_info()[0] is not None
                and self.page is not None
            ):
                try:
                    self.capture_failure_screenshot()
                except Exception as screenshot_error:
                    print(
                        "Error capturing failure screenshot: "
                        f"{screenshot_error}"
                    )

            if self.page:
                self.page.close()
            if self.context:
                self.context.close()
            if video is not None:
                recording_path = Path(video.path())
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()

            print("Browser quit successfully. All windows closed")
            self.page = None
            self.context = None
            self.browser = None
            self.playwright = None
            return recording_path

        except Exception as e:
            print(f"Error quitting browser: {str(e)}")
            if video is not None:
                if self.browser:
                    try:
                        self.browser.close()
                    except Exception as cleanup_error:
                        print(
                            "Error closing browser after recording failure: "
                            f"{cleanup_error}"
                        )
                if self.playwright:
                    try:
                        self.playwright.stop()
                    except Exception as cleanup_error:
                        print(
                            "Error stopping Playwright after recording failure: "
                            f"{cleanup_error}"
                        )
                self.page = None
                self.context = None
                self.browser = None
                self.playwright = None
                raise

    def refresh_page(self):
        if self.page:
            try:
                self.page.reload()
                print("Page refreshed successfully")
            except Exception as e:
                print(f"Error refreshing page: {str(e)}")
        else:
            print("No browser page available to refresh")

    def reload_page(self):
        if self.page:
            try:
                current_url = self.page.url
                self.page.goto(current_url)
                print(f"Page reloaded successfully: {current_url}")
            except Exception as e:
                print(f"Error reloading page: {str(e)}")
        else:
            print("No browser page available to reload")

    def navigate_to(self, url):
        if self.page:
            try:
                self.page.goto(url)
                print(f"Navigated to: {url}")
            except Exception as e:
                print(f"Error navigating to URL: {str(e)}")
        else:
            print("No browser page available for navigation")

    def go_back(self):
        if self.page:
            try:
                self.page.go_back()
                print("Navigated back to previous page")
            except Exception as e:
                print(f"Error navigating back: {str(e)}")
        else:
            print("No browser page available")

    def go_forward(self):
        if self.page:
            try:
                self.page.go_forward()
                print("Navigated forward to next page")
            except Exception as e:
                print(f"Error navigating forward: {str(e)}")
        else:
            print("No browser page available")

    def get_current_url(self):
        if self.page:
            try:
                current_url = self.page.url
                print(f"Current URL: {current_url}")
                return current_url
            except Exception as e:
                print(f"Error getting current URL: {str(e)}")
                return None
        else:
            print("No browser page available")
            return None

    def get_page_title(self):
        if self.page:
            try:
                title = self.page.title()
                print(f"Page title: {title}")
                return title
            except Exception as e:
                print(f"Error getting page title: {str(e)}")
                return None
        else:
            print("No browser page available")
            return None

    def maximize_window(self):
        if self.page:
            try:
                self.page.set_viewport_size({"width": 1920, "height": 1080})
                print("Browser window maximized")
            except Exception as e:
                print(f"Error maximizing window: {str(e)}")
        else:
            print("No browser page available")

    def minimize_window(self):
        if self.page:
            try:
                self.page.set_viewport_size({"width": 800, "height": 600})
                print("Browser window minimized")
            except Exception as e:
                print(f"Error minimizing window: {str(e)}")
        else:
            print("No browser page available")

    def set_window_size(self, width, height):
        if self.page:
            try:
                self.page.set_viewport_size({"width": width, "height": height})
                print(f"Window size set to {width}x{height}")
            except Exception as e:
                print(f"Error setting window size: {str(e)}")
        else:
            print("No browser page available")

    def take_screenshot(self, filename):
        if self.page:
            try:
                self.page.screenshot(path=filename)
                print(f"Screenshot saved as: {filename}")
                return True
            except Exception as e:
                print(f"Error taking screenshot: {str(e)}")
                return False
        else:
            print("No browser page available")
            return False

    def clear_cookies(self):
        if self.context:
            try:
                self.context.clear_cookies()
                print("All cookies cleared successfully")
            except Exception as e:
                print(f"Error clearing cookies: {str(e)}")
        else:
            print("No browser context available")

    def execute_script(self, script):
        if self.page:
            try:
                result = self.page.evaluate(script)
                print("JavaScript executed successfully")
                return result
            except Exception as e:
                print(f"Error executing script: {str(e)}")
                return None
        else:
            print("No browser page available")
            return None

    def switch_to_new_window(self):
        if self.context:
            try:
                pages = self.context.pages
                if len(pages) > 1:
                    self.page = pages[-1]
                    print("Switched to new window")
                else:
                    print("No new window available to switch")
            except Exception as e:
                print(f"Error switching window: {str(e)}")
        else:
            print("No browser context available")

    def switch_to_default_window(self):
        if self.context:
            try:
                pages = self.context.pages
                self.page = pages[0]
                print("Switched to default window")
            except Exception as e:
                print(f"Error switching to default window: {str(e)}")
        else:
            print("No browser context available")


if __name__ == "__main__":
    browser = BrowserUtility()

    url = input("Enter URL to launch: ").strip()
    if not url:
        url = "https://www.google.com"
        print(f"No URL provided. Using default: {url}")

    headless_input = input("Run in headless mode? (yes/no): ").strip().lower()
    headless = headless_input in ['yes', 'y', 'true', '1']

    browser_type = input(
        "Enter browser type (chrome/firefox/edge) [default: chrome]: "
    ).strip().lower()

    if not browser_type:
        browser_type = "chrome"

    try:
        browser.launch_browser(
            url=url,
            headless=headless,
            browser_type=browser_type
        )

        time.sleep(2)
        browser.get_page_title()
        browser.get_current_url()

        time.sleep(3)

        browser.quit_browser()

    except Exception as e:
        print(f"Error in main execution: {str(e)}")
        browser.quit_browser()