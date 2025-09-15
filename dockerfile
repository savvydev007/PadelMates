# Pull Base Image
FROM python:3.8

WORKDIR /code
COPY ./requirements.txt /code/requirements.txt

# Install Dependencies
RUN pip install --no-cache-dir --upgrade pip setuptools wheel
RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]



# If running behind a proxy like Nginx or Traefik add --proxy-headers
# CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]

# docker build . -t fastapi_padelmates
# docker create --env-file .env -it --name fastapi_padel -p 0.0.0.0:8000:8000 fastapi_padelmates
# docker start -i fastapi_padel
# docker stop fastapi_padel
# docker rm fastapi_padel
# docker rmi fastapi_padelmates

# docker ps -a
# docker ps -l
