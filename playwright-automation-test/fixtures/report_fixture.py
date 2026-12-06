import logging
from pathlib import Path
from tempfile import mkdtemp

import pytest

logger = logging.getLogger(__name__)
ARTIFACT_ROOT = pytest.StashKey[Path]()


def save_screenshot(page, test_directory, filename="final-screenshot"):
    """
    截图并记录日志
    :param page: 当前页面对象
    :param test_directory: 测试目录
    :param filename: 截图文件名
    :return: 截图文件路径
    例如：test_results/2023-10-05-1/final-screenshot.png
    """
    screenshot_path = test_directory / f"{filename}.png"
    page.screenshot(path=str(screenshot_path))
    logger.debug(f"Screenshot saved at {screenshot_path}")
    return screenshot_path


@pytest.fixture
def test_directory(request: pytest.FixtureRequest) -> Path:
    """Allocate an independent directory for this test attempt."""
    screenshots = request.config.stash[ARTIFACT_ROOT] / "screenshots"
    screenshots.mkdir(parents=True, exist_ok=True)
    return Path(mkdtemp(prefix="attempt-", dir=screenshots))
