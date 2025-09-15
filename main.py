import os
from typing import List

import psutil
from fastapi import BackgroundTasks, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi_restful.tasks import repeat_every

from configs import config_loader
from internal import (
    periodic_task,
    qt_task,
    remove_expired_unscheduled_series_game_extra_bookings,
    send_reminder_notification_fo_series_match,
)
from log import logger as p_logger
from routers import (
    account,
    activity,
    book_court,
    chat_channels,
    coach,
    court,
    credit,
    credit_package,
    description,
    discount_code,
    division,
    event_logs,
    follower,
    forgot,
    global_search,
    guest_user,
    info,
    league,
    location,
    login,
    logout,
    match,
    member,
    membership,
    news,
    notification,
    permission,
    player,
    player_activity,
    player_booking,
    player_club_info,
    player_membership,
    price,
    price_list,
    reward,
    season,
    series_games_match,
    signup,
    slot,
    staff,
    statistics,
    team,
    tournament,
    training,
    verify,
)
from utils import raise_non_http_exception

allow_all = ["*"]
allow_all_origin = [
    "*",
    "localhost",
    "netlify.app",
    "netlify.com",
]


app = FastAPI(debug=True, title="Padelmates")


# app.add_middleware(RequestMiddleware)

# Enabling CORS permissions
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_all_origin,
    allow_credentials=True,
    allow_methods=allow_all,
    allow_headers=allow_all,
)


# Default Router
@app.get("/")
async def root():
    return {
        "message": "Welcome to the Backend API for PadelMates - Developed by Neovotech",
        "docs": "http://52.49.254.249/docs",
    }


# Authentication Routers
tag: List = ["Authentication"]
app.include_router(router=signup.router, prefix="/signup", tags=tag)
app.include_router(router=login.router, prefix="/login", tags=tag)
app.include_router(router=logout.router, prefix="/logout", tags=tag)
app.include_router(router=forgot.router, prefix="/forgot", tags=tag)
app.include_router(router=permission.router, prefix="/permission", tags=tag)
app.include_router(router=location.router, prefix="/location", tags=tag)

# Home
# Home / Activity
prefix = "/home/activity"
tag = ["Home / Activity"]
app.include_router(router=activity.router, prefix=prefix, tags=tag)

# Home / Activity / Book Court
prefix = "/home/activity/book_court"
tag = ["Home / Activity / Book Court"]
app.include_router(router=book_court.router, prefix=prefix, tags=tag)

# Home / Activity / Match
prefix = "/home/activity/match"
tag = ["Home / Activity / Match"]
app.include_router(router=match.router, prefix=prefix, tags=tag)

# Home / Training
prefix = "/home/activity/training"
tag = ["Home / Activity / Training"]
app.include_router(router=training.router, prefix=prefix, tags=tag)

# Home / Tournament
prefix = "/home/activity/tournament"
tag = ["Home / Activity / Tournament"]
app.include_router(router=tournament.router, prefix=prefix, tags=tag)

# Home / Description
prefix = "/home/activity/description"
tag = ["Home / Activity / Description"]
app.include_router(router=description.router, prefix=prefix, tags=tag)

# Home / Series Games
prefix = "/home/seriesgames/league"
tag = ["Home / Series Games / League"]
app.include_router(router=league.router, prefix=prefix, tags=tag)

# Home / Series Games
prefix = "/home/seriesgames/division"
tag = ["Home / Series Games / Division"]
app.include_router(router=division.router, prefix=prefix, tags=tag)

# Home / Series Games/ season
prefix = "/home/seriesgames/season"
tag = ["Home / Series Games / Season"]
app.include_router(router=season.router, prefix=prefix, tags=tag)

# Home / Series Games / Team
prefix = "/home/seriesgames/team"
tag = ["Home / Series Games / Team"]
app.include_router(router=team.router, prefix=prefix, tags=tag)

# Home / Series Games
prefix = "/home/seriesgames/match"
tag = ["Home / Series Games / Match"]
app.include_router(router=series_games_match.router, prefix=prefix, tags=tag)

