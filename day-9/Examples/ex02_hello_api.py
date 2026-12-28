from fastapi import FastAPI

app = FastAPI(title="My first FastAPI endpoint")


@app.get("/")
def index():
    return {
        "message": "Hello, friends!"
    }

