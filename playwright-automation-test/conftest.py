import os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import mkdtemp
from typing import TYPE_CHECKING

import allure
from utils.config_loader import load_config
# Import fixtures to ensure they are registered
from fixtures.report_fixture import (
    ARTIFACT_ROOT,
    save_screenshot,
    test_directory,
)
from fixtures.browser_fixture import *
from fixtures.har_fixture import har_context

if TYPE_CHECKING:
    from xdist.workermanage import WorkerController

logger = logging.getLogger(__name__)


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    """Select artifact paths before pytest configures file logging."""
    output = config.rootpath / "output"
    worker = getattr(config, "workerinput", None)

    if worker is not None:
        artifact_root = Path(worker["artifact_root"])
    elif os.getenv("CI") or os.getenv("JENKINS_URL"):
        artifact_root = output
    else:
        runs = output / "runs"
        runs.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        artifact_root = Path(mkdtemp(prefix=f"{stamp}-", dir=runs))

    config.stash[ARTIFACT_ROOT] = artifact_root
    if config.getoption("log_file") is None:
        log_name = f'{worker["workerid"]}.log' if worker else "test.log"
        config.option.log_file = str(artifact_root / "logs" / log_name)


@pytest.hookimpl(optionalhook=True)
def pytest_configure_node(node: "WorkerController") -> None:
    """Send the controller's artifact directory to an xdist worker."""
    node.workerinput["artifact_root"] = str(node.config.stash[ARTIFACT_ROOT])


def pytest_addoption(parser):
    """
    添加命令行参数，用于指定环境配置名称
    通过命令行--env 参数传入，默认为 "default"
    例如：pytest --env=staging
    该参数在pytest.ini中添加了
    """
    parser.addoption(
        "--env",
        action="store",
        default="default",
        help="Environment config name"
    )


@pytest.fixture(scope="session")
def config(pytestconfig):
    """加载当前运行环境配置"""
    logger.info("load config")
    env = pytestconfig.getoption("--env") or "default"
    return load_config(env)


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    """
    测试失败时将截图和页面源代码保存在本次尝试的产物目录中。
    并将其附加到 Allure 报告中
    生成的文件命名为 {测试用例名称}.png 和 {测试用例名称}.html
    例如：test_login.png, test_login.html
    该钩子函数使用 pytest 的钩子机制实现
    """
    outcome = yield
    rep = outcome.get_result()

    # 将每个阶段的报告存储到 item 上，供 page fixture 判断失败用
    setattr(item, f"rep_{rep.when}", rep)

    # setup 阶段：通过时记录测试开始，其他情况直接返回
    if rep.when == "setup":
        if rep.passed:
            logger.info(f"=== TEST START: {item.name} ===")
        return

    # teardown 阶段：不做截图（page 已关闭），直接返回
    if rep.when == "teardown":
        return

    # 以下仅处理 call 阶段
    status = "PASSED" if rep.passed else "FAILED"
    logger.info(f"=== TEST END: {item.name} [{status}] ===")

    if rep.passed:
        logger.info("Test passed, no screenshot or page source need to be saved")
        return

    # call 阶段失败时执行截图
    logger.info("Test failed, capturing screenshot and page source for Allure report")
    # 获取 page fixture
    page = item.funcargs.get("page", None)
    test_directory = item.funcargs.get("test_directory")

    if not page or not test_directory:
        logger.warning("No page or test_directory fixture found; cannot capture screenshot or page source")
        return

    # Attach screenshot to Allure report
    screenshot_path = save_screenshot(page, test_directory, item.name)
    allure.attach.file(
        str(screenshot_path),
        name="Screenshot",
        attachment_type=allure.attachment_type.PNG,
    )

    # Save and attach page source to Allure report
    html_path = test_directory / f"{item.name}.html"
    html_path.write_text(page.content(), encoding="utf-8")
    allure.attach.file(
        str(html_path),
        name="Page Source",
        attachment_type=allure.attachment_type.HTML,
    )


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_teardown(item, nextitem):
    yield
    # Attach video to Allure report (if exists)
    logger.debug("Test teardown, checking for video attachment")
    video_path = getattr(item, "_video_path", None)
    if video_path and os.path.exists(video_path):
        logger.debug("Save video to Allure report")
        allure.attach.file(
            video_path,
            name="Video",
            attachment_type=allure.attachment_type.WEBM,
        )