# Statistics
prefix = "/club/statistics"
tag = ["My Club / Statistics"]
app.include_router(router=statistics.router, prefix=prefix, tags=tag)

# AI Analytics

# My Club
# My Club / Club Info
prefix = "/club"
tag = ["My Club / Club Info"]
app.include_router(router=info.router, prefix=prefix, tags=tag)

# My Club / Membership
prefix = "/club/membership"
tag = ["My Club / Membership"]
app.include_router(router=membership.router, prefix=prefix, tags=tag)

# My Club / Membership / Follower
prefix = "/club/follower"
tag = ["My Club / Membership / Follower"]
app.include_router(router=follower.router, prefix=prefix, tags=tag)

# My Club / Coach
prefix = "/club/coach"
tag = ["My Club / Coach"]
app.include_router(router=coach.router, prefix=prefix, tags=tag)

# My Club / Discount Code
prefix = "/club/discount_code"
tag = ["My Club / Discount Code"]
app.include_router(router=discount_code.router, prefix=prefix, tags=tag)

# My Club / Credit
# My Club / Player
prefix = "/club/member"
tag = ["My Club / Player"]
app.include_router(router=member.router, prefix=prefix, tags=tag)

prefix = "/club/news"
tag = ["My Club / News"]
app.include_router(router=news.router, prefix=prefix, tags=tag)
# My Club / Credits Package
prefix = "/club/credit"
tag = ["My Club / Credit"]
app.include_router(router=credit.router, prefix=prefix, tags=tag)

# My Club / Credit Package
prefix = "/club/creditpackage"
tag = ["My Club / Credit Package"]
app.include_router(router=credit_package.router, prefix=prefix, tags=tag)

# My Club / Reward
prefix = "/club/reward"
tag = ["My Club / Reward"]
app.include_router(router=reward.router, prefix=prefix, tags=tag)

# My Club / Account
prefix = "/club/account"
tag = ["My Club / Account"]
app.include_router(router=account.router, prefix=prefix, tags=tag)
app.include_router(router=verify.router, prefix=prefix, tags=tag)


# My Club / Global_Search
prefix = "/club/global_search"
tag = ["My Club / Search"]
app.include_router(router=global_search.router, prefix=prefix, tags=tag)

# My Club / Membership / Slot
# My Club / Discount Code / Slot
# My Club / Account / Price List / Slot
prefix = "/club/slot"
tag = ["My Club / Account / Slot"]
app.include_router(router=slot.router, prefix=prefix, tags=tag)

# My Club / Account / Court
prefix = "/club/court"
tag = ["My Club / Account / Court"]
app.include_router(router=court.router, prefix=prefix, tags=tag)

# My Club / Account / Price List
prefix = "/club/pricelist"
tag = ["My Club / Account / Price List"]
app.include_router(router=price_list.router, prefix=prefix, tags=tag)

# My Club / Account / Price List / Price
prefix = "/club/price"
tag = ["My Club / Account / Price List / Price"]
app.include_router(router=price.router, prefix=prefix, tags=tag)

# My Club / Account / Staff
prefix = "/staff"
tag = ["My Club / Account / Staff"]
app.include_router(router=staff.router, prefix=prefix, tags=tag)

# My Club / Account / Staff
prefix = "/club/eventlogs"
tag = ["My Club / Event Logs"]
app.include_router(router=event_logs.router, prefix=prefix, tags=tag)

# Community

# Chat

# Guest Uer
prefix = "/guest"
tag = ["Guest / Guest Info"]
app.include_router(router=guest_user.router, prefix=prefix, tags=tag)

# Player
# Player / Player
prefix = "/player"
tag = ["Player / Player Info"]
app.include_router(router=player.router, prefix=prefix, tags=tag)

# Player / Player Booking
prefix = "/player/player_booking"
tag = ["Player / Player Booking"]
app.include_router(router=player_booking.router, prefix=prefix, tags=tag)

# Player / Player Activity
prefix = "/player/player_activity"
tag = ["Player / Player Activity"]
app.include_router(router=player_activity.router, prefix=prefix, tags=tag)

