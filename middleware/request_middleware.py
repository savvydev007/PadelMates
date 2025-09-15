import datetime
import json
import uuid

from fastapi import Response, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import StreamingResponse

from log import logger


class RequestMiddleware(BaseHTTPMiddleware):
    """
    Custom middleware for logging API requests and responses.
    """

    def __init__(self, app):
        super().__init__(app)

    async def set_body(self, request):
        receive_ = await request._receive()

        async def receive():
            return receive_

        request._receive = receive

    async def dispatch(self, request, call_next):
        try:
            await self.set_body(request)
            request_id = str(uuid.uuid4())
            request_body = await request.body()
            api_call = (
                f"API Called: {request.method} {request.url.path}?{request.url.query}\n"
            )
            api_request_body = f"API Request Body: {request_body.decode()}\n"

            logger.info(f"({request_id}) - Request started.")
            logger.info(f"({request_id}) - {api_call}")
            logger.info(f"({request_id}) - {api_request_body}")
            if "text/html" in request.headers.get("Accept", ""):
                return await call_next(request)
            start_time = datetime.datetime.now()
            response = await call_next(request)
            end_time = datetime.datetime.now()
            elapsed_time = end_time - start_time

            if isinstance(response, StreamingResponse):
                response_body = b""
                async for item in response.body_iterator:
                    if isinstance(item, str):
                        item = item.encode()
                    response_body += item
            else:
                response_body = response.body

            if response.status_code >= status.HTTP_400_BAD_REQUEST:
                api_response_body = f"API Error Message: {json.dumps(json.loads(response_body.decode()), indent=4)}"
            else:
                api_response_body = f"API Response Body: {json.dumps(json.loads(response_body.decode()), indent=4)}"

            api_call_duration = (
                f"API Call Duration: {elapsed_time.total_seconds():.2f} seconds\n"
            )
            api_status_code = f"API Response Status Code: {response.status_code}\n"
            logger.info(f"({request_id}) - {api_response_body}")
            logger.info(f"({request_id}) - {api_call_duration}")
            logger.info(f"({request_id}) - {api_status_code}")
            if response.status_code in [
                status.HTTP_400_BAD_REQUEST,
                status.HTTP_401_UNAUTHORIZED,
            ]:
                logger.info(f"({request_id}) - Request Failed")
            else:
                logger.info(f"({request_id}) - Request Ended")
            return Response(
                content=response_body,
                status_code=response.status_code,
                headers=dict(response.headers),
                media_type=response.media_type,
            )

        except Exception as e:
            logger.info(f"Exception occurred while logging : {e}")
