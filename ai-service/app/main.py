from fastapi import FastAPI


app = FastAPI(
    title="Madani Fried Chicken AI Service",
    description="AI Service untuk chatbot Madani Fried Chicken",
    version="0.1.0",
)


@app.get("/")
def root():
    return {"message": "MFC AI Service is running"}