# Player / Player Membership
prefix = "/player/player_membership"
tag = ["Player / Player Membership"]
app.include_router(router=player_membership.router, prefix=prefix, tags=tag)

# Player / Player Club Info
prefix = "/player/player_club_info"
tag = ["Player / Player Club Info"]
app.include_router(router=player_club_info.router, prefix=prefix, tags=tag)

# My Club / Notifications
prefix = "/club/notifications"
tag = ["My Club / Notifications"]
app.include_router(router=notification.router, prefix=prefix, tags=tag)

# Support
# Support / ChatChannels
prefix = "/support/chatchannels"
tag = ["Support"]
app.include_router(router=chat_channels.router, prefix=prefix, tags=tag)


@app.on_event("startup")
async def startup_tasks():  # NEED ATLEAST 2 WORKERS TO RUN ALL TASKS
    if (
        config_loader.env_config.get("cronjob_env", "DEVELOPMENT")
        == "PRODUCTION"  # "DEVELOPMENT" | "PRODUCTION"
    ):
        # Run Periodic Background Task
        await initialize_periodic_background_task()

        # Run QT Background Task
        await initialize_qt_background_task()

        # Run Remove Booking Series Game Background Task
        await initialize_remove_booking_background_task()

        # Run Send Reminder Send Reminder Notification Background Task
        await initialize_send_reminder_notification_background_task()
    else:
        p_logger.info(
            "Background Tasks are not running"
            + "\n"
            + " " * 34
            + "set CRONJOB_ENV=PRODUCTION in .env to run background tasks"
        )


# BG_TASK will run every (10 * 60.0)s = 10mins after the server starts
BG_TASK_TIMER = 10 * 60.0

BG_TASK_TIMER_THREE_MINUTES = 3 * 60.0

BG_TASK_TIMER_ONE_HOUR = 60 * 60.0


@repeat_every(seconds=BG_TASK_TIMER_THREE_MINUTES, raise_exceptions=True)
async def initialize_periodic_background_task():
    WORKER_NUMBER = 1

    try:
        all_process_pids = sorted(
            [process.pid for process in psutil.Process(os.getppid()).children()]
        )
        current_process_pid = os.getpid()

        if (
            len(all_process_pids) > WORKER_NUMBER
            and current_process_pid == all_process_pids[WORKER_NUMBER]
        ):
            p_logger.info(f"1st Worker Process ID: {current_process_pid}")

            background_tasks = BackgroundTasks()
            background_tasks.add_task(await periodic_task())

    except Exception as e:
        raise_non_http_exception(e=e)


@repeat_every(seconds=BG_TASK_TIMER, raise_exceptions=True)
async def initialize_qt_background_task():
    WORKER_NUMBER = 2

    try:
        all_process_pids = sorted(
            [process.pid for process in psutil.Process(os.getppid()).children()]
        )
        current_process_pid = os.getpid()

        if (
            len(all_process_pids) > WORKER_NUMBER
            and current_process_pid == all_process_pids[WORKER_NUMBER]
        ):
            p_logger.info(f"2nd Worker Process ID: {current_process_pid}")

            background_tasks = BackgroundTasks()
            background_tasks.add_task(await qt_task())

    except Exception as e:
        raise_non_http_exception(e=e)


@repeat_every(seconds=BG_TASK_TIMER_ONE_HOUR, raise_exceptions=True)
async def initialize_remove_booking_background_task():
    WORKER_NUMBER = 3

    try:
        all_process_pids = sorted(
            [process.pid for process in psutil.Process(os.getppid()).children()]
        )
        current_process_pid = os.getpid()

        if (
            len(all_process_pids) > WORKER_NUMBER
            and current_process_pid == all_process_pids[WORKER_NUMBER]
        ):
            p_logger.info(f"3rd Worker Process ID: {current_process_pid}")

            background_tasks = BackgroundTasks()
            background_tasks.add_task(
                await remove_expired_unscheduled_series_game_extra_bookings()
            )

    except Exception as e:
        raise_non_http_exception(e=e)


