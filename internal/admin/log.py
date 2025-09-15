import os
from typing import List, Optional

from fastapi.responses import FileResponse

LOG_FOLDER = os.path.join("log", "logs")


async def get_all_log_files_from_log() -> List[str]:
    """Get all log files from log folder

    Returns:
        List[str]: List of log files
    """

    return [file for file in os.listdir(LOG_FOLDER) if file.endswith(".log")]


async def download_log_file_from_log(filename: str) -> Optional[FileResponse]:
    """Download log file from log folder

    Args:
        filename (str): Filename of log file

    Returns:
        Optional[FileResponse]: FileResponse object
    """

    file_path = os.path.join(LOG_FOLDER, filename)

    if not os.path.isfile(file_path) or not file_path.endswith(".log"):
        return None

    return FileResponse(file_path, media_type="text/plain", filename=filename)
