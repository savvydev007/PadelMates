from fastapi import APIRouter, Depends, status

import internal

# Initialize API Router
router = APIRouter()


@router.get(path="/", status_code=status.HTTP_200_OK)
async def get_all_log_files(user=Depends(internal.staff_check_for_my_club)):

    return {
        "message": "Showing all .log files...",
        "files": await internal.get_all_log_files_from_log(),
    }


@router.get(path="/download_log", status_code=status.HTTP_200_OK)
async def download_log_file(
    filename: str, user=Depends(internal.staff_check_for_my_club)
):
    return await internal.download_log_file_from_log(filename)