@repeat_every(seconds=BG_TASK_TIMER_ONE_HOUR, raise_exceptions=True)
async def initialize_send_reminder_notification_background_task():
    WORKER_NUMBER = 4

    try:
        all_process_pids = sorted(
            [process.pid for process in psutil.Process(os.getppid()).children()]
        )
        current_process_pid = os.getpid()

        if (
            len(all_process_pids) > WORKER_NUMBER
            and current_process_pid == all_process_pids[WORKER_NUMBER]
        ):
            p_logger.info(f"4th Worker Process ID: {current_process_pid}")

            background_tasks = BackgroundTasks()
            background_tasks.add_task(
                await send_reminder_notification_fo_series_match()
            )

    except Exception as e:
        raise_non_http_exception(e=e)


if __name__ == "__main__":
    import logging
    import multiprocessing
    import sys

    from gunicorn.app.base import BaseApplication
    from gunicorn.glogging import Logger
    from loguru import logger

    # https://pawamoy.github.io/posts/unify-logging-for-a-gunicorn-uvicorn-app/
    LOG_LEVEL = logging.getLevelName(os.environ.get("LOG_LEVEL", "DEBUG"))
    JSON_LOGS = True if os.environ.get("JSON_LOGS", "0") == "1" else False

    WORKERS = multiprocessing.cpu_count() * 2 + 1
    THREADS = multiprocessing.cpu_count()

    logger.info("WORKERS:", WORKERS)
    logger.info("THREADS:", THREADS)

    class InterceptHandler(logging.Handler):
        def emit(self, record):
            # get corresponding Loguru level if it exists
            try:
                level = logger.level(record.levelname).name
            except ValueError:
                level = record.levelno

            # find caller from where originated the logged message
            frame, depth = sys._getframe(6), 6
            while frame and frame.f_code.co_filename == logging.__file__:
                frame = frame.f_back  # type: ignore [assignment]
                depth += 1

            logger.opt(depth=depth, exception=record.exc_info).log(
                level, record.getMessage()
            )

    class StubbedGunicornLogger(Logger):
        def setup(self, cfg):
            handler = logging.NullHandler()
            self.error_logger = logging.getLogger("gunicorn.error")
            self.error_logger.addHandler(handler)
            self.access_logger = logging.getLogger("gunicorn.access")
            self.access_logger.addHandler(handler)
            self.error_logger.setLevel(LOG_LEVEL)
            self.access_logger.setLevel(LOG_LEVEL)

    class StandaloneApplication(BaseApplication):
        """Our Gunicorn application."""

        def __init__(self, app, options=None):
            self.options = options or {}
            self.application = app
            super().__init__()

        def load_config(self):
            config = {
                key: value
                for key, value in self.options.items()
                if key in self.cfg.settings and value is not None
            }
            for key, value in config.items():
                self.cfg.set(key.lower(), value)

        def load(self):
            return self.application

    intercept_handler = InterceptHandler()
    # logging.basicConfig(handlers=[intercept_handler], level=LOG_LEVEL)
    # logging.root.handlers = [intercept_handler]
    logging.root.setLevel(LOG_LEVEL)

    seen = set()
    for name in [
        *logging.root.manager.loggerDict.keys(),
        "gunicorn",
        "gunicorn.access",
        "gunicorn.error",
        "uvicorn",
        "uvicorn.access",
        "uvicorn.error",
    ]:
        if name not in seen:
            seen.add(name.split(".")[0])
            logging.getLogger(name).handlers = [intercept_handler]

    logger.configure(handlers=[{"sink": sys.stdout, "serialize": JSON_LOGS}])

    options = {
        "bind": "0.0.0.0",
        "port": 8000,
        "timeout": 5 * 60,
        "workers": WORKERS,
        "accesslog": "-",
        "errorlog": "-",
        "worker_class": "uvicorn.workers.UvicornWorker",
        "logger_class": StubbedGunicornLogger,
    }

    StandaloneApplication(app, options).run()
